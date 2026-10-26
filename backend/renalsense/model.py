"""Runs one RenalSense assessment with the exported app models (backend/model/models.json).

The networks are the ReLU models trained by `python -m src.export_frontend` on MIMIC-IV; this
module reproduces, step by step, what scikit-learn and PyTorch do in the training pipeline:
  1. SimpleImputer(strategy="median", add_indicator=True), then StandardScaler
  2. Linear -> ReLU -> ... -> Linear, then sigmoid (two classes) or softmax (three classes)

An assessment gives:
  - eGFR: entered, or calculated from creatinine with CKD-EPI 2021 (race-free).
  - Stage: KDIGO GFR category of that eGFR, shown as three stages (mild G1-G2, moderate G3,
    severe G4-G5). The stage model (trained without creatinine and eGFR) gives an independent
    estimate of the same three stages; its probability for the eGFR stage is the "agreement".
  - 1-year risk: the onset model when eGFR >= 60, the progression model when eGFR < 60. The
    network output is calibrated (Platt scaling fitted on development data) so it reads as a chance.
  - Factors: exact SHAP values. The patient's entered values are compared with a typical patient of
    the model's training data (median of each value, "No" for each condition). Each factor's SHAP
    value is its average effect on the risk over every combination of patient and typical values;
    the values add up exactly to the difference between the two risks.
  - Follow-up: when the user has an earlier report 30-365 days before this one, the 1-year risk comes
    from the follow-up models instead (backend/model/hybrid, src/followup.py): the same form values
    plus the eGFR history (history.py), with the clinical score and the 50:50 hybrid score
    (clinical.py). Onset when eGFR >= 60 and no CKD, progression when CKD is confirmed by the lab
    rule; otherwise, or without such a report, the snapshot models above.
tests/test_model.py checks this module against PyTorch (fixtures.json) and against the original
browser implementation (tests/data/ts_reference.json).
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Callable

import numpy as np

from . import clinical
from .history import HISTORY, Report, carry_forward, ckd_at, history_features, parse_day

MAX_SHAP_GROUPS = 13

# ----------------------------------------------------------------------------- the networks


@dataclass
class Network:
    classes: list[str]
    cutoff: float | None
    calibration: dict | None
    columns: list[str]
    kept: np.ndarray
    medians: np.ndarray
    indicator: np.ndarray
    mean: np.ndarray
    scale: np.ndarray
    weights: list[np.ndarray]  # out x in
    biases: list[np.ndarray]
    test_roc_auc: float

    @classmethod
    def from_json(cls, m: dict) -> "Network":
        p = m["preprocess"]
        return cls(
            classes=m["classes"],
            cutoff=m["cutoff"],
            calibration=m.get("calibration"),
            columns=p["columns"],
            kept=np.asarray(p["kept"], dtype=int),
            medians=np.asarray(p["medians"], dtype=float),
            indicator=np.asarray(p["indicator"], dtype=int),
            mean=np.asarray(p["mean"], dtype=float),
            scale=np.asarray(p["scale"], dtype=float),
            weights=[np.asarray(layer["weight"], dtype=float).reshape(layer["out"], layer["in"]) for layer in m["layers"]],
            biases=[np.asarray(layer["bias"], dtype=float) for layer in m["layers"]],
            test_roc_auc=float(m["test_roc_auc"]),
        )

    def preprocess(self, rows: np.ndarray) -> np.ndarray:
        """Rows of model columns (NaN = not measured) -> network inputs."""
        rows = np.atleast_2d(rows)
        missing = np.isnan(rows)
        imputed = np.where(missing[:, self.kept], self.medians[self.kept], rows[:, self.kept])
        flags = missing[:, self.indicator].astype(float)
        return (np.hstack([imputed, flags]) - self.mean) / self.scale

    def source_columns(self) -> np.ndarray:
        """Model column that each network input comes from (a value or its "was missing" flag)."""
        return np.concatenate([self.kept, self.indicator])

    def logits(self, x: np.ndarray) -> np.ndarray:
        h = x
        last = len(self.weights) - 1
        for k, (w, b) in enumerate(zip(self.weights, self.biases)):
            h = h @ w.T + b
            if k < last:
                h = np.maximum(h, 0.0)
        return h

    def predict_proba(self, row: np.ndarray) -> np.ndarray:
        """Raw class probabilities for one row, in the order of self.classes."""
        z = self.logits(self.preprocess(row))[0]
        if z.shape[0] == 1:
            p = 1 / (1 + math.exp(-z[0]))
            return np.array([1 - p, p])
        e = np.exp(z - z.max())
        return e / e.sum()

    def calibrated_from_logit(self, z: np.ndarray) -> np.ndarray:
        c = self.calibration
        zc = c["slope"] * z + c["intercept"] if c else z
        return 1 / (1 + np.exp(-zc))

    def calibrate(self, p: float) -> float:
        q = min(max(p, 1e-6), 1 - 1e-6)
        return float(self.calibrated_from_logit(np.array(math.log(q / (1 - q)))))


def shapley(net: Network, row: np.ndarray, reference: np.ndarray, groups: list[list[int]],
            output: Callable[[np.ndarray], np.ndarray]) -> tuple[float, float, np.ndarray]:
    """Exact Shapley values of output(logits) over groups of model columns.

    Coalition S = the patient's values for the groups in S, the reference for the others
    (columns in no group keep the patient's value). Every coalition is evaluated in one batch.
    Returns (output for the reference, output for the patient, one value per group).
    """
    n = len(groups)
    if n > MAX_SHAP_GROUPS:
        raise ValueError(f"At most {MAX_SHAP_GROUPS} groups, got {n}")
    grouped = {j for g in groups for j in g}
    ref = np.array([reference[j] if j in grouped else row[j] for j in range(len(row))], dtype=float)
    px = net.preprocess(row)[0]
    pr = net.preprocess(ref)[0]
    group_of_column = np.full(len(row), -1)
    for g, cols in enumerate(groups):
        group_of_column[cols] = g
    input_group = group_of_column[net.source_columns()]  # group of every network input, -1 = none

    masks = np.arange(1 << n)
    if n:
        member = (masks[:, None] >> np.arange(n)[None, :]) & 1  # coalitions x groups
        takes_patient = np.zeros((len(masks), len(px)), dtype=bool)
        has_group = input_group >= 0
        takes_patient[:, has_group] = member[:, input_group[has_group]].astype(bool)
    else:
        takes_patient = np.zeros((1, len(px)), dtype=bool)
    x = np.where(takes_patient, px, pr)
    v = output(net.logits(x))

    sizes = np.array([bin(m).count("1") for m in masks])
    fact = [math.factorial(k) for k in range(n + 1)]
    weight = np.array([fact[s] * fact[n - s - 1] / fact[n] for s in range(n)]) if n else np.array([])
    values = np.zeros(n)
    for i in range(n):
        without = masks[(masks >> i) & 1 == 0]
        values[i] = np.sum(weight[sizes[without]] * (v[without | (1 << i)] - v[without]))
    return float(v[0]), float(v[-1]), values


# ----------------------------------------------------------------------------- inputs -> features


def js_round1(v: float) -> float:
    """Round to one decimal like JavaScript's Math.round(v * 10) / 10."""
    return math.floor(v * 10 + 0.5) / 10


def fmt(v: Any) -> str:
    """A number as JavaScript prints it in a template string (138.0 -> "138")."""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def has(v: Any) -> bool:
    return v is not None


def egfr_ckd_epi_2021(creatinine: float, age: float, female: bool) -> float:
    """CKD-EPI 2021 race-free eGFR (mL/min/1.73 m²), same formula as src/labels.py."""
    kappa = 0.7 if female else 0.9
    alpha = -0.241 if female else -0.302
    ratio = creatinine / kappa
    egfr = 142 * min(ratio, 1) ** alpha * max(ratio, 1) ** -1.2 * 0.9938 ** age
    return egfr * (1.012 if female else 1)


def bun_from_input(i: dict) -> float | None:
    """Blood urea nitrogen in mg/dL: the "Blood Urea" field, or "Urea" converted (urea = BUN × 2.14)."""
    if i.get("bloodUrea") is not None:
        return i["bloodUrea"]
    if i.get("urea") is not None:
        return i["urea"] / 2.14
    return None


LAB_STATS = ["first", "last", "min", "max", "mean"]


def feature_values(i: dict, egfr: float | None) -> dict[str, float | None]:
    """Named feature values for one assessment. A single set of results gives first = last = min =
    max = mean = the value and count = 1; tests not entered are "not measured" (count 0)."""
    v: dict[str, float | None] = {
        "age": i.get("age"),
        "female": 1 if i.get("gender") == "female" else 0 if i.get("gender") == "male" else None,
    }
    bun = bun_from_input(i)
    labs = {"creatinine": i.get("serumCreatinine"), "egfr": egfr, "bun": bun, "albumin": i.get("albumin"),
            "sodium": i.get("sodium"), "potassium": i.get("potassium"), "hemoglobin": i.get("hemoglobin")}
    for lab, value in labs.items():
        if value is None:
            continue
        for stat in LAB_STATS:
            v[f"{lab}_{stat}"] = value
        v[f"{lab}_count"] = 1
        v[f"{lab}_slope"] = None  # a trend needs at least two tests
    if bun is not None and i.get("serumCreatinine"):
        v["bun_creatinine_ratio"] = bun / i["serumCreatinine"]
    v["sbp_mean"] = i.get("systolicBP")
    v["dbp_mean"] = i.get("diastolicBP")
    v["weight_kg_last"] = i.get("weight")
    v["height_cm_last"] = i.get("height")
    w, h = i.get("weight"), i.get("height")
    v["bmi_last"] = w / (h / 100) ** 2 if w and h else None
    v["dx_hypertension"] = 1 if i.get("hypertension") else 0
    v["dx_diabetes"] = 1 if i.get("diabetes") else 0
    v["dx_cardiovascular"] = 1 if i.get("cardiovascularDisease") else 0
    v["n_admissions"] = 1
    v["hospital_days"] = None
    v["any_icu"] = 0
    return v


def feature_row(columns: list[str], values: dict[str, float | None]) -> np.ndarray:
    """Feature row in model column order (NaN = not measured)."""
    row = []
    for col in columns:
        if col in values:
            value = values[col]
            row.append(np.nan if value is None or (isinstance(value, float) and math.isnan(value)) else float(value))
        elif col.endswith("_count") or col.startswith(("dx_", "rx_")) or col == "any_icu":
            row.append(0.0)
        elif col.endswith(("_first", "_last", "_min", "_max", "_mean", "_slope", "_ratio")) or col.startswith("urine_protein_") or col == "hospital_days":
            row.append(np.nan)
        else:
            raise ValueError(f"Unknown model feature: {col}")
    return np.array(row, dtype=float)


# ----------------------------------------------------------------------------- explanation factors


@dataclass
class Factor:
    key: str
    feature: str
    unit: str | None
    columns: list[str]
    present: Callable[[dict], bool]
    value: Callable[[dict, float], Any]
    typical: Callable[[dict], Any]


def _bmi_value(i: dict) -> Any:
    if has(i.get("weight")) and has(i.get("height")):
        return js_round1(i["weight"] / (i["height"] / 100) ** 2)
    return f"{fmt(i['weight'])} kg" if has(i.get("weight")) else f"{fmt(i['height'])} cm"


def _bp_value(i: dict) -> str:
    sbp, dbp = i.get("systolicBP"), i.get("diastolicBP")
    if has(dbp):
        return f"{fmt(sbp) if has(sbp) else '?'}/{fmt(dbp)}"
    return fmt(sbp)


def _yes_no(v: Any) -> str:
    return "Yes" if v else "No"


def _history_value(h: dict) -> str:
    if h.get("egfr_change_usual_pct") is not None:
        return f"{h['egfr_change_usual_pct']:+.0f}% vs usual 12-month eGFR"
    return f"{h['egfr_change_prev']:+.1f} since the previous report"


FACTORS = [
    Factor("egfr", "eGFR", "mL/min/1.73m²", ["egfr_last", "creatinine_last"], lambda i: True,
           lambda i, e: js_round1(e), lambda r: js_round1(r["egfr_last"])),
    Factor("bun", "Blood Urea Nitrogen", "mg/dL", ["bun_last"], lambda i: bun_from_input(i) is not None,
           lambda i, e: js_round1(bun_from_input(i) or 0), lambda r: js_round1(r["bun_last"])),
    Factor("albumin", "Albumin", "g/dL", ["albumin_last"], lambda i: has(i.get("albumin")),
           lambda i, e: i["albumin"], lambda r: js_round1(r["albumin_last"])),
    Factor("sodium", "Sodium", "mEq/L", ["sodium_last"], lambda i: has(i.get("sodium")),
           lambda i, e: i["sodium"], lambda r: js_round1(r["sodium_last"])),
    Factor("potassium", "Potassium", "mEq/L", ["potassium_last"], lambda i: has(i.get("potassium")),
           lambda i, e: i["potassium"], lambda r: js_round1(r["potassium_last"])),
    Factor("hemoglobin", "Hemoglobin", "g/dL", ["hemoglobin_last"], lambda i: has(i.get("hemoglobin")),
           lambda i, e: i["hemoglobin"], lambda r: js_round1(r["hemoglobin_last"])),
    Factor("bp", "Blood Pressure", "mmHg", ["sbp_mean", "dbp_mean"],
           lambda i: has(i.get("systolicBP")) or has(i.get("diastolicBP")), lambda i, e: _bp_value(i),
           lambda r: f"{math.floor(r['sbp_mean'] + 0.5)}/{math.floor(r['dbp_mean'] + 0.5)}"),
    Factor("bmi", "BMI", "kg/m²", ["bmi_last", "weight_kg_last", "height_cm_last"],
           lambda i: has(i.get("weight")) or has(i.get("height")), lambda i, e: _bmi_value(i),
           lambda r: js_round1(r["bmi_last"])),
    Factor("age", "Age", "years", ["age"], lambda i: has(i.get("age")), lambda i, e: i["age"],
           lambda r: math.floor(r["age"] + 0.5)),
    Factor("diabetes", "Diabetes", None, ["dx_diabetes"], lambda i: has(i.get("diabetes")),
           lambda i, e: _yes_no(i["diabetes"]), lambda r: "No"),
    Factor("hypertension", "Hypertension", None, ["dx_hypertension"], lambda i: has(i.get("hypertension")),
           lambda i, e: _yes_no(i["hypertension"]), lambda r: "No"),
    Factor("cvd", "Cardiovascular Disease", None, ["dx_cardiovascular"], lambda i: has(i.get("cardiovascularDisease")),
           lambda i, e: _yes_no(i["cardiovascularDisease"]), lambda r: "No"),
    # Follow-up models only: the eGFR history from earlier reports, as one factor.
    Factor("history", "eGFR History", None, HISTORY, lambda i: "_history" in i,
           lambda i, e: _history_value(i["_history"]), lambda r: f"{r['egfr_change_usual_pct']:+.0f}% vs usual 12-month eGFR"),
]

OPTIONAL_INPUTS: list[tuple[str, Callable[[dict], bool]]] = [
    ("Blood urea", lambda i: bun_from_input(i) is not None),
    ("Albumin", lambda i: has(i.get("albumin"))),
    ("Sodium", lambda i: has(i.get("sodium"))),
    ("Potassium", lambda i: has(i.get("potassium"))),
    ("Hemoglobin", lambda i: has(i.get("hemoglobin"))),
    ("Systolic blood pressure", lambda i: has(i.get("systolicBP"))),
    ("Diastolic blood pressure", lambda i: has(i.get("diastolicBP"))),
    ("Weight", lambda i: has(i.get("weight"))),
    ("Height", lambda i: has(i.get("height"))),
    ("Diabetes", lambda i: has(i.get("diabetes"))),
    ("Hypertension", lambda i: has(i.get("hypertension"))),
    ("Cardiovascular disease", lambda i: has(i.get("cardiovascularDisease"))),
]


def typical_values(net: Network) -> dict[str, float]:
    """The typical patient: the training median of every value ("No" for the conditions)."""
    return {c: 0.0 if c.startswith("dx_") else float(net.medians[j]) for j, c in enumerate(net.columns)}


def explain_risk(net: Network, i: dict, egfr: float, row: np.ndarray) -> tuple[float, float, list[dict]]:
    """SHAP explanation of the calibrated risk. Values not entered stay "not measured" for both the
    patient and the typical patient, so they take no part."""
    typical = typical_values(net)
    reference = row.copy()
    shown = [f for f in FACTORS if f.present(i)]
    groups: list[list[int]] = []
    group_of: dict[str, int] = {}
    for f in shown:
        cols = [net.columns.index(c) for c in f.columns if c in net.columns]
        cols = [j for j in cols if not np.isnan(row[j])]
        for j in cols:
            reference[j] = typical[net.columns[j]]
        if any(row[j] != reference[j] for j in cols):  # equal to the typical value: SHAP value 0
            group_of[f.key] = len(groups)
            groups.append(cols)
    base, full, values = shapley(net, row, reference, groups, lambda z: net.calibrated_from_logit(z[:, 0]))
    total = float(np.sum(np.abs(values)))

    factors = []
    for f in shown:
        g = group_of.get(f.key)
        phi = float(values[g]) if g is not None else 0.0
        direction = "increases_risk" if phi > 0.005 else "decreases_risk" if phi < -0.005 else "neutral"
        typical_value = f.typical(typical)
        unit = f" {f.unit}" if f.unit and isinstance(typical_value, (int, float)) else ""
        versus = f"a typical patient ({fmt(typical_value)}{unit})"
        if direction == "neutral":
            explanation = f"Makes little difference to the estimated 1-year chance compared with {versus}."
        else:
            verb = "raises" if direction == "increases_risk" else "lowers"
            explanation = f"Compared with {versus}, this {verb} the estimated 1-year chance by {abs(phi * 100):.1f} percentage points."
        factor = {"key": f.key, "feature": f.feature, "value": f.value(i, egfr)}
        if f.unit:
            factor["unit"] = f.unit
        factors.append({
            **factor, "importance": abs(phi) / total if total > 0 else 0.0, "contribution": phi,
            "typical_value": typical_value, "direction": direction, "explanation": explanation,
        })
    return base, full, factors


# ----------------------------------------------------------------------------- the assessment


def stage_from_egfr(egfr: float) -> int:
    if egfr >= 90:
        return 1
    if egfr >= 60:
        return 2
    if egfr >= 30:
        return 3
    if egfr >= 15:
        return 4
    return 5


def stage_class_index(stage: int) -> int:
    """Index of the stage model's class (mild G1-G2, moderate G3, severe G4-G5) of a stage."""
    return 0 if stage <= 2 else 1 if stage == 3 else 2


def risk_level(probability: float, cutoff: float) -> str:
    """Risk level relative to the model's F1-optimal cutoff (on the calibrated scale)."""
    if probability < cutoff / 2:
        return "low"
    if probability < cutoff:
        return "moderate"
    if probability < (1 + cutoff) / 2:
        return "high"
    return "very_high"


# The progression model was trained on patients not yet in kidney failure (src/cohort.py), so below
# eGFR 15 its estimate does not describe what matters for the patient.
KIDNEY_FAILURE_NOTE = ("eGFR below 15 is in the kidney failure range. The progression model was trained on patients "
                       "who were not yet in kidney failure, so this 1-year estimate does not apply: please seek "
                       "specialist (nephrology) care promptly.")


class AssessmentError(ValueError):
    """The input cannot be assessed (the message is shown to the user)."""


# What each 1-year risk is the chance of (the same outcomes for the snapshot and follow-up models).
RISK_OUTCOMES = {"onset": "1-year chance of developing CKD",
                 "progression": "1-year chance of progression (eGFR falls 40% or more, or kidney failure)"}


def egfr_of(i: dict) -> float | None:
    """The eGFR an assessment uses: entered, or calculated from creatinine (male or female sex only)."""
    if has(i.get("egfr")):
        return js_round1(i["egfr"])
    if i.get("serumCreatinine") and i.get("age") is not None and i.get("gender") in ("female", "male"):
        return js_round1(egfr_ckd_epi_2021(i["serumCreatinine"], i["age"], i["gender"] == "female"))
    return None


class Assessor:
    def __init__(self, models_path: Path, hybrid_dir: Path | None = None):
        raw = Path(models_path).read_bytes()
        models = json.loads(raw)
        self.stage = Network.from_json(models["A_stage"])
        self.onset = Network.from_json(models["B_onset"])
        self.progression = Network.from_json(models["C_progression"])
        digest = hashlib.sha256(raw)

        # Follow-up models (website inputs + eGFR history) and the hybrid settings, when present.
        hybrid_dir = Path(hybrid_dir) if hybrid_dir else Path(models_path).parent / "hybrid"
        self.followup: dict[str, tuple[Network, dict]] = {}
        self.hybrid_weights: dict | None = None
        if (hybrid_dir / "hybrid.json").exists():
            settings_raw = (hybrid_dir / "hybrid.json").read_bytes()
            settings = json.loads(settings_raw)
            digest.update(settings_raw)
            self.hybrid_weights = settings["weights"]
            for task, name in (("onset", "B_onset"), ("progression", "C_progression")):
                entry = settings["tasks"][name]["website_relu_mlp"]
                net_raw = (hybrid_dir / entry["model_file"]).read_bytes()
                digest.update(net_raw)
                self.followup[task] = (Network.from_json(json.loads(net_raw)), entry)
        self.version = "renalsense-" + digest.hexdigest()[:12]

    def _row(self, net: Network, i: dict, egfr: float | None) -> np.ndarray:
        return feature_row(net.columns, feature_values(i, egfr))

    def _followup_route(self, i: dict, egfr: float, earlier: list[dict]) -> tuple[dict | None, str | None]:
        """Task, history and current values for the follow-up models, or (None, why they do not apply)."""
        day = parse_day(i.get("report_date"))
        if day is None:
            return None, "the report has no date"
        reports = []
        for e in earlier:
            d, g = parse_day(e.get("report_date")), egfr_of(e)
            if d is not None and g is not None and d <= day:
                reports.append(Report(d, g, e))
        ckd = ckd_at(reports + [Report(day, egfr, i)], day)
        if egfr >= 60 and not ckd:  # src/followup.py:190
            task = "onset"
        elif ckd and egfr >= 15:  # src/followup.py:198 (not in kidney failure)
            task = "progression"
        elif egfr < 15:
            return None, "eGFR is below 15 (kidney failure range), outside the follow-up models"
        else:
            return None, ("eGFR is below 60 but CKD is not confirmed yet (eGFR below 60 on two reports at least "
                          "90 days apart), so neither follow-up model applies")
        hist, why = history_features(reports, day, egfr)
        if hist is None:
            return None, why
        values, carried = carry_forward(i, reports, day)
        previous = day - timedelta(days=int(hist["days_since_prev"]))
        return {"task": task, "history": hist, "values": values, "carried": carried, "ckd": ckd,
                "previous_report_date": previous.isoformat()}, None

    def assess(self, i: dict, earlier: list[dict] | None = None) -> dict:
        """One assessment. `earlier` are the user's other reports (input values with report_date) that may
        serve as this report's history; only those dated before it are used."""
        if i.get("age") is None or i.get("serumCreatinine") is None:
            raise AssessmentError("Age and serum creatinine are required.")
        female = i.get("gender") == "female"
        entered = has(i.get("egfr"))
        if not entered and i.get("gender") not in ("female", "male"):
            raise AssessmentError("eGFR must be entered when sex is not male or female.")
        egfr = js_round1(i["egfr"] if entered else egfr_ckd_epi_2021(i["serumCreatinine"], i["age"], female))
        stage = stage_from_egfr(egfr)

        stage_probs = self.stage.predict_proba(self._row(self.stage, i, egfr))
        predicted = int(np.argmax(stage_probs))

        route, fallback = (None, None)
        if earlier is not None and self.followup:
            route, fallback = self._followup_route(i, egfr, earlier)
        hybrid = None
        if route:
            task, values, hist = route["task"], route["values"], route["history"]
            net, entry = self.followup[task]
            cutoff = entry["ml_threshold_pct"] / 100  # chosen on development data, calibrated scale
            row = feature_row(net.columns, {**feature_values(values, egfr), **hist})
            typical_p, p, factors = explain_risk(net, {**values, "_history": hist}, egfr, row)
            record = {"egfr_last": egfr, "egfr_change_usual_pct": hist["egfr_change_usual_pct"],
                      "egfr_trend_per_year": hist["egfr_trend_per_year"], "potassium_last": values.get("potassium"),
                      "hemoglobin_last": values.get("hemoglobin"), "albumin_last": values.get("albumin"),
                      "female": 1 if female else 0 if values.get("gender") == "male" else None,
                      "dx_diabetes": 1 if values.get("diabetes") else 0, "dx_hypertension": 1 if values.get("hypertension") else 0,
                      "sbp_mean": values.get("systolicBP"), "dbp_mean": values.get("diastolicBP")}
            hybrid = clinical.hybrid(clinical.score_one(record), p, task, self.hybrid_weights, entry["hybrid_threshold"])
            model_info = {"model": "followup", "history": {**hist, "previous_report_date": route["previous_report_date"],
                                                           "ckd_confirmed": route["ckd"], "carried_forward": route["carried"]}}
        else:
            values = i
            task = "onset" if egfr >= 60 else "progression"
            net = self.onset if task == "onset" else self.progression
            cutoff = net.calibrate(net.cutoff if net.cutoff is not None else 0.5)
            typical_p, p, factors = explain_risk(net, i, egfr, self._row(net, i, egfr))
            model_info = {"model": "snapshot", **({"fallback_reason": fallback} if fallback else {})}

        increasing = sorted((f for f in factors if f["direction"] == "increases_risk"), key=lambda f: -f["importance"])
        return {
            "stage": stage,
            "confidence": float(stage_probs[stage_class_index(stage)]),
            "egfr": egfr,
            "creatinine": i["serumCreatinine"],
            "egfr_source": "entered" if entered else "calculated",
            "missing_inputs": [label for label, present in OPTIONAL_INPUTS if not present(values)],
            "risk_level": risk_level(p, cutoff),
            "feature_importance": factors,
            "stage_model": {"classes": self.stage.classes, "probabilities": [float(x) for x in stage_probs], "predicted": predicted},
            "risk": {"task": task, "outcome": RISK_OUTCOMES[task], "probability": p, "cutoff": cutoff, "horizon_years": 1,
                     "model_test_roc_auc": net.test_roc_auc, "typical_probability": typical_p, **model_info,
                     **({"note": KIDNEY_FAILURE_NOTE} if egfr < 15 else {})},
            "hybrid": hybrid,
            "outcome": {
                "survival_probability": 1 - p,
                "time_horizon": "1-year horizon",
                "model_confidence": net.test_roc_auc,
                "contributing_factors": [f["feature"] for f in increasing[:4]],
            },
            "model_version": self.version,
        }
