"""RenalSense server: the web API (under /api) and, when built, the website itself.

Run with `python backend/run.py` (see README.md). API summary:

  POST   /api/auth/signup            create an account and sign in
  POST   /api/auth/login             sign in (sets an HTTP-only session cookie)
  POST   /api/auth/logout            sign out
  GET    /api/auth/me                the signed-in user
  POST   /api/auth/forgot-password   create a password reset link (printed in the server log:
                                     no email service is configured)
  POST   /api/auth/reset-password    set a new password with a reset link's token
  PATCH  /api/me                     update name, date of birth, gender
  POST   /api/me/password            change password (signs out other browsers)
  POST   /api/me/delete              delete the account and all its assessments
  GET    /api/assessments            the user's assessments, newest report date first
  POST   /api/assessments            run the models on new values (with the user's earlier reports as
                                     history) and save the result
  GET    /api/assessments/{id}       one assessment
  DELETE /api/assessments/{id}       delete one assessment
  POST   /api/reports/extract        read values from an uploaded lab report (file is not stored)
  GET    /api/health                 server and model status
"""

import logging
import secrets
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import Body, Cookie, Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from . import config
from .db import Assessment, PasswordReset, Session, User, make_engine, make_sessionmaker, utcnow
from .extract import ExtractionError, extract_report
from .model import AssessmentError, Assessor
from .schemas import (AssessmentCreate, ForgotIn, LoginIn, PasswordChangeIn, PasswordIn, ProfileIn, ResetIn,
                      SignupIn)
from .security import LoginThrottle, hash_password, new_token, token_hash, verify_password

log = logging.getLogger("renalsense")


def iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat() + "Z"


def user_json(u: User) -> dict:
    return {"id": u.id, "name": u.name, "email": u.email,
            "date_of_birth": u.date_of_birth.isoformat() if u.date_of_birth else None,
            "gender": u.gender, "created_at": iso(u.created_at)}


def report_date(a: Assessment) -> str:
    """The blood-test date; assessments saved before report dates existed use their entry date."""
    return a.input_data.get("report_date") or a.created_at.date().isoformat()


def dated_input(a: Assessment) -> dict:
    return {**a.input_data, "report_date": report_date(a)}


def assessment_json(a: Assessment) -> dict:
    return {"assessment_id": a.id, "input_source": a.input_source, "input_data": dated_input(a),
            "field_provenance": a.field_provenance, "prediction": {"assessment_id": a.id, **a.prediction},
            "report_date": report_date(a), "created_at": iso(a.created_at)}


def create_app(database_url: str = config.DATABASE_URL, models_path=config.MODELS_PATH,
               frontend_dist=config.FRONTEND_DIST) -> FastAPI:
    engine = make_engine(database_url)
    SessionLocal = make_sessionmaker(engine)
    assessor = Assessor(models_path)
    throttle = LoginThrottle()
    app = FastAPI(title="RenalSense API", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
    app.state.engine = engine

    # ------------------------------------------------------------------ helpers

    def get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    Db = Annotated[DbSession, Depends(get_db)]

    def start_session(db: DbSession, response: Response, user: User) -> None:
        token = new_token()
        db.add(Session(token_hash=token_hash(token), user_id=user.id, expires_at=utcnow() + timedelta(days=config.SESSION_DAYS)))
        db.commit()
        response.set_cookie(config.SESSION_COOKIE, token, max_age=config.SESSION_DAYS * 86400, httponly=True,
                            samesite="lax", secure=config.SECURE_COOKIES, path="/")

    def current_session(db: Db, renalsense_session: Annotated[str | None, Cookie()] = None) -> Session:
        if not renalsense_session:
            raise HTTPException(401, "Please sign in.")
        s = db.get(Session, token_hash(renalsense_session))
        if s is None or s.expires_at < utcnow():
            raise HTTPException(401, "Your session has ended. Please sign in again.")
        return s

    CurrentSession = Annotated[Session, Depends(current_session)]

    def current_user(s: CurrentSession) -> User:
        return s.user

    CurrentUser = Annotated[User, Depends(current_user)]

    def owned(db: DbSession, user: User, assessment_id: str) -> Assessment:
        a = db.get(Assessment, assessment_id)
        if a is None or a.user_id != user.id:
            raise HTTPException(404, "Assessment not found.")
        return a

    def user_assessments(db: DbSession, user: User) -> list[Assessment]:
        """The user's assessments, newest report first (then newest entry)."""
        rows = db.scalars(select(Assessment).where(Assessment.user_id == user.id)).all()
        return sorted(rows, key=lambda a: (report_date(a), a.created_at), reverse=True)

    def up_to_date(db: DbSession, a: Assessment, rows: list[Assessment]) -> Assessment:
        """Results saved by an older version of the models are recomputed from their saved inputs, with
        the reports that existed when this one was entered as possible history."""
        if a.model_version != assessor.version:
            earlier = [dated_input(b) for b in rows if b.id != a.id and b.created_at <= a.created_at]
            try:
                a.prediction = assessor.assess(dated_input(a), earlier)
                a.model_version = assessor.version
                db.commit()
            except AssessmentError:
                pass
        return a

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        """Field errors in a simple form: {"detail": "...", "fields": {"age": "..."}}."""
        fields = {}
        for err in exc.errors():
            loc = [str(x) for x in err["loc"] if x not in ("body", "input_data")]
            msg = err["msg"].removeprefix("Value error, ")
            fields[loc[-1] if loc else "_"] = msg
        first = next(iter(fields.values()), "Invalid request.")
        return JSONResponse({"detail": first, "fields": fields}, status_code=422)

    # ------------------------------------------------------------------ accounts

    @app.post("/api/auth/signup", status_code=201)
    def signup(body: SignupIn, response: Response, db: Db):
        if db.scalar(select(User).where(User.email == body.email)):
            raise HTTPException(409, "An account with this email already exists. Please sign in.")
        user = User(name=body.name, email=body.email, password_hash=hash_password(body.password),
                    date_of_birth=body.date_of_birth, gender=body.gender)
        db.add(user)
        db.commit()
        start_session(db, response, user)
        return user_json(user)

    @app.post("/api/auth/login")
    def login(body: LoginIn, response: Response, db: Db):
        email = body.email.strip().lower()
        if throttle.blocked(email):
            raise HTTPException(429, "Too many failed attempts. Please wait 15 minutes and try again.")
        user = db.scalar(select(User).where(User.email == email))
        if user is None or not verify_password(body.password, user.password_hash):
            throttle.failed(email)
            raise HTTPException(401, "Incorrect email or password.")
        throttle.succeeded(email)
        db.query(Session).filter(Session.user_id == user.id, Session.expires_at < utcnow()).delete()
        start_session(db, response, user)
        return user_json(user)

    @app.post("/api/auth/logout", status_code=204)
    def logout(response: Response, db: Db, renalsense_session: Annotated[str | None, Cookie()] = None):
        if renalsense_session:
            s = db.get(Session, token_hash(renalsense_session))
            if s:
                db.delete(s)
                db.commit()
        response.delete_cookie(config.SESSION_COOKIE, path="/")

    @app.get("/api/auth/me")
    def me(user: CurrentUser):
        return user_json(user)

    @app.post("/api/auth/forgot-password", status_code=202)
    def forgot_password(body: ForgotIn, db: Db):
        user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
        if user:
            token = new_token()
            db.add(PasswordReset(token_hash=token_hash(token), user_id=user.id,
                                 expires_at=utcnow() + timedelta(minutes=config.RESET_MINUTES)))
            db.commit()
            # No email service is configured: the link is written to the server log instead.
            link = f"{config.PUBLIC_URL}/reset-password?token={token}"
            log.warning("Password reset link for %s (valid %d minutes): %s", user.email, config.RESET_MINUTES, link)
            print(f"\n*** Password reset link for {user.email} (valid {config.RESET_MINUTES} minutes):\n    {link}\n", flush=True)
        # The same answer whether or not the account exists, so emails cannot be probed.
        return {"detail": "If an account exists for this email, a reset link has been created."}

    @app.post("/api/auth/reset-password")
    def reset_password(body: ResetIn, db: Db):
        reset = db.get(PasswordReset, token_hash(body.token))
        if reset is None or reset.used_at is not None or reset.expires_at < utcnow():
            raise HTTPException(400, "This reset link is invalid or has expired. Please request a new one.")
        user = db.get(User, reset.user_id)
        user.password_hash = hash_password(body.new_password)
        reset.used_at = utcnow()
        db.query(Session).filter(Session.user_id == user.id).delete()  # sign out everywhere
        db.commit()
        return {"detail": "Your password has been changed. Please sign in."}

    @app.patch("/api/me")
    def update_profile(body: ProfileIn, user: CurrentUser, db: Db):
        user = db.merge(user)
        user.name, user.date_of_birth, user.gender = body.name, body.date_of_birth, body.gender
        db.commit()
        return user_json(user)

    @app.post("/api/me/password")
    def change_password(body: PasswordChangeIn, s: CurrentSession, db: Db):
        user = db.get(User, s.user_id)
        if not verify_password(body.current_password, user.password_hash):
            raise HTTPException(400, "Your current password is incorrect.")
        user.password_hash = hash_password(body.new_password)
        db.query(Session).filter(Session.user_id == user.id, Session.token_hash != s.token_hash).delete()
        db.commit()
        return {"detail": "Password updated. Other signed-in browsers have been signed out."}

    @app.post("/api/me/delete", status_code=204)
    def delete_account(body: PasswordIn, response: Response, user: CurrentUser, db: Db):
        user = db.get(User, user.id)
        if not verify_password(body.password, user.password_hash):
            raise HTTPException(400, "Incorrect password.")
        db.delete(user)  # sessions, reset links and assessments are deleted with it
        db.commit()
        response.delete_cookie(config.SESSION_COOKIE, path="/")

    # ------------------------------------------------------------------ assessments

    @app.get("/api/assessments")
    def list_assessments(user: CurrentUser, db: Db):
        rows = user_assessments(db, user)
        return [assessment_json(up_to_date(db, a, rows)) for a in rows]

    @app.post("/api/assessments", status_code=201)
    def create_assessment(body: AssessmentCreate, user: CurrentUser, db: Db):
        values = body.input_data.model_dump(mode="json")  # report_date as "YYYY-MM-DD"
        # The user's other reports; only those dated before this one are used as its history.
        earlier = [dated_input(a) for a in user_assessments(db, user)]
        try:
            prediction = assessor.assess(values, earlier)
        except AssessmentError as exc:
            raise HTTPException(422, str(exc)) from exc
        a = Assessment(id=f"asmt-{secrets.token_hex(6)}", user_id=user.id, input_source=body.input_source,
                       input_data=values, field_provenance=body.field_provenance, prediction=prediction,
                       model_version=assessor.version)
        db.add(a)
        db.commit()
        return assessment_json(a)

    @app.get("/api/assessments/{assessment_id}")
    def get_assessment(assessment_id: str, user: CurrentUser, db: Db):
        return assessment_json(up_to_date(db, owned(db, user, assessment_id), user_assessments(db, user)))

    @app.delete("/api/assessments/{assessment_id}", status_code=204)
    def delete_assessment(assessment_id: str, user: CurrentUser, db: Db):
        db.delete(owned(db, user, assessment_id))
        db.commit()

    # ------------------------------------------------------------------ reports

    @app.post("/api/reports/extract")
    async def extract(user: CurrentUser, file: Annotated[UploadFile, File()]):
        data = await file.read(config.MAX_UPLOAD_BYTES + 1)
        if len(data) > config.MAX_UPLOAD_BYTES:
            raise HTTPException(413, "The file is larger than 15 MB.")
        if not data:
            raise HTTPException(400, "The file is empty.")
        try:
            # OCR takes seconds of CPU: run it off the event loop so other requests are still answered
            return await run_in_threadpool(extract_report, data, file.filename or "")
        except ExtractionError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/api/health")
    def health():
        return {"status": "ok", "model_version": assessor.version}

    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    def api_not_found(rest: str):
        raise HTTPException(404, "Not found.")

    # ------------------------------------------------------------------ the website

    if (frontend_dist / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=frontend_dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def website(path: str):
            file = (frontend_dist / path).resolve()
            if path and file.is_file() and frontend_dist.resolve() in file.parents:
                return FileResponse(file)
            return FileResponse(frontend_dist / "index.html")  # client-side routes

    return app


app = None


def get_app() -> FastAPI:
    global app
    if app is None:
        app = create_app()
    return app
