# RenalSense server

The backend of RenalSense: user accounts, the database, the trained models and the report reader.
It also serves the website (the React app in `frontend/`), so the whole application runs on one address.

## Run the application

From the `FYP` folder, with the project's Python environment:

```
cd frontend && npm ci && npm run build && cd ..    # build the website once (and after changing it)
python backend/run.py                               # open http://localhost:8000
```

Or double-click `start-renalsense.bat` in the `FYP` folder.

For frontend development with live reload, run `python backend/run.py` and, in a second terminal,
`npm run dev` in `frontend/` (http://localhost:5173; API calls are forwarded to the server).

## What is where

| Path | What it is |
|---|---|
| `renalsense/main.py` | The web API (`/api/...`, documented at http://localhost:8000/api/docs) and the website |
| `renalsense/db.py` | Database tables: users, sessions, password resets, assessments |
| `renalsense/model.py` | Runs an assessment: eGFR, stage, the ReLU networks, calibration and exact SHAP explanations |
| `renalsense/extract.py` | Reads test results from uploaded PDF reports and photos (OCR) |
| `renalsense/security.py` | Password hashing (scrypt), session tokens, sign-in throttling |
| `model/models.json` | The trained app models, written by `python -m src.export_frontend --config configs/full.yaml` |
| `data/renalsense.db` | **The database** (SQLite). Created on first start; not in git |
| `samples/` | A made-up lab report (text PDF, photo, scanned PDF) for trying the upload page; `make_full_report.py` makes it |
| `tests/` | Automated tests (`python -m pytest` in this folder) |

## The database

`backend/data/renalsense.db` is a single SQLite file. Open it with any SQLite viewer (for example
"DB Browser for SQLite") to show the tables. Passwords are stored only as scrypt hashes and sessions
only as SHA-256 hashes of the session token. Deleting the file resets the application (all accounts
and assessments are removed). Set `RENALSENSE_DATABASE_URL` to use another database
(for example PostgreSQL) without changing the code.

## Password reset

There is no email service, so "Forgot password" prints the reset link in the server window
(valid for 30 minutes, usable once).

## Settings (environment variables)

| Variable | Default |
|---|---|
| `RENALSENSE_DATABASE_URL` | `sqlite:///backend/data/renalsense.db` |
| `RENALSENSE_PUBLIC_URL` | `http://localhost:8000` (used in reset links) |
| `RENALSENSE_SECURE_COOKIES` | off; set to `1` when served over HTTPS |

## Tests

```
cd backend
python -m pytest
```

They check the models against PyTorch and against the original implementation (to 1e-9), the SHAP
values against their mathematical definition, sign-up / sign-in / password change and reset /
account deletion, that users cannot see each other's assessments, and report reading (including OCR).
