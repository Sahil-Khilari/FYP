"""Write followup_reference.json: history features and clinical scores computed by the training code
(src/followup.py, src/clinical_score.py), which backend/tests/test_followup.py compares the server's
port (renalsense/history.py, renalsense/clinical.py) against.

Run with the project environment (needs pandas):  python backend/tests/data/make_followup_reference.py
"""
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.clinical_score import score_one  # noqa: E402
from src.followup import HISTORY, followup_visits, history_features  # noqa: E402

FCFG = {"min_visits": 2, "max_landmarks_per_patient": 12, "recent_days": 365}

# Raw kidney tests (date, eGFR), including same-day tests and tests under 30 days apart.
PATIENTS = {
    1: [("2025-01-10", 95), ("2025-03-15", 90), ("2025-08-01", 84), ("2026-02-20", 70)],
    2: [("2024-01-01", 50), ("2024-01-31", 48), ("2025-01-30", 41)],
    3: [("2023-05-01", 62), ("2023-07-10", 64), ("2023-12-01", 58), ("2024-06-15", 55), ("2024-11-30", 47)],
    4: [("2025-01-05", 80), ("2025-01-05", 76), ("2025-01-20", 70), ("2025-02-10", 75), ("2025-06-01", 72),
        ("2025-06-15", 60), ("2025-11-01", 66)],
}

CLINICAL_RECORDS = [
    {"egfr_last": 73.8, "egfr_change_usual_pct": -20.5, "egfr_trend_per_year": -21.4, "potassium_last": 4.3,
     "hemoglobin_last": 14.5, "female": 0, "albumin_last": 4.3, "dx_diabetes": 0, "dx_hypertension": 0,
     "sbp_mean": 142, "dbp_mean": 90},
    {"egfr_last": 28.0, "egfr_change_usual_pct": -5.0, "egfr_trend_per_year": -3.0, "potassium_last": 6.1,
     "hemoglobin_last": 11.5, "female": 1, "albumin_last": 3.2, "dx_diabetes": 1, "dx_hypertension": 1,
     "sbp_mean": None, "dbp_mean": None},
    {"egfr_last": 95.0, "egfr_change_usual_pct": None, "egfr_trend_per_year": None, "potassium_last": None,
     "hemoglobin_last": 12.5, "female": 1, "albumin_last": None, "dx_diabetes": 0, "dx_hypertension": 0,
     "sbp_mean": 118, "dbp_mean": 76},
    {"egfr_last": None, "dx_diabetes": 0, "dx_hypertension": 0},
]


def clean(v):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v)


def main():
    rows = [(sid, pd.Timestamp(d), g, 1.0) for sid, tests in PATIENTS.items() for d, g in tests]
    egfr = pd.DataFrame(rows, columns=["subject_id", "charttime", "egfr", "creatinine"])
    visits = followup_visits(egfr, 30)
    points = history_features(visits, FCFG, seed=42)
    history = [{"subject_id": int(p["subject_id"]), "date": p["time"].date().isoformat(), "egfr": float(p["egfr_last"]),
                "features": {c: clean(p[c]) for c in HISTORY}} for _, p in points.iterrows()]
    clinical = [{"record": r, "expected": score_one({k: (float("nan") if v is None else v) for k, v in r.items()})}
                for r in CLINICAL_RECORDS]
    out = {"patients": {str(k): v for k, v in PATIENTS.items()}, "history": history, "clinical": clinical}
    (Path(__file__).parent / "followup_reference.json").write_text(json.dumps(out, indent=1, default=clean), encoding="utf-8")
    print(f"{len(history)} prediction points, {len(clinical)} clinical records")


if __name__ == "__main__":
    main()
