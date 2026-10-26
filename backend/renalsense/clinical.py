"""Clinical assessment score, alerts and the 50:50 hybrid score for one report, as src/clinical_score.py
and src/hybrid.py compute them (the same criteria, rules and wording).

    S_clinical = 100 x (criteria met) / (criteria assessable)      an exploratory concern score
    S_final    = 0.5 x S_clinical + 0.5 x 100 x calibrated ML probability

A criterion whose values are missing is "not assessable" and counts in neither number. The website
form does not ask for urine protein, bicarbonate, phosphate or HbA1c, so proteinuria, acidosis and
high phosphate are never assessable here (diabetes uses the diagnosis only); in training these were
assessable for most visits, which the result says.
"""
from __future__ import annotations

import math

KDIGO_2024 = "KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S))"
KDIGO_ANEMIA = "KDIGO 2012 Clinical Practice Guideline for Anemia in CKD (Kidney Int Suppl 2012;2)"
KDIGO_BP = "KDIGO 2021 Clinical Practice Guideline for the Management of Blood Pressure in CKD (Kidney Int 2021;99(3S))"
ADA = "American Diabetes Association, Standards of Care in Diabetes, Classification and Diagnosis (HbA1c >= 6.5%)"


def _ge(v, limit):
    return v is not None and v >= limit


# (key, description, values needed, rule, rationale, reference) - src/clinical_score.py CRITERIA
CRITERIA = [
    ("egfr_below_60", "eGFR below 60 mL/min/1.73m² at this visit", ("egfr_last",),
     lambda d: d["egfr_last"] < 60,
     "GFR categories G3a-G5 indicate reduced filtration. One value describes this visit only; CKD needs "
     "abnormality lasting more than 3 months.", KDIGO_2024),
    ("egfr_below_30", "eGFR below 30 mL/min/1.73m² at this visit", ("egfr_last",),
     lambda d: d["egfr_last"] < 30,
     "GFR categories G4-G5 (severely decreased): the guideline's point for nephrology referral.", KDIGO_2024),
    ("egfr_fell_20pct", "eGFR at least 20% below the usual level of the previous 12 months", ("egfr_change_usual_pct",),
     lambda d: d["egfr_change_usual_pct"] <= -20,
     "A monitoring criterion, not a diagnosis: KDIGO treats a fall of 25% or more with a change of GFR "
     "category as a certain drift, and recommends repeat testing to confirm changes; 20% is the project's "
     "more sensitive monitoring level.", KDIGO_2024),
    ("rapid_decline", "eGFR trend falling faster than 5 mL/min/1.73m² per year", ("egfr_trend_per_year",),
     lambda d: d["egfr_trend_per_year"] < -5,
     "KDIGO defines rapid progression as a sustained decline in eGFR of more than 5 per year.", KDIGO_2024),
    ("proteinuria", "Urine protein 30 mg/dL or more (dipstick 1+ or higher)", ("urine_protein_last",),
     lambda d: d["urine_protein_last"] >= 2,
     "Albuminuria/proteinuria is a marker of kidney damage and of progression risk. Only dipstick protein "
     "is available here, a weaker proxy for the albumin-to-creatinine ratio (A2+).", KDIGO_2024),
    ("hyperkalemia", "Potassium above 5.5 mmol/L", ("potassium_last",),
     lambda d: d["potassium_last"] > 5.5,
     "Hyperkalemia is a recognised complication of reduced kidney function.", KDIGO_2024),
    ("acidosis", "Bicarbonate below 22 mmol/L", ("bicarbonate_last",),
     lambda d: d["bicarbonate_last"] < 22,
     "Metabolic acidosis (serum bicarbonate < 22) is a CKD complication the guideline asks to treat.", KDIGO_2024),
    ("anemia", "Hemoglobin below 13 g/dL (men) or 12 g/dL (women)", ("hemoglobin_last", "female"),
     lambda d: d["hemoglobin_last"] < (12.0 if d["female"] == 1 else 13.0),
     "Anemia definition used in CKD; it is common when kidney function falls.", KDIGO_ANEMIA),
    ("high_phosphate", "Phosphate above 4.5 mg/dL", ("phosphate_last",),
     lambda d: d["phosphate_last"] > 4.5,
     "Raised phosphate is part of CKD mineral and bone disorder.", KDIGO_2024),
    ("low_albumin", "Serum albumin below 3.5 g/dL", ("albumin_last",),
     lambda d: d["albumin_last"] < 3.5,
     "Low serum albumin accompanies protein loss and poor outcomes in kidney disease.", KDIGO_2024),
    ("diabetes", "Diabetes (diagnosis, or HbA1c 6.5% or higher)", ("dx_diabetes",),
     lambda d: d["dx_diabetes"] == 1 or _ge(d.get("hba1c_last"), 6.5),
     "Diabetes is the leading cause of CKD and a listed risk factor for it.", f"{KDIGO_2024}; {ADA}"),
    ("hypertension", "Hypertension (diagnosis, or blood pressure 140/90 or higher at this visit)", ("dx_hypertension",),
     lambda d: d["dx_hypertension"] == 1 or _ge(d.get("sbp_mean"), 140) or _ge(d.get("dbp_mean"), 90),
     "Hypertension is a listed CKD risk factor and speeds progression.", f"{KDIGO_2024}; {KDIGO_BP}"),
]

ALERTS = [
    ("egfr_fell_20pct", "eGFR is 20% or more below its usual level: repeat the test to confirm (monitoring)"),
    ("rapid_decline", "eGFR is falling faster than 5 per year (rapid decline)"),
    ("egfr_below_30", "eGFR below 30: nephrology review"),
    ("potassium_6", "Potassium 6.0 mmol/L or higher: urgent medical review"),
]

NOT_ON_FORM = "Urine protein, bicarbonate, phosphate and HbA1c are not asked for, so proteinuria, acidosis and high phosphate are not assessable."


def _present(v) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def score_one(record: dict) -> dict:
    """src/clinical_score.py score_one for a record of follow-up model columns (None = missing)."""
    status = {}
    for key, _desc, needs, met, _why, _ref in CRITERIA:
        status[key] = bool(met(record)) if all(_present(record.get(c)) for c in needs) else None
    assessable = sum(v is not None for v in status.values())
    met_count = sum(v is True for v in status.values())
    has_egfr = _present(record.get("egfr_last"))
    score = 100 * met_count / max(assessable, 1) if has_egfr and assessable > 0 else None
    flags = {"egfr_fell_20pct": status["egfr_fell_20pct"] is True, "rapid_decline": status["rapid_decline"] is True,
             "egfr_below_30": status["egfr_below_30"] is True, "potassium_6": _ge(record.get("potassium_last"), 6.0)}
    reasons = [text for key, text in ALERTS if flags[key]]
    return {
        "score": score,
        "unavailable_reason": None if has_egfr else "current eGFR missing",
        "criteria_met": met_count,
        "criteria_assessable": assessable,
        "criteria": [{"key": key, "description": desc,
                      "status": "not assessable" if status[key] is None else ("met" if status[key] else "not met"),
                      "rationale": why, "reference": ref} for key, desc, _n, _m, why, ref in CRITERIA],
        "alert": bool(reasons),
        "alert_reasons": reasons,
    }


def band_of(score: float | None, threshold: float) -> str | None:
    """src/hybrid.py bands: lower concern < T/2, moderate T/2-T, high T-(100+T)/2, very high above."""
    if score is None:
        return None
    name = "lower concern"
    for label, lower in [("lower concern", 0.0), ("moderate", threshold / 2), ("high", threshold), ("very high", (100 + threshold) / 2)]:
        if score >= lower:
            name = label
    return name


OUTCOMES = {"onset": "CKD diagnosed within 1 year (eGFR now 60 or more, no CKD yet)",
            "progression": "eGFR falls 40% below its usual level, or kidney failure, within 1 year"}


def hybrid(clinical: dict, ml_probability: float, task: str, weights: dict, threshold: float) -> dict:
    """src/hybrid.py combine + interpret: the 50:50 score is not calculated when a part is missing."""
    s_clin = clinical["score"]
    final = None if s_clin is None else weights["clinical"] * s_clin + weights["ml"] * 100 * ml_probability
    return {
        "final_score": None if final is None else round(final, 1),
        "band": band_of(final, threshold),
        "threshold": threshold,
        "band_note": "Exploratory project-specific band (from the development-selected threshold); not a KDIGO category.",
        "clinical_score": None if s_clin is None else round(s_clin, 1),
        "criteria_met": clinical["criteria_met"],
        "criteria_assessable": clinical["criteria_assessable"],
        "criteria": clinical["criteria"],
        "ml_model": "ReLU neural network (follow-up, website inputs)",
        "ml_probability_pct": round(100 * ml_probability, 1),
        "weights": weights,
        "outcome": OUTCOMES[task],
        "window": "1 year after the visit",
        "clinical_alert": clinical["alert"],
        "alert_reasons": clinical["alert_reasons"],
        "not_on_form": NOT_ON_FORM,
        "unavailable": None if final is not None else "Clinical score or ML prediction missing: the 50:50 score was not calculated.",
        "disclaimer": "An exploratory decision score from hospital records, not a diagnosis or a probability of CKD; "
                      "it does not replace clinical assessment.",
    }
