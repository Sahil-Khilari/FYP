"""Settings, read from environment variables with local defaults."""
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

# SQLite database file holding user accounts and assessments (kept out of git).
DATA_DIR = Path(os.environ.get("RENALSENSE_DATA_DIR", BACKEND_DIR / "data"))
DATABASE_URL = os.environ.get("RENALSENSE_DATABASE_URL", f"sqlite:///{(DATA_DIR / 'renalsense.db').as_posix()}")
# Hosted PostgreSQL services (Neon, Render, Supabase) give postgres:// or postgresql:// addresses;
# SQLAlchemy needs the driver named (psycopg 3).
for _prefix in ("postgres://", "postgresql://"):
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len(_prefix):]
        break

MODELS_PATH = Path(os.environ.get("RENALSENSE_MODELS", BACKEND_DIR / "model" / "models.json"))
FRONTEND_DIST = Path(os.environ.get("RENALSENSE_FRONTEND_DIST", PROJECT_DIR / "frontend" / "dist"))

SESSION_COOKIE = "renalsense_session"
SESSION_DAYS = 7
# Set RENALSENSE_SECURE_COOKIES=1 when the site is served over HTTPS.
SECURE_COOKIES = os.environ.get("RENALSENSE_SECURE_COOKIES") == "1"
# Address used in password reset links.
PUBLIC_URL = os.environ.get("RENALSENSE_PUBLIC_URL", "http://localhost:8000")
RESET_MINUTES = 30

MAX_UPLOAD_BYTES = 15 * 1024 * 1024
