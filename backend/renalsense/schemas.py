"""Request bodies and their validation (the same limits as the web form)."""
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Gender = Literal["male", "female", "other", "prefer_not_to_say"]
Provenance = Literal["manual", "ocr", "ocr_edited"]
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def check_password(v: str) -> str:
    if len(v) < 8:
        raise ValueError("Use at least 8 characters.")
    if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
        raise ValueError("Use at least one letter and one number.")
    return v


def check_email(v: str) -> str:
    v = v.strip().lower()
    if not EMAIL.match(v) or len(v) > 254:
        raise ValueError("Enter a valid email address.")
    return v


def check_birth_date(v: date | None) -> date | None:
    if v is not None and (v > date.today() or v.year < 1900):
        raise ValueError("Enter a valid date of birth.")
    return v


def check_report_date(v: date) -> date:
    if v > date.today():
        raise ValueError("The report date cannot be in the future.")
    if v.year < 1900:
        raise ValueError("Enter a valid report date.")
    return v


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SignupIn(Strict):
    name: str = Field(min_length=1, max_length=100)
    email: str
    password: str = Field(max_length=128)
    date_of_birth: date | None = None
    gender: Gender | None = None

    _email = field_validator("email")(check_email)
    _password = field_validator("password")(check_password)
    _dob = field_validator("date_of_birth")(check_birth_date)


class LoginIn(Strict):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class ProfileIn(Strict):
    name: str = Field(min_length=1, max_length=100)
    date_of_birth: date | None = None
    gender: Gender | None = None

    _dob = field_validator("date_of_birth")(check_birth_date)


class PasswordChangeIn(Strict):
    current_password: str = Field(max_length=128)
    new_password: str = Field(max_length=128)

    _password = field_validator("new_password")(check_password)


class PasswordIn(Strict):
    password: str = Field(max_length=128)


class ForgotIn(Strict):
    email: str = Field(max_length=254)


class ResetIn(Strict):
    token: str = Field(min_length=10, max_length=200)
    new_password: str = Field(max_length=128)

    _password = field_validator("new_password")(check_password)


def consistency_problem(v: dict) -> str | None:
    """Values that cannot all be right together (the same rules as the web form)."""
    from .model import egfr_ckd_epi_2021

    sbp, dbp = v.get("systolicBP"), v.get("diastolicBP")
    if sbp is not None and dbp is not None and dbp >= sbp:
        return "Diastolic blood pressure must be lower than systolic."
    bun, urea = v.get("bloodUrea"), v.get("urea")
    if bun and urea and abs(urea / 2.14 - bun) / bun > 0.3:
        return (f"Blood urea nitrogen {bun:g} and urea {urea:g} do not match (urea is about 2.14 × BUN). "
                "Enter only the one on your report.")
    egfr, gender = v.get("egfr"), v.get("gender")
    if egfr is not None and gender in ("male", "female") and v.get("serumCreatinine") and v.get("age"):
        calc = egfr_ckd_epi_2021(v["serumCreatinine"], v["age"], gender == "female")
        if abs(egfr - calc) / calc > 0.35:
            return (f"eGFR {egfr:g} does not match creatinine {v['serumCreatinine']:g} (which gives about {calc:.0f}). "
                    "Check both values, or leave eGFR empty to calculate it.")
    return None


class AssessmentInput(Strict):
    """One assessment's values; limits match FIELD_DEFINITIONS in the frontend."""

    # Date of the blood test: reports are ordered by it, and earlier reports become this one's history.
    report_date: date
    age: float = Field(ge=18, le=120, description="The models were developed for adults (18 years or older).")
    gender: Gender
    weight: float | None = Field(None, ge=1, le=400)
    height: float | None = Field(None, ge=30, le=250)
    serumCreatinine: float = Field(gt=0, le=30)
    egfr: float | None = Field(None, ge=1, le=200)
    bloodUrea: float | None = Field(None, ge=0, le=300)
    urea: float | None = Field(None, ge=0, le=300)
    albumin: float | None = Field(None, ge=0, le=10)
    sodium: float | None = Field(None, ge=100, le=180)
    potassium: float | None = Field(None, ge=1, le=10)
    hemoglobin: float | None = Field(None, ge=0, le=25)
    systolicBP: float | None = Field(None, ge=50, le=260)
    diastolicBP: float | None = Field(None, ge=30, le=160)
    diabetes: bool | None = None
    hypertension: bool | None = None
    cardiovascularDisease: bool | None = None
    pedalEdema: bool | None = None
    appetite: Literal["good", "poor"] | None = None
    anemia: bool | None = None

    _report_date = field_validator("report_date")(check_report_date)

    @model_validator(mode="after")
    def consistent(self):
        if self.egfr is None and self.gender not in ("male", "female"):
            raise ValueError("Enter eGFR: it can only be calculated from creatinine for male or female sex.")
        problem = consistency_problem(self.model_dump())
        if problem:
            raise ValueError(problem)
        return self


class AssessmentCreate(Strict):
    input_source: Literal["manual", "ocr"]
    input_data: AssessmentInput
    field_provenance: dict[str, Provenance] | None = None
