"""Build one feature row per patient, using only data up to that patient's cutoff time."""
import numpy as np
import pandas as pd

from .labels import code_mask, timed_diagnoses


def _before_cutoff(events, cohort, time_col):
    """Keep the rows of `events` that belong to cohort patients and are not after their cutoff."""
    merged = events.merge(cohort[["subject_id", "cutoff"]], on="subject_id", how="inner")
    return merged[merged[time_col] <= merged["cutoff"]]


def _slope_per_year(events):
    """Least-squares trend of a measurement over time, per patient.

    Missing when a patient has no time span to fit. Computed for all patients at
    once (covariance / variance), because a per-patient loop is too slow at scale.
    """
    patient = events["subject_id"]
    days = (events["charttime"] - events.groupby("subject_id")["charttime"].transform("min")).dt.total_seconds() / 86400
    d = days - days.groupby(patient).transform("mean")
    v = events["value"] - events.groupby("subject_id")["value"].transform("mean")
    spread = (d * d).groupby(patient).sum()
    return (d * v).groupby(patient).sum() / spread.where(spread > 0) * 365


def _series_stats(events, name, stats):
    """Summary statistics of one measurement. `events` has subject_id, charttime, value."""
    events = events.sort_values("charttime")
    grouped = events.groupby("subject_id")
    columns = {}
    for stat in stats:
        if stat == "slope":
            columns[f"{name}_slope"] = _slope_per_year(events)
        else:
            columns[f"{name}_{stat}"] = grouped["value"].agg(stat)
    return pd.DataFrame(columns, index=grouped.size().index)


def lab_features(labs, egfr, cohort, cfg, include_creatinine):
    stats = cfg["lab_stats"]
    parts = []
    for name, itemid in cfg["labs"].items():
        if name == "creatinine":
            continue  # taken from the cleaned eGFR table below
        rows = labs.loc[(labs["itemid"] == itemid) & labs["valuenum"].notna(), ["subject_id", "charttime", "valuenum"]]
        rows = _before_cutoff(rows, cohort, "charttime").rename(columns={"valuenum": "value"})
        parts.append(_series_stats(rows, name, stats))

    if include_creatinine:
        kidney = _before_cutoff(egfr, cohort, "charttime")
        for name in ["creatinine", "egfr"]:
            parts.append(_series_stats(kidney.rename(columns={name: "value"}), name, stats))

    out = pd.concat(parts, axis=1).reindex(cohort["subject_id"]).copy()
    count_cols = [c for c in out.columns if c.endswith("_count")]
    out[count_cols] = out[count_cols].fillna(0)  # never measured is a real zero, not a missing value
    if include_creatinine and {"bun_mean", "creatinine_mean"} <= set(out.columns):
        out["bun_creatinine_ratio"] = out["bun_mean"] / out["creatinine_mean"]
    return out


def urine_protein_level(rows):
    """Urine protein as ordered levels: 0 negative, 1 trace, 2 = 30, 3 = 100, 4 = 300, 5 = above 300 mg/dL."""
    num = rows["valuenum"]
    level = pd.Series(
        np.select([num < 30, num < 100, num < 300, num == 300, num > 300], [1, 2, 3, 4, 5], default=np.nan),
        index=rows.index,
    )
    # Non-numeric results are written in `value`, or in `comments` when `value` is empty.
    text = rows["value"].astype("string").fillna(rows["comments"].astype("string")).str.upper().fillna("")
    level[num.isna() & text.str.startswith("NEG")] = 0
    level[num.isna() & text.str.startswith("TR")] = 1
    level[num.isna() & text.str.startswith(">")] = 5
    return level


def urine_protein_features(labs, cohort, cfg):
    rows = labs[labs["itemid"] == cfg["urine_protein_itemid"]]
    rows = _before_cutoff(rows, cohort, "charttime").sort_values("charttime")
    rows = rows.assign(level=urine_protein_level(rows)).dropna(subset=["level"])
    grouped = rows.groupby("subject_id")["level"]
    out = pd.DataFrame({"urine_protein_max": grouped.max(), "urine_protein_last": grouped.last()})
    return out.reindex(cohort["subject_id"])


def omr_features(omr, cohort):
    rows = _before_cutoff(omr, cohort, "chartdate").sort_values("chartdate")

    bp = rows[rows["result_name"] == "Blood Pressure"]
    parts = bp["result_value"].str.extract(r"^(\d+)/(\d+)$").astype(float)
    bp = bp.assign(sbp=parts[0], dbp=parts[1]).groupby("subject_id")[["sbp", "dbp"]].mean()
    out = bp.rename(columns={"sbp": "sbp_mean", "dbp": "dbp_mean"})

    for result_name, feature, factor in [
        ("BMI (kg/m2)", "bmi_last", 1.0),
        ("Weight (Lbs)", "weight_kg_last", 0.45359),
        ("Height (Inches)", "height_cm_last", 2.54),
    ]:
        sel = rows[rows["result_name"] == result_name]
        values = pd.to_numeric(sel["result_value"], errors="coerce") * factor
        out = out.join(values.groupby(sel["subject_id"]).last().rename(feature), how="outer")
    return out.reindex(cohort["subject_id"])


def comorbidity_features(diagnoses, admissions, cohort, cfg):
    dx = _before_cutoff(timed_diagnoses(diagnoses, admissions), cohort, "known_time")
    out = pd.DataFrame(index=pd.Index(cohort["subject_id"], name="subject_id"))
    for flag in cfg["comorbidity_flags"]:
        has = dx.loc[code_mask(dx, cfg["codes"][flag]), "subject_id"].unique()
        out[f"dx_{flag}"] = out.index.isin(has).astype(int)
    return out


def medication_features(prescriptions, cohort, cfg):
    rx = _before_cutoff(prescriptions, cohort, "starttime")
    out = pd.DataFrame(index=pd.Index(cohort["subject_id"], name="subject_id"))
    for flag, pattern in cfg["medications"].items():
        hit = rx["drug"].str.contains(pattern, case=False, regex=True).fillna(False).astype(bool)
        out[f"rx_{flag}"] = out.index.isin(rx.loc[hit, "subject_id"].unique()).astype(int)
    return out


def utilization_features(admissions, icustays, cohort):
    adm = _before_cutoff(admissions, cohort, "admittime")
    end = adm[["dischtime", "cutoff"]].min(axis=1)
    adm = adm.assign(days=(end - adm["admittime"]).dt.total_seconds() / 86400)
    out = adm.groupby("subject_id").agg(n_admissions=("hadm_id", "count"), hospital_days=("days", "sum"))
    out = out.reindex(cohort["subject_id"]).fillna(0)
    icu = _before_cutoff(icustays, cohort, "intime")
    out["any_icu"] = out.index.isin(icu["subject_id"].unique()).astype(int)
    return out


def demographic_features(patients, cohort):
    demo = cohort[["subject_id", "cutoff"]].merge(patients, on="subject_id", how="left")
    out = pd.DataFrame(index=pd.Index(demo["subject_id"], name="subject_id"))
    out["age"] = (demo["anchor_age"] + demo["cutoff"].dt.year - demo["anchor_year"]).values
    out["female"] = (demo["gender"] == "F").astype(int).values
    return out


def build_features(tables, egfr, cohort, cfg, include_creatinine=True):
    """Feature table indexed by subject_id, in the same order as `cohort`.

    Set include_creatinine=False for the stage task: its label is computed from
    creatinine, so creatinine and eGFR must not be inputs.
    """
    parts = [
        demographic_features(tables["patients"], cohort),
        lab_features(tables["labs"], egfr, cohort, cfg, include_creatinine),
        urine_protein_features(tables["labs"], cohort, cfg),
        omr_features(tables["omr"], cohort),
        comorbidity_features(tables["diagnoses"], tables["admissions"], cohort, cfg),
        utilization_features(tables["admissions"], tables["icustays"], cohort),
    ]
    if tables.get("prescriptions") is not None:  # optional table
        parts.insert(-1, medication_features(tables["prescriptions"], cohort, cfg))
    features = pd.concat(parts, axis=1)
    assert len(features) == len(cohort) and features.index.is_unique, "feature table must have one row per patient"
    return features
