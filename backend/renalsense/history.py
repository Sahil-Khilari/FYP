"""A report's follow-up history, from the user's earlier reports, as the follow-up models were trained
(src/followup.py, configs/full.yaml section `followup`).

  - Follow-ups: report days; a follow-up is a day at least GAP_DAYS (30) after the previous follow-up
    (followup.py:71-87). Earlier reports on the same day are one follow-up, with the median eGFR.
  - The current report is a prediction point when the last earlier follow-up is 30 to 365 days before
    it; otherwise the snapshot models are used. Training left out every patient with a gap over 365
    days between follow-ups, so history starts after the last such gap.
  - History inputs: exactly followup.py:98-119 (time in days, years of 365.25 days).
  - Current values: a value missing from the current report is taken from the latest earlier report
    within 365 days (10 years for height), as the as-of lookups of followup.py:127-166.
  - CKD at the report (routing, followup.py:198): the lab rule of src/labels.py:48-53, eGFR below 60
    on a report at least 90 days after the first report below 60, at or before this report.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

import numpy as np

GAP_DAYS = 30
MAX_GAP_DAYS = 365
RECENT_DAYS = 365
LOOKBACK_DAYS = 365
HEIGHT_LOOKBACK_DAYS = 3650
EGFR_CKD_THRESHOLD = 60
CKD_PERSISTENCE_DAYS = 90

HISTORY = ["n_followups", "years_followed", "egfr_prev", "days_since_prev", "egfr_change_prev", "egfr_rate_prev",
           "egfr_usual_12m", "egfr_change_usual_pct", "egfr_best_12m", "days_since_best_12m", "egfr_trend_per_year"]

# Values carried forward from an earlier report when missing (groups are taken together, as one
# blood pressure reading has both numbers).
CARRIED = [(("bloodUrea", "urea"), LOOKBACK_DAYS), (("albumin",), LOOKBACK_DAYS), (("sodium",), LOOKBACK_DAYS),
           (("potassium",), LOOKBACK_DAYS), (("hemoglobin",), LOOKBACK_DAYS),
           (("systolicBP", "diastolicBP"), LOOKBACK_DAYS), (("weight",), LOOKBACK_DAYS), (("height",), HEIGHT_LOOKBACK_DAYS)]


@dataclass
class Report:
    day: date
    egfr: float
    values: dict


def parse_day(v) -> date | None:
    if isinstance(v, date):
        return v
    if isinstance(v, str) and v:
        try:
            return date.fromisoformat(v[:10])
        except ValueError:
            return None
    return None


def ckd_at(reports: list[Report], day: date) -> bool:
    """The lab rule of src/labels.py:48-53 on the reports up to `day`."""
    low = sorted(r.day for r in reports if r.day <= day and r.egfr < EGFR_CKD_THRESHOLD)
    return bool(low) and (low[-1] - low[0]).days >= CKD_PERSISTENCE_DAYS


def followups(earlier: list[Report], day: date) -> list[tuple[date, float]]:
    """Follow-ups among the reports before `day`: (day, median eGFR), at least GAP_DAYS apart."""
    by_day: dict[date, list[float]] = {}
    for r in earlier:
        if r.day < day:
            by_day.setdefault(r.day, []).append(r.egfr)
    kept: list[tuple[date, float]] = []
    for d in sorted(by_day):
        if not kept or (d - kept[-1][0]).days >= GAP_DAYS:
            kept.append((d, float(np.median(by_day[d]))))
    return kept


def history_features(earlier: list[Report], day: date, egfr: float) -> tuple[dict | None, str | None]:
    """The history inputs of the report on `day` with this eGFR, or (None, why not)."""
    kept = followups(earlier, day)
    if not kept:
        return None, "there is no earlier report"
    gap = (day - kept[-1][0]).days
    if gap < GAP_DAYS:
        return None, f"the previous report is only {gap} days earlier (follow-ups are at least {GAP_DAYS} days apart)"
    if gap > MAX_GAP_DAYS:
        return None, f"the previous report is {gap} days earlier (the follow-up models use gaps of at most {MAX_GAP_DAYS} days)"
    start = 0
    for j in range(1, len(kept)):
        if (kept[j][0] - kept[j - 1][0]).days > MAX_GAP_DAYS:
            start = j
    visits = kept[start:] + [(day, float(egfr))]

    # src/followup.py:98-119, for the last visit k
    t = np.array([(d - visits[0][0]).days for d, _ in visits], dtype=float)
    g = np.array([e for _, e in visits], dtype=float)
    k = len(visits) - 1
    x = t / 365.25
    n = k + 1
    xs, gs = x[:n], g[:n]
    spread = n * (xs * xs).sum() - xs.sum() ** 2
    trend = (n * (xs * gs).sum() - xs.sum() * gs.sum()) / spread if spread > 0 else np.nan
    window = (t[:k] >= t[k] - RECENT_DAYS)
    usual = np.median(g[:k][window]) if window.any() else np.nan
    if window.any():
        j = np.flatnonzero(window)[np.argmax(g[:k][window])]
        best, since_best = g[j], t[k] - t[j]
    else:
        best, since_best = np.nan, np.nan
    gap = t[k] - t[k - 1]
    values = [n, t[k] / 365.25, g[k - 1], gap, g[k] - g[k - 1], (g[k] - g[k - 1]) / gap * 365.25 if gap > 0 else np.nan,
              usual, (g[k] / usual - 1) * 100 if usual == usual else np.nan, best, since_best, trend]
    return {name: (None if isinstance(v, float) and math.isnan(v) else float(v)) for name, v in zip(HISTORY, values)}, None


def carry_forward(current: dict, earlier: list[Report], day: date) -> tuple[dict, list[dict]]:
    """The current values with missing ones taken from the latest earlier report in the lookback window.
    Returns the values and what was carried (field, value, report date)."""
    out = dict(current)
    carried = []
    ordered = sorted((r for r in earlier if r.day <= day), key=lambda r: r.day, reverse=True)
    for keys, lookback in CARRIED:
        if any(out.get(k) is not None for k in keys):
            continue
        for r in ordered:
            if (day - r.day).days > lookback:
                break
            if any(r.values.get(k) is not None for k in keys):
                for k in keys:
                    out[k] = r.values.get(k)
                    if out[k] is not None:
                        carried.append({"field": k, "value": out[k], "report_date": r.day.isoformat()})
                break
    return out, carried
