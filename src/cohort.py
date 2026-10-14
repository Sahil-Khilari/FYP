"""Cohort and label for each task (plan.md section 5).

Every function returns one row per patient with:
  subject_id, cutoff (features may only use data up to this time), label
"""
import pandas as pd

STAGE_CLASSES = ["mild (G1-G2)", "moderate (G3)", "severe (G4-G5)"]


def stage_cohort(timeline, egfr, cfg):
    """Task A: CKD-positive patients, labelled by their median eGFR over the whole record."""
    ckd = timeline[timeline["ckd_time"].notna()]
    median_egfr = egfr.groupby("subject_id")["egfr"].median().reindex(ckd.index)
    ckd = ckd[median_egfr.notna()]
    median_egfr = median_egfr.dropna()

    label = pd.Series(1, index=ckd.index)
    label[median_egfr >= 60] = 0
    label[median_egfr < 30] = 2
    label[ckd["esrd_time"].notna()] = 2  # dialysis or end-stage code forces the highest class

    return pd.DataFrame({
        "subject_id": ckd.index,
        "cutoff": ckd["followup_end"].values,
        "label": label.values,
    })


def onset_cohort(timeline, egfr, cfg):
    """Task B: normal kidney function at the first discharge; does CKD appear within the horizon?"""
    horizon = pd.Timedelta(days=cfg["labels"]["onset"]["horizon_days"])
    index_time = timeline["first_dischtime"]

    e = egfr.merge(index_time.rename("index_time"), left_on="subject_id", right_index=True)
    baseline = e[e["charttime"] <= e["index_time"]].groupby("subject_id")["egfr"].median()
    baseline = baseline.reindex(timeline.index)

    no_ckd_yet = timeline["ckd_time"].isna() | (timeline["ckd_time"] > index_time)
    eligible = (baseline >= cfg["labels"]["egfr_ckd_threshold"]) & no_ckd_yet

    positive = (timeline["ckd_time"] > index_time) & (timeline["ckd_time"] <= index_time + horizon)
    observed = timeline["followup_end"] >= index_time + horizon  # negatives need the full horizon
    keep = eligible & (positive | observed)

    return pd.DataFrame({
        "subject_id": timeline.index[keep],
        "cutoff": index_time[keep].values,
        "label": positive[keep].astype(int).values,
    })


def progression_cohort(timeline, egfr, cfg):
    """Task C: CKD patients from the time they first qualify; do they get clearly worse?"""
    rules = cfg["labels"]["progression"]
    horizon = pd.Timedelta(days=rules["horizon_days"])

    ckd = timeline[timeline["ckd_time"].notna()].copy()
    ckd = ckd[ckd["esrd_time"].isna() | (ckd["esrd_time"] > ckd["ckd_time"])]  # not already end-stage
    index_time = ckd["ckd_time"]

    e = egfr.merge(index_time.rename("index_time"), left_on="subject_id", right_index=True)
    in_baseline = (e["charttime"] <= e["index_time"]) & (
        e["charttime"] >= e["index_time"] - pd.Timedelta(days=rules["baseline_window_days"])
    )
    baseline = e[in_baseline].groupby("subject_id")["egfr"].median().reindex(ckd.index)

    # Sustained eGFR drop: a low reading confirmed by another one at least confirm_gap_days later.
    e = e.merge(baseline.rename("baseline"), left_on="subject_id", right_index=True)
    after = e[(e["charttime"] > e["index_time"]) & (e["charttime"] <= e["index_time"] + horizon)]
    low = after[after["egfr"] <= (1 - rules["egfr_drop_fraction"]) * after["baseline"]]
    span = low.groupby("subject_id")["charttime"].agg(lambda t: t.max() - t.min())
    egfr_event = (span >= pd.Timedelta(days=rules["confirm_gap_days"])).reindex(ckd.index, fill_value=False)

    esrd_event = (ckd["esrd_time"] > index_time) & (ckd["esrd_time"] <= index_time + horizon)
    positive = egfr_event | esrd_event

    observed = ckd["followup_end"] >= index_time + pd.Timedelta(days=rules["min_followup_days"])
    keep = baseline.notna() & (positive | observed)

    return pd.DataFrame({
        "subject_id": ckd.index[keep],
        "cutoff": index_time[keep].values,
        "label": positive[keep].astype(int).values,
    })
