"""Follow-up models: history features, routing, fallback to the snapshot models, the clinical and hybrid
scores, and report dates through the API."""
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import EXAMPLE_INPUT, MODELS, signup
from renalsense import clinical
from renalsense.history import HISTORY, Report, carry_forward, ckd_at, followups, history_features
from renalsense.model import Assessor

REFERENCE = json.loads((Path(__file__).parent / "data" / "followup_reference.json").read_text())


@pytest.fixture(scope="module")
def assessor():
    return Assessor(MODELS)


def reports(tests):
    return [Report(date.fromisoformat(d), float(g), {"report_date": d}) for d, g in tests]


# ----------------------------------------------------------------------------- history features


def test_history_features_match_training_code():
    """Every prediction point of src/followup.py (followup_visits + history_features) is reproduced."""
    for point in REFERENCE["history"]:
        tests = REFERENCE["patients"][str(point["subject_id"])]
        day = date.fromisoformat(point["date"])
        features, why = history_features(reports(tests), day, point["egfr"])
        assert why is None, point
        for name in HISTORY:
            want, got = point["features"][name], features[name]
            assert (want is None and got is None) or got == pytest.approx(want, abs=1e-9), (point, name)


def test_later_reports_never_change_history():
    tests = REFERENCE["patients"]["3"]
    day = date(2023, 12, 1)
    before, _ = history_features(reports(tests[:2]), day, 58)
    everything, _ = history_features(reports(tests), day, 58)  # later reports are passed too
    assert before == everything


def test_followups_are_30_days_apart_and_same_day_reports_merge():
    kept = followups(reports(REFERENCE["patients"]["4"]), date(2026, 1, 1))
    assert kept == [(date(2025, 1, 5), 78.0), (date(2025, 2, 10), 75.0), (date(2025, 6, 1), 72.0), (date(2025, 11, 1), 66.0)]


@pytest.mark.parametrize("gap, applies", [(29, False), (30, True), (365, True), (366, False)])
def test_previous_report_must_be_30_to_365_days_earlier(gap, applies):
    day = date(2026, 6, 1)
    features, why = history_features(reports([((day - timedelta(days=gap)).isoformat(), 80)]), day, 70)
    assert (features is not None) == applies and (why is None) == applies


def test_history_starts_after_a_gap_over_a_year():
    tests = [("2022-01-01", 90), ("2023-06-01", 85), ("2023-10-01", 80)]  # 516-day gap, then 122 days
    features, _ = history_features(reports(tests), date(2024, 2, 1), 75)
    assert features["n_followups"] == 3 and features["years_followed"] == pytest.approx(245 / 365.25)


def test_ckd_lab_rule():
    low_twice = reports([("2025-01-01", 55), ("2025-04-01", 52)])  # 90 days apart
    assert ckd_at(low_twice, date(2025, 4, 1))
    assert not ckd_at(low_twice, date(2025, 3, 31))  # the confirming report is later
    assert not ckd_at(reports([("2025-01-01", 55), ("2025-03-30", 52)]), date(2025, 6, 1))  # 88 days


def test_missing_values_come_from_the_latest_report_within_a_year():
    earlier = [Report(date(2025, 3, 1), 80, {"albumin": 4.0, "systolicBP": 150, "diastolicBP": 95, "height": 170}),
               Report(date(2025, 9, 1), 78, {"albumin": 3.8, "weight": 70}),
               Report(date(2016, 1, 1), 90, {"height": 160})]
    values, carried = carry_forward({"albumin": None, "potassium": None}, earlier, date(2026, 3, 15))
    assert values["albumin"] == 3.8 and values["weight"] == 70 and values["height"] == 170
    assert values.get("systolicBP") is None  # 379 days earlier: too old
    assert values.get("potassium") is None
    assert {c["field"] for c in carried} == {"albumin", "weight", "height"}


# ----------------------------------------------------------------------------- clinical and hybrid scores


def test_clinical_score_matches_training_code():
    for case in REFERENCE["clinical"]:
        got, want = clinical.score_one(case["record"]), case["expected"]
        assert got["criteria_met"] == want["criteria_met"] and got["criteria_assessable"] == want["criteria_assessable"]
        assert (got["score"] is None and want["score"] is None) or got["score"] == pytest.approx(want["score"])
        assert [c["status"] for c in got["criteria"]] == [c["status"] for c in want["criteria"]]
        assert got["alert_reasons"] == want["alert_reasons"] and got["unavailable_reason"] == want["unavailable_reason"]


def test_hybrid_is_half_clinical_half_ml():
    h = clinical.hybrid({"score": 60.0, "criteria_met": 3, "criteria_assessable": 5, "criteria": [], "alert": False,
                         "alert_reasons": []}, 0.30, "onset", {"clinical": 0.5, "ml": 0.5}, 27.0)
    assert h["final_score"] == 45.0 and h["band"] == "high"
    missing = clinical.hybrid({"score": None, "criteria_met": 0, "criteria_assessable": 0, "criteria": [], "alert": False,
                               "alert_reasons": []}, 0.30, "onset", {"clinical": 0.5, "ml": 0.5}, 27.0)
    assert missing["final_score"] is None and missing["unavailable"]
    assert [clinical.band_of(s, 30) for s in (14.9, 15, 29.9, 30, 64.9, 65)] == [
        "lower concern", "moderate", "moderate", "high", "high", "very high"]


# ----------------------------------------------------------------------------- routing


A = {**EXAMPLE_INPUT, "report_date": "2025-11-20", "serumCreatinine": 0.95, "systolicBP": 124, "diastolicBP": 78,
     "diabetes": False, "hypertension": False}


def test_second_report_uses_the_followup_onset_model(assessor):
    b = {**A, "report_date": "2026-10-10", "serumCreatinine": 1.15, "systolicBP": 142, "diastolicBP": 90}
    r = assessor.assess(b, [A])
    risk = r["risk"]
    assert risk["model"] == "followup" and risk["task"] == "onset" and risk["outcome"].startswith("1-year chance of developing CKD")
    assert risk["history"]["previous_report_date"] == "2025-11-20" and risk["history"]["days_since_prev"] == 324
    assert risk["history"]["egfr_change_usual_pct"] == pytest.approx((r["egfr"] / 92.8 - 1) * 100)
    assert risk["cutoff"] == pytest.approx(assessor.followup["onset"][1]["ml_threshold_pct"] / 100)
    assert "eGFR History" in [f["feature"] for f in r["feature_importance"]]
    h = r["hybrid"]
    assert h["final_score"] == pytest.approx(0.5 * h["clinical_score"] + 0.5 * h["ml_probability_pct"], abs=0.1)
    assert h["criteria_assessable"] == 9  # proteinuria, acidosis, phosphate: not on the form
    # Without the earlier report: the snapshot model, with the reason.
    alone = assessor.assess(b, [])
    assert alone["risk"]["model"] == "snapshot" and alone["risk"]["fallback_reason"] == "there is no earlier report"
    assert alone["hybrid"] is None


def test_confirmed_ckd_uses_the_followup_progression_model(assessor):
    r1 = {**A, "report_date": "2025-01-10", "serumCreatinine": 1.6}
    r2 = {**A, "report_date": "2025-05-01", "serumCreatinine": 1.7}
    r3 = {**A, "report_date": "2025-11-01", "serumCreatinine": 2.1}
    r = assessor.assess(r3, [r1, r2])
    assert r["egfr"] < 60 and r["risk"]["model"] == "followup" and r["risk"]["task"] == "progression"
    assert r["risk"]["history"]["ckd_confirmed"] and r["risk"]["history"]["n_followups"] == 3


def test_low_egfr_without_confirmed_ckd_falls_back(assessor):
    r1 = {**A, "report_date": "2025-01-10"}  # eGFR above 60
    r2 = {**A, "report_date": "2025-06-01", "serumCreatinine": 1.6}  # first eGFR below 60
    r = assessor.assess(r2, [r1])
    assert r["risk"]["model"] == "snapshot" and r["risk"]["task"] == "progression"
    assert "not confirmed" in r["risk"]["fallback_reason"]


def test_reports_dated_later_are_not_history(assessor):
    later = {**A, "report_date": "2026-03-01"}
    r = assessor.assess({**A, "report_date": "2025-11-20"}, [later])
    assert r["risk"]["model"] == "snapshot"


# ----------------------------------------------------------------------------- API


def post(client, **values):
    return client.post("/api/assessments", json={"input_source": "manual", "input_data": {**EXAMPLE_INPUT, **values}})


def test_report_date_is_required_and_not_in_the_future(client):
    signup(client)
    no_date = {k: v for k, v in EXAMPLE_INPUT.items() if k != "report_date"}
    assert client.post("/api/assessments", json={"input_source": "manual", "input_data": no_date}).status_code == 422
    r = post(client, report_date=(date.today() + timedelta(days=1)).isoformat())
    assert r.status_code == 422 and "future" in r.json()["detail"]


def test_api_uses_earlier_report_and_sorts_by_report_date(client):
    signup(client)
    later = post(client, **{**A, "report_date": "2026-06-10", "serumCreatinine": 1.15}).json()
    assert later["prediction"]["risk"]["model"] == "snapshot"  # entered first: no history yet
    earlier = post(client, **{**A, "report_date": "2025-07-20"}).json()  # back-dated report entered second
    assert earlier["report_date"] == "2025-07-20" and earlier["input_data"]["report_date"] == "2025-07-20"
    listed = client.get("/api/assessments").json()
    assert [a["assessment_id"] for a in listed] == [later["assessment_id"], earlier["assessment_id"]]
    # The first result is kept: it was computed from the reports that existed when it was entered.
    assert listed[0]["prediction"]["risk"]["model"] == "snapshot"
    # A new report after both uses them as history.
    third = post(client, **{**A, "report_date": "2026-09-01", "serumCreatinine": 1.2}).json()["prediction"]["risk"]
    assert third["model"] == "followup" and third["history"]["n_followups"] == 3
    assert third["history"]["previous_report_date"] == "2026-06-10"
    # Under 30 days after the previous report: the snapshot model, with the reason.
    close = post(client, **{**A, "report_date": "2026-09-20"}).json()["prediction"]["risk"]
    assert close["model"] == "snapshot" and "only 19 days earlier" in close["fallback_reason"]
