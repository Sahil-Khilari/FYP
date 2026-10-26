"""Tests for the clinical score, the follow-up data, the models and the 50:50 hybrid.

Run from the FYP folder:  python -m pytest tests
All data here is small and made up; nothing comes from MIMIC-IV.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from renalsense.model import Network  # noqa: E402
from src.clinical_score import CRITERIA, egfr_change_pct, score_frame, score_one  # noqa: E402
from src.config import load_config  # noqa: E402
from src.export_frontend import calibrated, fit_calibration  # noqa: E402
from src.followup import _asof, add_labels, builder, fit, followup_visits, history_features, patient_split  # noqa: E402
from src.hybrid import band_of, bands, combine, interpret, network_json  # noqa: E402

CFG = load_config(ROOT / "configs" / "full.yaml")
CFG["mlp"] = {**CFG["mlp"], "device": "cpu", "max_epochs": 30, "patience": 5}
CFG["xgboost"] = {**CFG["xgboost"], "device": "cpu"}
T0 = pd.Timestamp("2150-01-01")


# ----------------------------------------------------------------------------- clinical score


def test_each_rule_fires_at_its_boundary():
    base = {"egfr_last": 75, "egfr_change_usual_pct": 0, "egfr_trend_per_year": 0, "urine_protein_last": 0,
            "potassium_last": 4.5, "bicarbonate_last": 25, "hemoglobin_last": 14, "female": 0, "phosphate_last": 3.5,
            "albumin_last": 4.0, "dx_diabetes": 0, "hba1c_last": 5.5, "dx_hypertension": 0, "sbp_mean": 120, "dbp_mean": 75}
    assert score_one(base)["score"] == 0
    cases = {"egfr_below_60": {"egfr_last": 59.9}, "egfr_below_30": {"egfr_last": 29}, "egfr_fell_20pct": {"egfr_change_usual_pct": -20},
             "rapid_decline": {"egfr_trend_per_year": -5.1}, "proteinuria": {"urine_protein_last": 2},
             "hyperkalemia": {"potassium_last": 5.6}, "acidosis": {"bicarbonate_last": 21.9},
             "anemia": {"hemoglobin_last": 12.9}, "high_phosphate": {"phosphate_last": 4.6}, "low_albumin": {"albumin_last": 3.4},
             "diabetes": {"hba1c_last": 6.5}, "hypertension": {"sbp_mean": 140}}
    for key, change in cases.items():
        status = {c["key"]: c["status"] for c in score_one({**base, **change})["criteria"]}
        assert status[key] == "met", key
    # Just inside the normal side: not met.
    for key, change in {"egfr_fell_20pct": {"egfr_change_usual_pct": -19.9}, "rapid_decline": {"egfr_trend_per_year": -5},
                        "hyperkalemia": {"potassium_last": 5.5}, "anemia": {"hemoglobin_last": 13.0}}.items():
        status = {c["key"]: c["status"] for c in score_one({**base, **change})["criteria"]}
        assert status[key] == "not met", key
    # Women: anemia below 12.
    women = {c["key"]: c["status"] for c in score_one({**base, "female": 1, "hemoglobin_last": 12.5})["criteria"]}
    assert women["anemia"] == "not met"


def test_score_is_share_of_assessable_criteria():
    r = score_one({"egfr_last": 42, "egfr_change_usual_pct": -25, "egfr_trend_per_year": -7, "potassium_last": 6.1,
                   "hemoglobin_last": 11, "female": 0, "dx_diabetes": 1, "dx_hypertension": 0, "sbp_mean": 150})
    assert (r["criteria_met"], r["criteria_assessable"]) == (7, 8)
    assert r["score"] == pytest.approx(100 * 7 / 8)
    assert r["alert"] and len(r["alert_reasons"]) == 3


def test_missing_values_are_not_treated_as_normal():
    full = score_one({"egfr_last": 50, "potassium_last": 4.0, "dx_diabetes": 0, "dx_hypertension": 0})
    missing_k = score_one({"egfr_last": 50, "dx_diabetes": 0, "dx_hypertension": 0})
    assert missing_k["criteria_assessable"] == full["criteria_assessable"] - 1
    assert {c["key"]: c["status"] for c in missing_k["criteria"]}["hyperkalemia"] == "not assessable"
    assert missing_k["score"] > full["score"]  # the missing value did not count as a normal result
    no_egfr = score_one({"potassium_last": 6.5})
    assert no_egfr["score"] is None and no_egfr["unavailable_reason"] == "current eGFR missing"


def test_invalid_measurements():
    r = score_frame(pd.DataFrame({"egfr_last": ["not a number", 45]}))
    assert np.isnan(r["clinical_score"].iloc[0]) and not np.isnan(r["clinical_score"].iloc[1])


def test_egfr_percent_change():
    assert egfr_change_pct(80, 100) == pytest.approx(-20)
    assert egfr_change_pct(60, 50) == pytest.approx(20)
    assert np.isnan(egfr_change_pct(50, 0)) and np.isnan(egfr_change_pct(np.nan, 50)) and np.isnan(egfr_change_pct(-1, 50))


def test_every_criterion_has_a_rationale_and_source():
    assert all(c.rationale and c.reference for c in CRITERIA)
    assert not any("official" in c.reference.lower() for c in CRITERIA)


# ----------------------------------------------------------------------------- follow-up data and labels


def egfr_series(sid, days, values):
    return pd.DataFrame({"subject_id": sid, "charttime": [T0 + pd.Timedelta(days=d) for d in days], "egfr": values,
                         "creatinine": 1.0, "age": 60})


def test_followups_are_30_days_apart_and_history_uses_only_the_past():
    e = egfr_series(1, [0, 1, 10, 40, 75, 76, 200], [90, 88, 85, 80, 70, 71, 60])
    v = followup_visits(e, 30)
    assert list((v["time"] - T0).dt.days) == [0, 40, 75, 200]
    fcfg = {"min_visits": 2, "max_landmarks_per_patient": 12, "recent_days": 365}
    h = history_features(v, fcfg, seed=0)
    assert len(h) == 3  # from the 2nd follow-up on
    second = h.iloc[0]
    assert second["egfr_prev"] == 90 and second["egfr_last"] == 80  # only the earlier follow-up is history
    assert second["egfr_change_usual_pct"] == pytest.approx((80 / 90 - 1) * 100)


def test_asof_never_uses_future_results():
    points = pd.DataFrame({"row": [0], "subject_id": [1], "time": [T0 + pd.Timedelta(days=100)]})
    events = pd.DataFrame({"subject_id": [1, 1, 1], "t": [T0, T0 + pd.Timedelta(days=90), T0 + pd.Timedelta(days=101)],
                           "k": [4.0, 5.0, 9.9]})
    assert _asof(points, events, ["k"], "t", 365)[0, 0] == 5.0  # day 101 is after the visit
    assert np.isnan(_asof(points, events, ["k"], "t", 5)[0, 0])  # older than the look-back window


def label_cfg():
    return {"labels": CFG["labels"]}


def test_labels_positive_negative_and_unknown():
    points = pd.DataFrame({"subject_id": [1, 2, 3], "time": [T0] * 3, "egfr_last": [80.0, 80.0, 80.0]})
    timeline = pd.DataFrame({"ckd_time": [T0 + pd.Timedelta(days=200), pd.NaT, pd.NaT], "esrd_time": [pd.NaT] * 3,
                             "followup_end": [T0 + pd.Timedelta(days=400), T0 + pd.Timedelta(days=400),
                                              T0 + pd.Timedelta(days=100)]}, index=[1, 2, 3])
    e = pd.concat([egfr_series(s, [0], [80]) for s in (1, 2, 3)])
    out = add_labels(points, e, timeline, label_cfg())
    assert out["onset_label"].tolist()[:2] == [1.0, 0.0]
    assert np.isnan(out["onset_label"].iloc[2])  # only 100 days followed: outcome unknown, not negative


def test_progression_needs_a_confirmed_drop():
    points = pd.DataFrame({"subject_id": [1, 2], "time": [T0] * 2, "egfr_last": [50.0, 50.0]})
    timeline = pd.DataFrame({"ckd_time": [T0 - pd.Timedelta(days=10)] * 2, "esrd_time": [pd.NaT] * 2,
                             "followup_end": [T0 + pd.Timedelta(days=400)] * 2}, index=[1, 2])
    e = pd.concat([egfr_series(1, [-30, 0, 100, 140], [50, 50, 25, 26]),   # two low results 40 days apart
                   egfr_series(2, [-30, 0, 100, 300], [50, 50, 25, 49])])  # one low result only
    out = add_labels(points, e, timeline, label_cfg())
    assert out["progression_label"].tolist() == [1.0, 0.0]


def test_patient_split_keeps_each_patient_on_one_side():
    rng = np.random.default_rng(0)
    d = pd.DataFrame({"subject_id": np.repeat(np.arange(200), 5), "label": rng.integers(0, 2, 1000)})
    dev, test = patient_split(d, "label", 0.2, seed=42)
    assert set(d["subject_id"].iloc[dev]).isdisjoint(d["subject_id"].iloc[test])
    assert len(dev) + len(test) == len(d) and 0.15 < len(test) / len(d) < 0.25
    again = patient_split(d, "label", 0.2, seed=42)
    assert np.array_equal(test, again[1])  # the same patients every run


# ----------------------------------------------------------------------------- models and calibration


@pytest.fixture(scope="module")
def toy():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(600, 4))
    X[rng.random(X.shape) < 0.1] = np.nan
    y = (np.nan_to_num(X[:, 0]) + 0.5 * np.nan_to_num(X[:, 1]) + rng.normal(scale=0.7, size=600) > 0.4).astype(int)
    return X, y, ["a", "b", "c", "d"]


def test_relu_network_inference_matches_the_website_code(toy):
    X, y, cols = toy
    pre, model = fit(builder("relu_mlp", None, CFG), X, y, cols, seed=0, blanks=False)
    torch_p = model.predict_proba(pre.transform(X))[:, 1]
    cal = fit_calibration(y, torch_p)
    net = Network.from_json(network_json(model, pre, cols, ["no", "yes"], None, cal, 0.5))
    numpy_p = 1 / (1 + np.exp(-net.logits(net.preprocess(X))[:, 0]))
    assert np.max(np.abs(numpy_p - torch_p)) < 1e-5
    assert np.allclose(net.calibrated_from_logit(net.logits(net.preprocess(X))[:, 0]), calibrated(cal, torch_p), atol=1e-6)


def test_xgboost_saved_model_gives_the_same_predictions(toy, tmp_path):
    from xgboost import XGBClassifier
    X, y, cols = toy
    pre, model = fit(builder("xgboost", None, CFG), X, y, cols, seed=0, blanks=False)
    model.model.save_model(str(tmp_path / "m.ubj"))
    loaded = XGBClassifier()
    loaded.load_model(str(tmp_path / "m.ubj"))
    assert np.allclose(loaded.predict_proba(pre.transform(X))[:, 1], model.predict_proba(pre.transform(X))[:, 1], atol=1e-6)


def test_calibration_keeps_order_and_range():
    rng = np.random.default_rng(2)
    p = rng.random(500)
    y = (rng.random(500) < p ** 2).astype(int)
    q = calibrated(fit_calibration(y, p), p)
    assert np.all((q > 0) & (q < 1))
    assert np.array_equal(np.argsort(p), np.argsort(q))  # Platt scaling never reorders patients


# ----------------------------------------------------------------------------- hybrid


def test_fifty_fifty_formula():
    assert combine([60], [30])[0] == pytest.approx(45)  # the example in the brief
    assert combine([0, 100], [100, 0]).tolist() == [50, 50]


def test_missing_component_gives_no_score():
    out = combine([np.nan, 40], [30, np.nan])
    assert np.isnan(out).all()  # never zero-filled or reweighted


def test_interpretation_keeps_clinical_alerts_and_states_limits():
    r = interpret(combine([40], [2])[0], 40, 0.02, "XGBoost", "C_progression", 30, ["eGFR below 30: nephrology review"])
    assert r["final_score"] == 21.0 and r["band"] == "moderate"
    assert r["clinical_alert"] and r["alert_reasons"]  # a low ML score does not hide the alert
    assert "not a diagnosis" in r["disclaimer"] and r["window"] == "1 year after the visit"
    missing = interpret(float("nan"), None, 0.3, "ReLU neural network", "B_onset", 30, [])
    assert missing["final_score"] is None and missing["unavailable"]


def test_bands_follow_the_threshold():
    assert [b for b, _ in bands(40)] == ["lower concern", "moderate", "high", "very high"]
    assert band_of(10, 40) == "lower concern" and band_of(25, 40) == "moderate"
    assert band_of(40, 40) == "high" and band_of(75, 40) == "very high" and band_of(float("nan"), 40) is None
