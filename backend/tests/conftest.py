import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from renalsense.main import create_app  # noqa: E402

MODELS = BACKEND / "model" / "models.json"


@pytest.fixture
def app(tmp_path):
    """A server with an empty database of its own (and no website)."""
    return create_app(f"sqlite:///{(tmp_path / 'test.db').as_posix()}", MODELS, tmp_path / "no-dist")


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def signup(client, email="asha@example.com", password="kidney123", **extra):
    body = {"name": "Asha Rao", "email": email, "password": password, "date_of_birth": "1970-03-14", "gender": "female", **extra}
    return client.post("/api/auth/signup", json=body)


EXAMPLE_INPUT = {
    "report_date": "2026-10-01", "age": 58, "gender": "male", "weight": 80, "height": 172, "serumCreatinine": 1.9, "egfr": None,
    "bloodUrea": 32, "urea": None, "albumin": 3.6, "sodium": 138, "potassium": 5.1, "hemoglobin": 11.4,
    "systolicBP": 146, "diastolicBP": 92, "diabetes": True, "hypertension": True, "cardiovascularDisease": False,
    "pedalEdema": None, "appetite": None, "anemia": None,
}
