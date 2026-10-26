"""Accounts, sessions, privacy between users, and assessments through the HTTP API."""
import re

from fastapi.testclient import TestClient

from conftest import EXAMPLE_INPUT, signup


def test_signup_login_logout(client):
    r = signup(client)
    assert r.status_code == 201 and r.json()["email"] == "asha@example.com"
    assert "renalsense_session" in client.cookies
    assert client.get("/api/auth/me").json()["name"] == "Asha Rao"

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401

    assert client.post("/api/auth/login", json={"email": "ASHA@example.com ", "password": "wrong-pass1"}).status_code == 401
    r = client.post("/api/auth/login", json={"email": "ASHA@example.com", "password": "kidney123"})
    assert r.status_code == 200 and client.get("/api/auth/me").status_code == 200


def test_signup_validation(client):
    assert signup(client, password="short").status_code == 422
    assert signup(client, password="lettersonly").status_code == 422
    assert signup(client, email="not-an-email").status_code == 422
    assert signup(client).status_code == 201
    assert signup(client).status_code == 409  # email already registered


def test_password_is_not_stored(client, app):
    signup(client)
    with app.state.engine.connect() as conn:
        stored = conn.exec_driver_sql("select password_hash from users").scalar()
        token_hashes = [row[0] for row in conn.exec_driver_sql("select token_hash from sessions")]
    assert "kidney123" not in stored and stored.startswith("scrypt$")
    assert client.cookies["renalsense_session"] not in token_hashes  # only a hash of the session token


def test_login_throttling(client):
    signup(client)
    client.post("/api/auth/logout")
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "asha@example.com", "password": "wrong-pass1"})
    r = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "kidney123"})
    assert r.status_code == 429


def test_assessment_lifecycle(client):
    assert client.get("/api/assessments").status_code == 401
    signup(client)
    r = client.post("/api/assessments", json={"input_source": "manual", "input_data": EXAMPLE_INPUT})
    assert r.status_code == 201
    a = r.json()
    p = a["prediction"]
    assert p["assessment_id"] == a["assessment_id"] and p["stage"] == 3 and p["risk"]["task"] == "progression"
    assert len(p["feature_importance"]) == 12

    assert [x["assessment_id"] for x in client.get("/api/assessments").json()] == [a["assessment_id"]]
    assert client.get(f"/api/assessments/{a['assessment_id']}").json()["prediction"]["egfr"] == p["egfr"]
    assert client.delete(f"/api/assessments/{a['assessment_id']}").status_code == 204
    assert client.get("/api/assessments").json() == []


def test_assessment_validation(client):
    signup(client)
    bad = {**EXAMPLE_INPUT, "age": 12}
    r = client.post("/api/assessments", json={"input_source": "manual", "input_data": bad})
    assert r.status_code == 422 and "age" in r.json()["fields"]
    no_sex = {**EXAMPLE_INPUT, "gender": "other", "egfr": None}
    assert client.post("/api/assessments", json={"input_source": "manual", "input_data": no_sex}).status_code == 422


def test_users_cannot_see_each_other(app):
    with TestClient(app) as asha, TestClient(app) as ravi:
        signup(asha)
        signup(ravi, email="ravi@example.com")
        aid = asha.post("/api/assessments", json={"input_source": "manual", "input_data": EXAMPLE_INPUT}).json()["assessment_id"]
        assert ravi.get("/api/assessments").json() == []
        assert ravi.get(f"/api/assessments/{aid}").status_code == 404
        assert ravi.delete(f"/api/assessments/{aid}").status_code == 404
        assert asha.get(f"/api/assessments/{aid}").status_code == 200


def test_profile_and_password(client):
    signup(client)
    r = client.patch("/api/me", json={"name": "Asha R.", "date_of_birth": "1971-01-01", "gender": "female"})
    assert r.json()["name"] == "Asha R."
    assert client.post("/api/me/password", json={"current_password": "nope12345", "new_password": "newpass99"}).status_code == 400
    assert client.post("/api/me/password", json={"current_password": "kidney123", "new_password": "newpass99"}).status_code == 200
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"email": "asha@example.com", "password": "newpass99"}).status_code == 200


def test_password_reset(client, capsys):
    signup(client)
    client.post("/api/auth/logout")
    assert client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"}).status_code == 202
    assert client.post("/api/auth/forgot-password", json={"email": "asha@example.com"}).status_code == 202
    token = re.search(r"token=([\w-]+)", capsys.readouterr().out).group(1)
    assert client.post("/api/auth/reset-password", json={"token": token, "new_password": "fresh2026"}).status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": token, "new_password": "again2026"}).status_code == 400  # one use
    assert client.post("/api/auth/login", json={"email": "asha@example.com", "password": "fresh2026"}).status_code == 200


def test_delete_account_removes_everything(client, app):
    signup(client)
    client.post("/api/assessments", json={"input_source": "manual", "input_data": EXAMPLE_INPUT})
    assert client.post("/api/me/delete", json={"password": "wrong12345"}).status_code == 400
    assert client.post("/api/me/delete", json={"password": "kidney123"}).status_code == 204
    with app.state.engine.connect() as conn:
        for table in ("users", "sessions", "assessments"):
            assert conn.exec_driver_sql(f"select count(*) from {table}").scalar() == 0
    assert client.get("/api/auth/me").status_code == 401


def test_inconsistent_values_are_rejected(client):
    signup(client)
    post = lambda **extra: client.post("/api/assessments", json={"input_source": "manual", "input_data": {**EXAMPLE_INPUT, **extra}})
    assert "lower than systolic" in post(systolicBP=70, diastolicBP=120).json()["detail"]
    assert "do not match" in post(bloodUrea=10, urea=200).json()["detail"]
    assert "does not match creatinine" in post(egfr=110, serumCreatinine=6.0).json()["detail"]
    assert post(egfr=0).status_code == 422
    assert post(egfr=40).status_code == 201  # close to the calculated eGFR (about 40)
