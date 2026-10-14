"""Generate a synthetic dataset in MIMIC-IV file format, calibrated on the real demo.

Usage (from the FYP folder):
    python -m src.synthesize --config configs/synthetic.yaml

How a synthetic patient is made:
  1. Pick a random real patient as a template: age, sex, kidney function level,
     conditions, medicines, and the timing of admissions and blood tests.
  2. Randomize it: stretch the timeline, shift the kidney function level, flip
     conditions now and then, and give the patient a yearly eGFR decline.
  3. Simulate every lab value from that patient's eGFR, using relationships
     measured in the demo (a regression per lab, plus noise).
  4. Write diagnosis codes the way a hospital would, with imperfect coding.

The synthetic data holds no more real medical information than the demo it was
built from. Yearly decline, AKI rates and coding rates are assumptions set in
the config, because 100 patients are too few to measure them.
"""
import argparse
import gzip

import numpy as np
import pandas as pd

from .config import PROJECT_ROOT, load_config
from .features import urine_protein_level
from .ingest import load_all
from .labels import build_egfr, code_mask, timed_diagnoses

COMORBIDITIES = ["hypertension", "diabetes", "heart_failure", "cardiovascular"]
DX_CODE = {"hypertension": "I10", "diabetes": "E119", "heart_failure": "I509", "cardiovascular": "I2510"}
RX_DRUG = {"acei_arb": "Lisinopril", "diuretic": "Furosemide", "sglt2": "Empagliflozin", "nsaid": "Ibuprofen"}
# The same codes in ICD-9. Real MIMIC-IV switches from ICD-9 to ICD-10 in late 2015.
ICD9 = {
    "N183": "5853", "N184": "5854", "N186": "5856", "N189": "5859", "Z992": "V4511", "N179": "5849",
    "I10": "4019", "I129": "40390", "E119": "25000", "E1122": "25040", "I509": "4280", "I2510": "41401",
}
EGFR_BANDS = [30, 60]  # urine protein depends on which side of these the eGFR is
URINE_LEVELS = 6
DAY = 86400


def creatinine_from_egfr(egfr, age, female):
    """The CKD-EPI 2021 equation solved for creatinine (mg/dL)."""
    kappa = np.where(female, 0.7, 0.9)
    alpha = np.where(female, -0.241, -0.302)
    norm = egfr / (142 * 0.9938 ** age * np.where(female, 1.012, 1.0))
    ratio = np.where(norm >= 1, norm ** (1 / alpha), norm ** (-1 / 1.200))
    return ratio * kappa


def _design(egfr, age, female, diabetes, hypertension, heart_failure):
    """Inputs of the per-lab regression."""
    return np.column_stack([np.ones(len(egfr)), np.log(egfr), age, female, diabetes, hypertension, heart_failure])


def _predict(beta, egfr, age, female, diabetes, hypertension, heart_failure):
    """The per-lab regression applied without building the full input matrix, which saves memory at scale."""
    return (beta[0] + beta[1] * np.log(egfr) + beta[2] * age + beta[3] * female
            + beta[4] * diabetes + beta[5] * hypertension + beta[6] * heart_failure)


# ---------------------------------------------------------------------------
# Calibration: everything measured from the real demo
# ---------------------------------------------------------------------------

def build_templates(tables, egfr, cfg):
    """One template per real patient: who they are and when things happened to them."""
    adm = tables["admissions"].sort_values("admittime")
    dx = timed_diagnoses(tables["diagnoses"], adm)
    labs, omr, rx, icu = tables["labs"], tables["omr"], tables["prescriptions"], tables["icustays"]
    first = adm.groupby("subject_id")["admittime"].min()
    lab_names = [name for name in cfg["labs"] if name != "creatinine"]
    lab_counts = labs[labs["valuenum"].notna()].groupby(["subject_id", "itemid"]).size()
    urine = labs[labs["itemid"] == cfg["urine_protein_itemid"]]

    has_flag = {flag: set(dx.loc[code_mask(dx, cfg["codes"][flag]), "subject_id"]) for flag in COMORBIDITIES + ["aki"]}
    rx_first = {
        flag: rx[rx["drug"].str.contains(pattern, case=False, regex=True).fillna(False).astype(bool)]
        .groupby("subject_id")["starttime"].min()
        for flag, pattern in cfg["medications"].items()
    }

    templates = []
    for row in tables["patients"].itertuples():
        sid = row.subject_id
        kidney = egfr[egfr["subject_id"] == sid]
        if sid not in first.index or kidney.empty:
            continue
        start = first[sid]

        def days(times):
            return ((times - start).dt.total_seconds() / DAY).to_numpy()

        own_adm = adm[adm["subject_id"] == sid]
        own_omr = omr[omr["subject_id"] == sid]
        templates.append({
            "age": row.anchor_age + start.year - row.anchor_year,
            "female": row.gender == "F",
            # A template with AKI history has dips in its record. The generator adds its own dips,
            # so start those patients from their better readings instead of counting the dips twice.
            "base_egfr": kidney["egfr"].quantile(0.75 if sid in has_flag["aki"] else 0.5),
            "mid": float(np.median(days(kidney["charttime"]))),
            "flags": {flag: sid in members for flag, members in has_flag.items()},
            "adm_start": days(own_adm["admittime"]),
            "adm_end": days(own_adm["dischtime"]),
            "draws": np.sort(days(kidney["charttime"])),
            # How often each other lab is measured, relative to creatinine.
            "lab_ratio": np.array([
                min(1.0, lab_counts.get((sid, cfg["labs"][name]), 0) / len(kidney)) for name in lab_names
            ]),
            "urine": days(urine.loc[urine["subject_id"] == sid, "charttime"]),
            "omr": (days(own_omr["chartdate"]), own_omr["result_name"].to_numpy(), own_omr["result_value"].to_numpy()),
            "rx": {flag: (s[sid] - start).total_seconds() / DAY for flag, s in rx_first.items() if sid in s.index},
            "icu_rate": min(1.0, (icu["subject_id"] == sid).sum() / len(own_adm)),
        })
    return templates, has_flag


def fit_lab_models(tables, egfr, cfg, has_flag):
    """For each lab: a regression on eGFR, age, sex and conditions, plus how much patients and tests vary."""
    labs = tables["labs"]
    kidney = egfr[["subject_id", "charttime", "egfr", "age"]].sort_values("charttime")
    person = tables["patients"][["subject_id", "gender"]].copy()
    person["female"] = (person["gender"] == "F").astype(float)
    for flag in ["diabetes", "hypertension", "heart_failure"]:
        person[flag] = person["subject_id"].isin(has_flag[flag]).astype(float)

    models = {}
    for name, itemid in cfg["labs"].items():
        if name == "creatinine":
            continue
        rows = labs.loc[(labs["itemid"] == itemid) & labs["valuenum"].notna(),
                        ["subject_id", "charttime", "valuenum", "valueuom"]].sort_values("charttime")
        # Pair each result with the same patient's eGFR from about the same time.
        m = pd.merge_asof(rows, kidney, on="charttime", by="subject_id", direction="nearest",
                          tolerance=pd.Timedelta(days=2)).dropna(subset=["egfr"]).merge(person, on="subject_id")
        X = _design(m["egfr"], m["age"], m["female"], m["diabetes"], m["hypertension"], m["heart_failure"])
        y = m["valuenum"].to_numpy()
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        residual = pd.Series(y - X @ beta, index=m.index)
        patient_mean = residual.groupby(m["subject_id"]).transform("mean")
        models[name] = {
            "itemid": itemid,
            "beta": beta,
            "between_sd": float(patient_mean.groupby(m["subject_id"]).first().std()),  # patient to patient
            "within_sd": float((residual - patient_mean).std()),                         # test to test
            "low": float(np.quantile(y, 0.01)),
            "high": float(np.quantile(y, 0.99)),
            "unit": rows["valueuom"].mode().iat[0],
        }
    return models


def fit_urine_model(tables, egfr, cfg):
    """How often each urine protein level occurs within each eGFR band."""
    urine = tables["labs"][tables["labs"]["itemid"] == cfg["urine_protein_itemid"]].sort_values("charttime")
    urine = urine.assign(level=urine_protein_level(urine)).dropna(subset=["level"])
    kidney = egfr[["subject_id", "charttime", "egfr"]].sort_values("charttime")
    m = pd.merge_asof(urine, kidney, on="charttime", by="subject_id", direction="nearest",
                      tolerance=pd.Timedelta(days=30)).dropna(subset=["egfr"])
    band = np.digitize(m["egfr"], EGFR_BANDS)
    probabilities = np.ones((len(EGFR_BANDS) + 1, URINE_LEVELS))  # start at 1 so no level is impossible
    np.add.at(probabilities, (band, m["level"].astype(int).to_numpy()), 1)
    return probabilities / probabilities.sum(axis=1, keepdims=True)


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def _sample_patients(templates, n_labs, s, rng):
    """Draw every patient's attributes and event timeline. Times are days since the first admission."""
    slope_cfg, aki_cfg = s["egfr_slope"], s["aki"]
    person = {k: [] for k in ["age", "female", "base", "mid", "slope", "coder", *COMORBIDITIES]}
    adm = {k: [] for k in ["pid", "start", "end", "factor", "icu"]}
    draw = {k: [] for k in ["pid", "offset", "adm", "factor"]}
    urine = {k: [] for k in ["pid", "offset"]}
    omr = {k: [] for k in ["pid", "offset", "name", "value"]}
    rx = {k: [] for k in ["pid", "offset", "drug"]}
    lab_ratio = np.empty((s["n_patients"], n_labs))
    n_adm_total = 0

    for pid in range(s["n_patients"]):
        t = templates[rng.integers(len(templates))]
        warp = rng.lognormal(0, s["time_warp_sd"])

        flags = {f: t["flags"][f] != (rng.random() < s["flag_flip_probability"]) for f in COMORBIDITIES}
        base = float(np.clip(t["base_egfr"] + rng.normal(0, s["egfr_jitter_sd"]), 5, 140))
        slope = (slope_cfg["baseline"] + slope_cfg["diabetes"] * flags["diabetes"]
                 + slope_cfg["hypertension"] * flags["hypertension"] + slope_cfg["low_egfr"] * (base < 60)
                 + rng.normal(0, slope_cfg["sd"]))
        if rng.random() < slope_cfg["rapid_fraction"]:
            slope -= rng.uniform(*slope_cfg["rapid_extra"])
        person["age"].append(int(np.clip(t["age"] + rng.integers(-3, 4), 18, 91)))
        person["female"].append(t["female"])
        person["base"].append(base)
        person["mid"].append(t["mid"] * warp)
        person["slope"].append(slope)
        person["coder"].append(rng.random() < s["coding"]["ckd_coder_probability"])
        for f in COMORBIDITIES:
            person[f].append(flags[f])
        lab_ratio[pid] = t["lab_ratio"]

        starts, ends = t["adm_start"] * warp, t["adm_end"] * warp
        n_adm = len(starts)
        p_aki = aki_cfg["probability_with_history"] if t["flags"]["aki"] else aki_cfg["probability_without"]
        factor = np.where(rng.random(n_adm) < p_aki, rng.uniform(*aki_cfg["egfr_factor"], n_adm), 1.0)
        adm["pid"].append(np.full(n_adm, pid))
        adm["start"].append(starts)
        adm["end"].append(ends)
        adm["factor"].append(factor)
        adm["icu"].append(rng.random(n_adm) < t["icu_rate"])

        keep = rng.random(len(t["draws"])) < rng.uniform(0.7, 1.0)
        keep[0] = True
        offsets = t["draws"][keep] * warp
        k = np.searchsorted(starts, offsets, side="right") - 1  # the admission that started most recently
        inside = (k >= 0) & (offsets <= ends[np.maximum(k, 0)])
        draw["pid"].append(np.full(len(offsets), pid))
        draw["offset"].append(offsets)
        draw["adm"].append(np.where(inside, n_adm_total + k, -1))
        draw["factor"].append(np.where(inside, factor[np.maximum(k, 0)], 1.0))
        n_adm_total += n_adm

        urine["pid"].append(np.full(len(t["urine"]), pid))
        urine["offset"].append(t["urine"] * warp)
        omr_offsets, omr_names, omr_values = t["omr"]
        omr["pid"].append(np.full(len(omr_offsets), pid))
        omr["offset"].append(omr_offsets * warp)
        omr["name"].append(omr_names)
        omr["value"].append(omr_values)
        for flag, offset in t["rx"].items():
            rx["pid"].append([pid])
            rx["offset"].append([offset * warp])
            rx["drug"].append([RX_DRUG[flag]])

    def stack(group):
        return {k: np.concatenate(v) if v else np.array([]) for k, v in group.items()}

    return {k: np.array(v) for k, v in person.items()}, stack(adm), stack(draw), stack(urine), stack(omr), stack(rx), lab_ratio


def _timestamps(base_seconds, pid, offset_days):
    return pd.to_datetime((base_seconds[pid] + offset_days * DAY).astype("int64"), unit="s")


def _chronic_egfr(person, pid, offset_days):
    """The patient's underlying kidney function at a point in time, without any AKI dip.

    The starting level applies at the middle of the patient's record, as it does for the template.
    """
    years = (offset_days - person["mid"][pid]) / 365.25
    return np.clip(person["base"][pid] + person["slope"][pid] * years, 3, 150)


def generate(templates, lab_models, urine_probs, cfg, rng, write_labs):
    """Return the synthetic tables, keyed by their MIMIC-IV file name.

    Lab results are by far the largest table, so they are not returned: each lab
    is handed to `write_labs` as soon as it is made and written straight to disk.
    """
    s = cfg["synthetic"]
    coding = s["coding"]
    n = s["n_patients"]
    person, adm, draw, urine, omr, rx, lab_ratio = _sample_patients(templates, len(lab_models), s, rng)

    subject_id = 20_000_000 + np.arange(n)
    hadm_id = 30_000_000 + np.arange(len(adm["pid"]))
    # Each patient's first admission lands at a random moment in a shifted future, as in MIMIC-IV.
    span = pd.Timestamp("2110-01-01").value // 10**9, pd.Timestamp("2190-01-01").value // 10**9
    base_seconds = rng.integers(*span, n)
    anchor_year = pd.to_datetime(base_seconds, unit="s").year.to_numpy()

    patients = pd.DataFrame({
        "subject_id": subject_id,
        "gender": np.where(person["female"], "F", "M"),
        "anchor_age": person["age"],
        "anchor_year": anchor_year,
    })

    a_pid = adm["pid"].astype(int)
    adm_end = np.maximum(adm["end"], adm["start"] + 0.05)
    admissions = pd.DataFrame({
        "subject_id": subject_id[a_pid],
        "hadm_id": hadm_id,
        "admittime": _timestamps(base_seconds, a_pid, adm["start"]),
        "dischtime": _timestamps(base_seconds, a_pid, adm_end),
    })

    # ---- Blood labs -------------------------------------------------------
    d_pid = draw["pid"].astype(int)
    charttime = _timestamps(base_seconds, d_pid, draw["offset"])
    age_then = person["age"][d_pid] + charttime.year.to_numpy() - anchor_year[d_pid]
    female = person["female"][d_pid]
    observed = np.clip(_chronic_egfr(person, d_pid, draw["offset"]) * draw["factor"], 2, 150)
    creatinine = creatinine_from_egfr(observed, age_then, female) * rng.lognormal(0, s["creatinine_noise_sd"], len(d_pid))
    draw_hadm = pd.array(np.where(draw["adm"] >= 0, hadm_id[np.maximum(draw["adm"].astype(int), 0)], -1), dtype="Int64")
    draw_hadm[draw["adm"] < 0] = pd.NA

    def lab_frame(mask, itemid, values, unit):
        # `value` holds the same number as `valuenum`; both are written with one decimal.
        values = np.round(values, 1)
        return pd.DataFrame({
            "subject_id": subject_id[d_pid[mask]], "hadm_id": draw_hadm[mask], "itemid": itemid,
            "charttime": charttime[mask], "value": values, "valuenum": values, "valueuom": unit, "comments": None,
        })

    everything = np.ones(len(d_pid), dtype=bool)
    write_labs(lab_frame(everything, cfg["creatinine_itemid"], np.maximum(creatinine, 0.2), "mg/dL"))
    for j, model in enumerate(lab_models.values()):
        mask = rng.random(len(d_pid)) < lab_ratio[d_pid, j]
        p = d_pid[mask]
        patient_effect = rng.normal(0, model["between_sd"], n)[p]
        values = (_predict(model["beta"], observed[mask], age_then[mask], female[mask], person["diabetes"][p],
                           person["hypertension"][p], person["heart_failure"][p])
                  + patient_effect + rng.normal(0, model["within_sd"], mask.sum()))
        write_labs(lab_frame(mask, model["itemid"], np.clip(values, model["low"], model["high"]), model["unit"]))

    # ---- Urine protein, written the way MIMIC-IV writes it -----------------
    u_pid = urine["pid"].astype(int)
    band = np.digitize(_chronic_egfr(person, u_pid, urine["offset"]), EGFR_BANDS)
    level = (rng.random(len(u_pid))[:, None] > np.cumsum(urine_probs[band], axis=1)).sum(axis=1)
    amount = np.select([level == 2, level == 3, level == 4], [30.0, 100.0, 300.0], default=np.nan)
    write_labs(pd.DataFrame({
        "subject_id": subject_id[u_pid], "hadm_id": pd.array([pd.NA] * len(u_pid), dtype="Int64"),
        "itemid": cfg["urine_protein_itemid"], "charttime": _timestamps(base_seconds, u_pid, urine["offset"]),
        "value": np.select([level == 5, level >= 2], [">300", pd.Series(amount).map("{:.0f}".format)], default=None),
        "valuenum": amount, "valueuom": "mg/dL",
        "comments": np.select([level == 0, level == 1], ["NEG.", "TR."], default=None),
    }))

    # ---- Diagnosis codes, one batch per admission --------------------------
    egfr_at_discharge = _chronic_egfr(person, a_pid, adm_end)
    established = (egfr_at_discharge < 60) & (_chronic_egfr(person, a_pid, adm_end - 90) < 60)  # low for 90+ days
    n_adm = len(a_pid)

    def coded():
        return rng.random(n_adm) < coding["code_probability"]

    ckd_coded = established & person["coder"][a_pid] & coded()
    ckd_code = np.select([egfr_at_discharge < 15, egfr_at_discharge < 30], ["N186", "N184"], default="N183")
    unspecified = (ckd_code != "N186") & (rng.random(n_adm) < coding["unspecified_ckd_probability"])
    ckd_code = np.where(unspecified, "N189", ckd_code)

    dx_parts = [(ckd_coded, ckd_code)]
    dx_parts.append((ckd_coded & (egfr_at_discharge < 15) & (rng.random(n_adm) < coding["dialysis_code_probability"]),
                     np.full(n_adm, "Z992")))
    dx_parts.append(((adm["factor"] < 1) & coded(), np.full(n_adm, "N179")))
    for flag in COMORBIDITIES:
        code = np.full(n_adm, DX_CODE[flag])
        if flag == "hypertension":
            code = np.where(ckd_coded, "I129", code)  # hypertensive CKD replaces plain hypertension
        if flag == "diabetes":
            code = np.where(ckd_coded & (rng.random(n_adm) < coding["diabetic_ckd_probability"]), "E1122", code)
        dx_parts.append((person[flag][a_pid] & coded(), code))
    diagnoses = pd.concat([
        pd.DataFrame({"subject_id": subject_id[a_pid[mask]], "hadm_id": hadm_id[mask], "icd_code": code[mask]})
        for mask, code in dx_parts
    ], ignore_index=True).sort_values("hadm_id", kind="stable")
    diagnoses.insert(2, "seq_num", diagnoses.groupby("hadm_id").cumcount() + 1)

    # Each patient switches from ICD-9 to ICD-10 at a random point, as the hospital did in 2015,
    # so some patients are all ICD-9, some all ICD-10, and some have both.
    spread = s["icd9_switch_spread_days"]
    switch = rng.uniform(-spread, spread, n)
    adm_version = np.where(adm["start"] < switch[a_pid], 9, 10)
    version = adm_version[diagnoses["hadm_id"].to_numpy() - hadm_id[0]]
    diagnoses["icd_code"] = np.where(version == 9, diagnoses["icd_code"].map(ICD9), diagnoses["icd_code"])
    diagnoses["icd_version"] = version

    # ---- Body measurements: the template's rows, shifted and jittered ------
    o_pid = omr["pid"].astype(int)
    names = pd.Series(omr["name"], dtype="string")
    values = pd.Series(omr["value"], dtype="string")
    is_bp = names.str.startswith("Blood Pressure").to_numpy(dtype=bool)
    bp = values.str.extract(r"^(\d+)/(\d+)$").astype(float).to_numpy()
    systolic = bp[:, 0] + rng.normal(0, 8, n)[o_pid] + rng.normal(0, 8, len(o_pid))
    diastolic = bp[:, 1] + rng.normal(0, 5, n)[o_pid] + rng.normal(0, 5, len(o_pid))
    other = pd.to_numeric(values, errors="coerce").to_numpy() * rng.normal(1, 0.05, n)[o_pid]
    result = np.where(
        is_bp,
        pd.Series(np.round(systolic)).map("{:.0f}".format) + "/" + pd.Series(np.round(diastolic)).map("{:.0f}".format),
        pd.Series(other).map("{:.1f}".format),
    )
    omr_table = pd.DataFrame({
        "subject_id": subject_id[o_pid],
        "chartdate": _timestamps(base_seconds, o_pid, omr["offset"]).normalize(),
        "seq_num": 1, "result_name": names.to_numpy(), "result_value": result,
    })
    omr_table = omr_table[~(is_bp & np.isnan(systolic)) & ~(~is_bp & np.isnan(other))]

    r_pid = rx["pid"].astype(int)
    prescriptions = pd.DataFrame({
        "subject_id": subject_id[r_pid],
        "starttime": _timestamps(base_seconds, r_pid, rx["offset"].astype(float)),
        "drug": rx["drug"],
    })

    icu = adm["icu"].astype(bool)
    icustays = pd.DataFrame({
        "subject_id": subject_id[a_pid[icu]], "hadm_id": hadm_id[icu],
        "stay_id": 40_000_000 + np.arange(icu.sum()),
        "intime": _timestamps(base_seconds, a_pid[icu], adm["start"][icu] + 2 / 24),
    })

    return {
        "hosp/patients": patients, "hosp/admissions": admissions, "hosp/diagnoses_icd": diagnoses,
        "hosp/omr": omr_table, "hosp/prescriptions": prescriptions,
        "icu/icustays": icustays,
    }


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic dataset described in the config.")
    parser.add_argument("--config", default="configs/synthetic.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    s = cfg["synthetic"]

    source_cfg = {**cfg, "data_root": PROJECT_ROOT / s["source_root"]}
    tables = load_all(source_cfg)
    egfr = build_egfr(tables["labs"], tables["patients"], source_cfg)
    templates, has_flag = build_templates(tables, egfr, source_cfg)
    lab_models = fit_lab_models(tables, egfr, source_cfg, has_flag)
    urine_probs = fit_urine_model(tables, egfr, source_cfg)
    print(f"Calibrated on {len(templates)} real patients and {len(lab_models)} lab regressions")

    out_root = PROJECT_ROOT / cfg["data_root"]
    lab_path = out_root / "hosp" / "labevents.csv.gz"
    lab_path.parent.mkdir(parents=True, exist_ok=True)
    n_lab_rows = 0
    with gzip.open(lab_path, "wt", compresslevel=1, newline="") as lab_file:
        def write_labs(frame):
            nonlocal n_lab_rows
            frame.to_csv(lab_file, index=False, header=n_lab_rows == 0, float_format="%.1f",
                         date_format="%Y-%m-%d %H:%M:%S")
            n_lab_rows += len(frame)

        synthetic = generate(templates, lab_models, urine_probs, cfg, np.random.default_rng(s["seed"]), write_labs)
    print(f"hosp/labevents: {n_lab_rows:,} rows")

    for name, table in synthetic.items():
        path = out_root / f"{name}.csv.gz"
        path.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(path, index=False, compression={"method": "gzip", "compresslevel": 1},
                     date_format="%Y-%m-%d %H:%M:%S")
        print(f"{name}: {len(table):,} rows")
    (out_root / "README.txt").write_text(
        "SYNTHETIC DATA. Not real patients.\n"
        f"{s['n_patients']} simulated patients in MIMIC-IV file format, generated by src/synthesize.py\n"
        f"from {s['source_root']}. Only the columns the pipeline reads are included.\n",
        encoding="utf-8",
    )
    print(f"Written to {out_root}")


if __name__ == "__main__":
    main()
