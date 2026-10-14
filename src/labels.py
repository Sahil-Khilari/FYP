"""eGFR, the CKD rule, and the per-patient timeline used to build cohorts."""
import numpy as np
import pandas as pd


def egfr_ckd_epi_2021(creatinine, age, female):
    """CKD-EPI 2021 race-free eGFR (mL/min/1.73 m2). Creatinine in mg/dL."""
    kappa = np.where(female, 0.7, 0.9)
    alpha = np.where(female, -0.241, -0.302)
    ratio = creatinine / kappa
    egfr = 142 * np.minimum(ratio, 1) ** alpha * np.maximum(ratio, 1) ** -1.200 * 0.9938 ** age
    return egfr * np.where(female, 1.012, 1.0)


def build_egfr(labs, patients, cfg):
    """One row per valid creatinine result, with age at the test and eGFR."""
    low, high = cfg["creatinine_valid_range"]
    creat = labs[(labs["itemid"] == cfg["creatinine_itemid"]) & labs["valuenum"].between(low, high)]
    creat = creat[["subject_id", "charttime", "valuenum"]].rename(columns={"valuenum": "creatinine"})
    creat = creat.merge(patients, on="subject_id", how="inner")
    creat["age"] = creat["anchor_age"] + creat["charttime"].dt.year - creat["anchor_year"]
    creat["egfr"] = egfr_ckd_epi_2021(creat["creatinine"], creat["age"], creat["gender"] == "F")
    return creat[["subject_id", "charttime", "creatinine", "age", "egfr"]].sort_values(["subject_id", "charttime"])


def code_mask(diagnoses, prefixes):
    """True for diagnosis rows whose code starts with one of the prefixes for its ICD version."""
    mask = pd.Series(False, index=diagnoses.index)
    for version, plist in prefixes.items():
        hit = diagnoses["icd_code"].str.startswith(tuple(plist)).fillna(False).astype(bool)
        mask |= (diagnoses["icd_version"] == int(version)) & hit
    return mask


def timed_diagnoses(diagnoses, admissions):
    """Diagnoses with the time they become known: the discharge of their admission."""
    dx = diagnoses.merge(admissions[["hadm_id", "admittime", "dischtime"]], on="hadm_id", how="left")
    dx["known_time"] = dx["dischtime"].fillna(dx["admittime"])
    return dx


def first_code_time(dx, prefixes):
    """Earliest time each patient has a matching code. Index: subject_id."""
    hits = dx[code_mask(dx, prefixes)]
    return hits.groupby("subject_id")["known_time"].min()


def lab_ckd_time(egfr, threshold, persistence_days):
    """Time the lab rule is first met: a low eGFR at least `persistence_days` after the first low one."""
    low = egfr[egfr["egfr"] < threshold]
    first_low = low.groupby("subject_id")["charttime"].transform("min")
    confirmed = low[low["charttime"] >= first_low + pd.Timedelta(days=persistence_days)]
    return confirmed.groupby("subject_id")["charttime"].min()


def build_timeline(tables, egfr, cfg):
    """One row per patient with every date the cohort rules need."""
    rules = cfg["labels"]
    adm = tables["admissions"]
    dx = timed_diagnoses(tables["diagnoses"], adm)

    first_adm = adm.sort_values("admittime").groupby("subject_id").first()
    timeline = pd.DataFrame(index=pd.Index(tables["patients"]["subject_id"], name="subject_id"))
    timeline["first_admittime"] = first_adm["admittime"]
    timeline["first_dischtime"] = first_adm["dischtime"]
    timeline["lab_ckd_time"] = lab_ckd_time(egfr, rules["egfr_ckd_threshold"], rules["ckd_persistence_days"])
    timeline["code_ckd_time"] = first_code_time(dx, cfg["codes"]["ckd"])
    timeline["ckd_time"] = timeline[["lab_ckd_time", "code_ckd_time"]].min(axis=1)
    timeline["esrd_time"] = first_code_time(dx, cfg["codes"]["esrd"])

    last_lab = tables["labs"].groupby("subject_id")["charttime"].max()
    last_disch = adm.groupby("subject_id")["dischtime"].max()
    timeline["followup_end"] = pd.concat([last_lab, last_disch], axis=1).max(axis=1)
    return timeline
