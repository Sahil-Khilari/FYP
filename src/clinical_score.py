"""Exploratory rule-based clinical assessment score (0-100) for RenalSense.

This is NOT an official KDIGO score and NOT a calibrated probability of any outcome. It is a
transparent "clinical concern" measure: the share of KDIGO-informed concern criteria that are met,
among the criteria that can be assessed from the available values.

    S_clinical = 100 x (criteria met) / (criteria assessable)

  - Every criterion counts equally. No criterion is given extra points, because the project has no
    validated basis for unequal weights; equal counting is the least arbitrary, documented choice.
  - Missing values are never treated as normal: a criterion whose values are missing is "not
    assessable" and left out of both counts. The number assessable is reported with the score.
  - The score needs the current eGFR; without it, it is not calculated (reason given).
  - Current findings (this visit's values and the trend up to it) are described, never future
    outcomes. One eGFR below 60 is reported as reduced filtration at this visit, not as CKD.

Separately, a rule-based alert lists findings that call for prompt clinical attention. The alert
is reported on its own and is never hidden or reduced by a low ML score (src/hybrid.py).

The functions work on any table (pandas) or single record (dict) with the follow-up columns of
src/followup.py: egfr_last, egfr_change_usual_pct, egfr_trend_per_year, urine_protein_last,
potassium_last, bicarbonate_last, hemoglobin_last, female, phosphate_last, albumin_last,
dx_diabetes, hba1c_last, dx_hypertension, sbp_mean, dbp_mean.
"""
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Criterion:
    key: str
    description: str
    needs: tuple            # columns that must all be present for the criterion to be assessable
    met: Callable           # DataFrame -> boolean Series (evaluated only where assessable)
    rationale: str
    reference: str


KDIGO_2024 = "KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S))"
KDIGO_ANEMIA = "KDIGO 2012 Clinical Practice Guideline for Anemia in CKD (Kidney Int Suppl 2012;2)"
KDIGO_BP = "KDIGO 2021 Clinical Practice Guideline for the Management of Blood Pressure in CKD (Kidney Int 2021;99(3S))"
ADA = "American Diabetes Association, Standards of Care in Diabetes, Classification and Diagnosis (HbA1c >= 6.5%)"

CRITERIA = [
    Criterion("egfr_below_60", "eGFR below 60 mL/min/1.73m² at this visit", ("egfr_last",),
              lambda d: d["egfr_last"] < 60,
              "GFR categories G3a-G5 indicate reduced filtration. One value describes this visit only; CKD needs "
              "abnormality lasting more than 3 months.", KDIGO_2024),
    Criterion("egfr_below_30", "eGFR below 30 mL/min/1.73m² at this visit", ("egfr_last",),
              lambda d: d["egfr_last"] < 30,
              "GFR categories G4-G5 (severely decreased): the guideline's point for nephrology referral.", KDIGO_2024),
    Criterion("egfr_fell_20pct", "eGFR at least 20% below the usual level of the previous 12 months",
              ("egfr_change_usual_pct",), lambda d: d["egfr_change_usual_pct"] <= -20,
              "A monitoring criterion, not a diagnosis: KDIGO treats a fall of 25% or more with a change of GFR "
              "category as a certain drift, and recommends repeat testing to confirm changes; 20% is the project's "
              "more sensitive monitoring level.", KDIGO_2024),
    Criterion("rapid_decline", "eGFR trend falling faster than 5 mL/min/1.73m² per year", ("egfr_trend_per_year",),
              lambda d: d["egfr_trend_per_year"] < -5,
              "KDIGO defines rapid progression as a sustained decline in eGFR of more than 5 per year.", KDIGO_2024),
    Criterion("proteinuria", "Urine protein 30 mg/dL or more (dipstick 1+ or higher)", ("urine_protein_last",),
              lambda d: d["urine_protein_last"] >= 2,
              "Albuminuria/proteinuria is a marker of kidney damage and of progression risk. Only dipstick protein "
              "is available here, a weaker proxy for the albumin-to-creatinine ratio (A2+).", KDIGO_2024),
    Criterion("hyperkalemia", "Potassium above 5.5 mmol/L", ("potassium_last",),
              lambda d: d["potassium_last"] > 5.5,
              "Hyperkalemia is a recognised complication of reduced kidney function.", KDIGO_2024),
    Criterion("acidosis", "Bicarbonate below 22 mmol/L", ("bicarbonate_last",),
              lambda d: d["bicarbonate_last"] < 22,
              "Metabolic acidosis (serum bicarbonate < 22) is a CKD complication the guideline asks to treat.", KDIGO_2024),
    Criterion("anemia", "Hemoglobin below 13 g/dL (men) or 12 g/dL (women)", ("hemoglobin_last", "female"),
              lambda d: d["hemoglobin_last"] < np.where(d["female"] == 1, 12.0, 13.0),
              "Anemia definition used in CKD; it is common when kidney function falls.", KDIGO_ANEMIA),
    Criterion("high_phosphate", "Phosphate above 4.5 mg/dL", ("phosphate_last",),
              lambda d: d["phosphate_last"] > 4.5,
              "Raised phosphate is part of CKD mineral and bone disorder.", KDIGO_2024),
    Criterion("low_albumin", "Serum albumin below 3.5 g/dL", ("albumin_last",),
              lambda d: d["albumin_last"] < 3.5,
              "Low serum albumin accompanies protein loss and poor outcomes in kidney disease.", KDIGO_2024),
    Criterion("diabetes", "Diabetes (diagnosis, or HbA1c 6.5% or higher)", ("dx_diabetes",),
              lambda d: (d["dx_diabetes"] == 1) | (d["hba1c_last"] >= 6.5) if "hba1c_last" in d else d["dx_diabetes"] == 1,
              "Diabetes is the leading cause of CKD and a listed risk factor for it.", f"{KDIGO_2024}; {ADA}"),
    Criterion("hypertension", "Hypertension (diagnosis, or blood pressure 140/90 or higher at this visit)", ("dx_hypertension",),
              lambda d: (d["dx_hypertension"] == 1) | (d.get("sbp_mean", pd.Series(np.nan, index=d.index)) >= 140)
              | (d.get("dbp_mean", pd.Series(np.nan, index=d.index)) >= 90),
              "Hypertension is a listed CKD risk factor and speeds progression.", f"{KDIGO_2024}; {KDIGO_BP}"),
]

# Findings reported as an alert regardless of any score.
ALERTS = [
    ("egfr_fell_20pct", "eGFR is 20% or more below its usual level: repeat the test to confirm (monitoring)"),
    ("rapid_decline", "eGFR is falling faster than 5 per year (rapid decline)"),
    ("egfr_below_30", "eGFR below 30: nephrology review"),
    ("potassium_6", "Potassium 6.0 mmol/L or higher: urgent medical review"),
]

REQUIRED = ("egfr_last",)


def _frame(data) -> pd.DataFrame:
    df = pd.DataFrame([data]) if isinstance(data, dict) else data.copy()
    for c in {n for cr in CRITERIA for n in cr.needs} | {"hba1c_last", "sbp_mean", "dbp_mean"}:
        if c not in df:
            df[c] = np.nan
    return df.apply(pd.to_numeric, errors="coerce")


def egfr_change_pct(current, previous):
    """Percent change from previous to current eGFR (negative = fall). NaN if either is missing or invalid."""
    current, previous = np.asarray(current, dtype=float), np.asarray(previous, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = (current / previous - 1) * 100
    return np.where((previous > 0) & (current >= 0), out, np.nan)


def score_frame(data) -> pd.DataFrame:
    """One row per record: each criterion (True / False / NaN = not assessable), the counts, the score
    (NaN with a reason when it cannot be calculated) and the alert."""
    df = _frame(data)
    out = pd.DataFrame(index=df.index)
    for cr in CRITERIA:
        assessable = df[list(cr.needs)].notna().all(axis=1)
        met = pd.Series(cr.met(df), index=df.index).astype(bool)
        out[cr.key] = np.where(assessable, met.astype(float), np.nan)
    status = out[[cr.key for cr in CRITERIA]]
    out["criteria_assessable"] = status.notna().sum(axis=1)
    out["criteria_met"] = (status == 1).sum(axis=1)
    has_required = df[list(REQUIRED)].notna().all(axis=1)
    out["clinical_score"] = np.where(has_required & (out["criteria_assessable"] > 0),
                                     100 * out["criteria_met"] / out["criteria_assessable"].clip(lower=1), np.nan)
    out["score_unavailable_reason"] = np.where(has_required, "", "current eGFR missing")

    flags = {
        "egfr_fell_20pct": out["egfr_fell_20pct"] == 1,
        "rapid_decline": out["rapid_decline"] == 1,
        "egfr_below_30": out["egfr_below_30"] == 1,
        "potassium_6": df["potassium_last"] >= 6.0,
    }
    reasons = [[text for key, text in ALERTS if flags[key].iloc[i]] for i in range(len(df))]
    out["clinical_alert"] = [bool(r) for r in reasons]
    out["alert_reasons"] = ["; ".join(r) for r in reasons]
    return out


def score_one(record: dict) -> dict:
    """The clinical assessment of one patient visit, for the website and reports."""
    row = score_frame(record).iloc[0]
    score = row["clinical_score"]
    return {
        "score": None if np.isnan(score) else float(score),
        "unavailable_reason": row["score_unavailable_reason"] or None,
        "criteria_met": int(row["criteria_met"]),
        "criteria_assessable": int(row["criteria_assessable"]),
        "criteria": [{"key": cr.key, "description": cr.description,
                      "status": "not assessable" if np.isnan(row[cr.key]) else ("met" if row[cr.key] == 1 else "not met"),
                      "rationale": cr.rationale, "reference": cr.reference} for cr in CRITERIA],
        "alert": bool(row["clinical_alert"]),
        "alert_reasons": [r for r in row["alert_reasons"].split("; ") if r],
    }
