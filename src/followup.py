"""Follow-up (longitudinal) models for CKD onset and progression.

Usage (from the FYP folder):
    python -m src.followup --config configs/full.yaml

  1. Follow-ups: a patient's kidney (creatinine) tests are grouped by day; a follow-up is a test
     day at least `gap_days` (30) after the previous follow-up. Its eGFR and creatinine are that
     day's medians.
  2. Patients (strict): at least `min_followups` (3) follow-ups, and every gap between consecutive
     follow-ups at most `max_gap_days` (1 year). A patient with any longer gap is left out.
  3. Prediction points: from a patient's 2nd follow-up on, every follow-up is a prediction point
     (at most `max_landmarks_per_patient`, chosen at random). At each point only what was known by
     then is used: that visit's values and the patient's earlier follow-ups.
  4. Inputs:
       history  - eGFR at the previous follow-up, days since it, the change and its yearly rate,
                  the usual level (median eGFR of the follow-ups in the last 12 months) and the
                  change from it, the best eGFR of the last 12 months and how long ago it was,
                  the trend over all follow-ups, the number of follow-ups and years followed
       website  - the values the form collects: age, sex, creatinine, eGFR, BUN, albumin, sodium,
                  potassium, hemoglobin, blood pressure, BMI, weight, height, three diagnoses
       lab      - the website values plus every other laboratory test of the project: chloride,
                  bicarbonate, anion gap, hematocrit, glucose, phosphate, calcium, HbA1c and urine
                  protein (the latest result up to the visit, within a year)
     Two models per task: the lab model (lab + history inputs) for patients who have all of these
     values, and the website model (website + history inputs) for everyone else.
  5. Labels, from the year after the visit, as for the single-time tasks (src/cohort.py):
       onset       - eGFR >= 60 and no CKD at the visit; CKD within 1 year
       progression - CKD at the visit (not end-stage); eGFR 40% below the usual level of the
                     previous 12 months (two low results at least 30 days apart), or end-stage
                     kidney disease / dialysis, within 1 year
     Visits whose outcome cannot be known (too little follow-up, no outcome) are left out.
  6. Validation: patients (not visits) are split 80/20, so all of a patient's points are on one
     side. Settings are tuned with Optuna and the decision cutoff and calibration chosen with
     patient-grouped cross-validation on development patients only; test patients are used once.
"""
import argparse
import json
import time
import warnings

import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

from .config import PROJECT_ROOT, load_config
from .export_frontend import calibrated, export_network, export_preprocessor, fit_calibration, with_blanks
from .features import urine_protein_level
from .ingest import load_all
from .labels import build_egfr, build_timeline, code_mask, timed_diagnoses
from .models import ReluMLPClassifier
from .preprocess import make_preprocessor
from .tune import TunedXGBoost, best_cutoff, relu_settings, suggest_relu, suggest_xgboost, test_metrics

FORM_LABS = ["bun", "albumin", "sodium", "potassium", "hemoglobin"]
EXTRA_LABS = ["chloride", "bicarbonate", "anion_gap", "hematocrit", "glucose", "phosphate", "calcium", "hba1c"]
WEBSITE = ["age", "female", "creatinine_last", "egfr_last", "bun_last", "albumin_last", "sodium_last",
           "potassium_last", "hemoglobin_last", "sbp_mean", "dbp_mean", "bmi_last", "weight_kg_last",
           "height_cm_last", "dx_hypertension", "dx_diabetes", "dx_cardiovascular"]
LAB = WEBSITE + [f"{lab}_last" for lab in EXTRA_LABS] + ["urine_protein_last"]
HISTORY = ["n_followups", "years_followed", "egfr_prev", "days_since_prev", "egfr_change_prev", "egfr_rate_prev",
           "egfr_usual_12m", "egfr_change_usual_pct", "egfr_best_12m", "days_since_best_12m", "egfr_trend_per_year"]
TASKS = {"B_onset": ["no CKD", "develops CKD"], "C_progression": ["stable", "progressed"]}
FEATURE_SETS = {"lab": LAB + HISTORY, "website": WEBSITE + HISTORY}


# ----------------------------------------------------------------------------- follow-ups


def followup_visits(egfr, gap_days):
    """One row per follow-up: subject_id, time, egfr, creatinine, visit number (0 = first)."""
    e = egfr.assign(day=egfr["charttime"].dt.normalize())
    daily = (e.groupby(["subject_id", "day"], sort=True)
              .agg(time=("charttime", "max"), egfr=("egfr", "median"), creatinine=("creatinine", "median"))
              .reset_index())
    sid = daily["subject_id"].to_numpy()
    day = daily["day"].to_numpy().astype("datetime64[D]").astype(np.int64)
    keep = np.zeros(len(daily), dtype=bool)
    last_sid, last_day = None, 0
    for i in range(len(daily)):  # a new follow-up starts gap_days after the previous one
        if sid[i] != last_sid or day[i] - last_day >= gap_days:
            keep[i] = True
            last_sid, last_day = sid[i], day[i]
    visits = daily.loc[keep, ["subject_id", "time", "egfr", "creatinine"]].reset_index(drop=True)
    visits["visit"] = visits.groupby("subject_id").cumcount()
    return visits


def history_features(visits, fcfg, seed):
    """Prediction points (from the 2nd follow-up) with the history inputs known at each one."""
    rng = np.random.default_rng(seed)
    recent = fcfg["recent_days"]
    rows = []
    for sid, v in visits.groupby("subject_id", sort=False):
        if len(v) < fcfg["min_visits"]:
            continue
        t = (v["time"] - v["time"].iloc[0]).dt.total_seconds().to_numpy() / 86400
        g = v["egfr"].to_numpy()
        ks = np.arange(fcfg["min_visits"] - 1, len(v))
        if len(ks) > fcfg["max_landmarks_per_patient"]:
            ks = np.sort(rng.choice(ks, fcfg["max_landmarks_per_patient"], replace=False))
        x = t / 365.25
        for k in ks:
            n = k + 1
            xs, gs = x[:n], g[:n]
            spread = n * (xs * xs).sum() - xs.sum() ** 2
            trend = (n * (xs * gs).sum() - xs.sum() * gs.sum()) / spread if spread > 0 else np.nan
            window = (t[:k] >= t[k] - recent)  # earlier follow-ups within the last 12 months
            usual = np.median(g[:k][window]) if window.any() else np.nan
            if window.any():
                j = np.flatnonzero(window)[np.argmax(g[:k][window])]
                best, since_best = g[j], t[k] - t[j]
            else:
                best, since_best = np.nan, np.nan
            gap = t[k] - t[k - 1]
            rows.append((sid, v["time"].iloc[k], g[k], v["creatinine"].iloc[k], n, t[k] / 365.25, g[k - 1], gap,
                         g[k] - g[k - 1], (g[k] - g[k - 1]) / gap * 365.25 if gap > 0 else np.nan,
                         usual, (g[k] / usual - 1) * 100 if usual == usual else np.nan, best, since_best, trend))
    cols = ["subject_id", "time", "egfr_last", "creatinine_last"] + HISTORY
    return pd.DataFrame(rows, columns=cols)


# ----------------------------------------------------------------------------- current-visit inputs


def _asof(points, events, value_cols, time_col, lookback_days):
    """The latest event value at or before each prediction point (within lookback_days)."""
    left = points[["row", "subject_id", "time"]].sort_values("time")
    right = events.sort_values(time_col).rename(columns={time_col: "_t"})
    out = pd.merge_asof(left, right[["subject_id", "_t"] + value_cols], left_on="time", right_on="_t",
                        by="subject_id", direction="backward", tolerance=pd.Timedelta(days=lookback_days))
    return out.set_index("row")[value_cols].reindex(points["row"]).to_numpy()


def current_features(points, tables, cfg, fcfg):
    p = points.copy()
    p["row"] = np.arange(len(p))
    p["subject_id"] = p["subject_id"].astype("int64")
    lookback = fcfg["lab_lookback_days"]

    demo = p[["subject_id"]].merge(tables["patients"].astype({"subject_id": "int64"}), on="subject_id", how="left")
    p["age"] = (demo["anchor_age"] + p["time"].dt.year - demo["anchor_year"]).to_numpy()
    p["female"] = (demo["gender"] == "F").astype(int).to_numpy()

    labs = tables["labs"]
    for name in FORM_LABS + EXTRA_LABS:
        rows = labs.loc[(labs["itemid"] == cfg["labs"][name]) & labs["valuenum"].notna(), ["subject_id", "charttime", "valuenum"]]
        rows = rows.astype({"subject_id": "int64"}).rename(columns={"valuenum": f"{name}_last"})
        p[f"{name}_last"] = _asof(p, rows, [f"{name}_last"], "charttime", lookback)[:, 0]

    urine = labs[labs["itemid"] == cfg["urine_protein_itemid"]]
    urine = urine.assign(urine_protein_last=urine_protein_level(urine)).dropna(subset=["urine_protein_last"])
    urine = urine[["subject_id", "charttime", "urine_protein_last"]].astype({"subject_id": "int64"})
    p["urine_protein_last"] = _asof(p, urine, ["urine_protein_last"], "charttime", lookback)[:, 0]

    omr = tables["omr"].astype({"subject_id": "int64"})
    bp = omr[omr["result_name"] == "Blood Pressure"]
    parts = bp["result_value"].str.extract(r"^(\d+)/(\d+)$").astype(float)
    bp = bp.assign(sbp_mean=parts[0], dbp_mean=parts[1]).dropna(subset=["sbp_mean"])
    p[["sbp_mean", "dbp_mean"]] = _asof(p, bp, ["sbp_mean", "dbp_mean"], "chartdate", lookback)
    for result_name, feature, factor in [("BMI (kg/m2)", "bmi_last", 1.0), ("Weight (Lbs)", "weight_kg_last", 0.45359),
                                         ("Height (Inches)", "height_cm_last", 2.54)]:
        sel = omr[omr["result_name"] == result_name]
        sel = sel.assign(**{feature: pd.to_numeric(sel["result_value"], errors="coerce") * factor}).dropna(subset=[feature])
        p[feature] = _asof(p, sel, [feature], "chartdate", 3650 if feature == "height_cm_last" else lookback)[:, 0]

    dx = timed_diagnoses(tables["diagnoses"], tables["admissions"]).astype({"subject_id": "int64"})
    for flag in ["hypertension", "diabetes", "cardiovascular"]:
        first = dx.loc[code_mask(dx, cfg["codes"][flag])].groupby("subject_id")["known_time"].min()
        known = p["subject_id"].map(first)
        p[f"dx_{flag}"] = (known.notna() & (known <= p["time"])).astype(int)
    return p.drop(columns="row")


# ----------------------------------------------------------------------------- labels


def add_labels(points, egfr, timeline, cfg):
    """onset_label / progression_label (NaN when the visit is not in that task's cohort)."""
    p = points.copy()
    tl = timeline.reindex(p["subject_id"].to_numpy())
    ckd, esrd, end = (tl[c].to_numpy() for c in ["ckd_time", "esrd_time", "followup_end"])
    ckd, esrd, end = pd.to_datetime(ckd), pd.to_datetime(esrd), pd.to_datetime(end)
    t = pd.to_datetime(p["time"].to_numpy())

    o = cfg["labels"]["onset"]
    horizon = pd.Timedelta(days=o["horizon_days"])
    no_ckd = ckd.isna() | (ckd > t)
    eligible = (p["egfr_last"].to_numpy() >= cfg["labels"]["egfr_ckd_threshold"]) & no_ckd
    positive = (ckd > t) & (ckd <= t + horizon)
    observed = end >= t + horizon
    p["onset_label"] = np.where(eligible & (positive | observed), positive.astype(float), np.nan)
    p["onset_label_eligible"] = eligible

    r = cfg["labels"]["progression"]
    horizon = pd.Timedelta(days=r["horizon_days"])
    has_ckd = ckd.notna() & (ckd <= t) & (esrd.isna() | (esrd > t))
    idx = np.flatnonzero(has_ckd)
    label = np.full(len(p), np.nan)
    if len(idx):
        pts = pd.DataFrame({"pid": idx, "subject_id": p["subject_id"].to_numpy()[idx], "t": t[idx]})
        e = egfr[["subject_id", "charttime", "egfr"]].astype({"subject_id": "int64"})
        sids = pts["subject_id"].unique()
        event = pd.Series(False, index=pts["pid"])
        base_ok = pd.Series(False, index=pts["pid"])
        for chunk in np.array_split(sids, max(1, len(sids) // 5000)):  # keep the join small
            m = pts[pts["subject_id"].isin(chunk)].merge(e[e["subject_id"].isin(chunk)], on="subject_id")
            before = m[(m["charttime"] <= m["t"]) & (m["charttime"] >= m["t"] - pd.Timedelta(days=r["baseline_window_days"]))]
            baseline = before.groupby("pid")["egfr"].median()
            base_ok.loc[baseline.index] = True
            after = m[(m["charttime"] > m["t"]) & (m["charttime"] <= m["t"] + horizon)]
            after = after.assign(base=after["pid"].map(baseline))
            low = after[after["egfr"] <= (1 - r["egfr_drop_fraction"]) * after["base"]]
            span = low.groupby("pid")["charttime"].agg(lambda s: s.max() - s.min())
            event.loc[span.index[span >= pd.Timedelta(days=r["confirm_gap_days"])]] = True
        esrd_event = (esrd[idx] > t[idx]) & (esrd[idx] <= t[idx] + horizon)
        pos = event.to_numpy() | esrd_event
        obs = end[idx] >= t[idx] + pd.Timedelta(days=r["min_followup_days"])
        keep = base_ok.to_numpy() & (pos | obs)
        label[idx[keep]] = pos[keep].astype(float)
    p["progression_label"] = label
    p["progression_label_eligible"] = has_ckd
    return p


# ----------------------------------------------------------------------------- models


def fit(make, X, y, columns, seed, blanks):
    if blanks:  # website models: also learn from rows with optional values left empty
        X, y = with_blanks(X, y, columns, seed)
    pre = make_preprocessor().fit(X)
    return pre, make(seed).fit(pre.transform(X), y)


def grouped_oof(make, X, y, groups, n_folds, seed, columns, blanks):
    """Out-of-fold probabilities on development data, with each patient's visits kept together."""
    proba = np.zeros(len(y))
    for k, (tr, va) in enumerate(StratifiedGroupKFold(n_folds, shuffle=True, random_state=seed).split(X, y, groups)):
        pre, model = fit(make, X[tr], y[tr], columns, seed + k, blanks)
        proba[va] = model.predict_proba(pre.transform(X[va]))[:, 1]
    return proba


def builder(kind, params, cfg):
    if kind == "relu_mlp":
        settings = relu_settings(params, cfg["mlp"]) if params else cfg["mlp"]
        return lambda s: ReluMLPClassifier(2, settings, s)
    defaults = {k: cfg["xgboost"][k] for k in ("n_estimators", "max_depth", "learning_rate")}
    return lambda s: TunedXGBoost(params or {**defaults, "class_weighting": True}, s, cfg["xgboost"].get("device", "cpu"))


def tune(kind, X, y, groups, cols, blanks, cfg, seed, label):
    tcfg = cfg["followup"]["tuning"]
    suggest = suggest_relu if kind == "relu_mlp" else suggest_xgboost
    started = time.time()

    def objective(trial):
        oof = grouped_oof(builder(kind, suggest(trial), cfg), X, y, groups, tcfg["cv_folds"], seed, cols, blanks)
        return best_cutoff(y, oof)[1]

    def progress(study, trial):
        print(f"    {label} trial {trial.number + 1}: F1 {trial.value:.3f} (best {study.best_value:.3f}, "
              f"{(time.time() - started) / 60:.1f} min)", flush=True)

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(objective, n_trials=tcfg["n_trials"], timeout=tcfg["timeout_minutes"] * 60, callbacks=[progress])
    return study.best_params, study.best_value, len(study.trials)


def patient_bootstrap(y, proba, cutoff, groups, seed, n=200):
    """95% intervals for F1 and ROC-AUC, resampling test patients (not visits)."""
    rng = np.random.default_rng(seed)
    ids = np.unique(groups)
    rows_of = pd.Series(np.arange(len(y))).groupby(groups).apply(np.array)
    f1s, aucs = [], []
    for _ in range(n):
        idx = np.concatenate(rows_of.loc[rng.choice(ids, len(ids))].to_numpy())
        if len(np.unique(y[idx])) < 2:
            continue
        f1s.append(test_metrics(y[idx], proba[idx], cutoff)["f1"])
        aucs.append(roc_auc_score(y[idx], proba[idx]))
    q = lambda a: f"{np.percentile(a, 2.5):.3f}-{np.percentile(a, 97.5):.3f}"
    return q(f1s), q(aucs)


def patient_split(d, label, test_fraction, seed):
    """Row indices of development and test points: patients (not visits) split 80/20, stratified by
    whether the patient ever has the outcome. Every visit of a patient is on the same side."""
    patient_pos = d.groupby("subject_id")[label].max()
    rng = np.random.default_rng(seed)
    test_patients = set()
    for value in (0, 1):
        ids = patient_pos.index[patient_pos == value].to_numpy().copy()
        rng.shuffle(ids)
        test_patients.update(ids[: int(round(len(ids) * test_fraction))])
    is_test = d["subject_id"].isin(test_patients).to_numpy()
    dev, test = np.flatnonzero(~is_test), np.flatnonzero(is_test)
    groups = d["subject_id"].to_numpy()
    assert not set(groups[dev]) & set(groups[test]), "a patient is in both development and test"
    return dev, test


def labelled(points, task):
    """The prediction points of one task whose 1-year outcome is known."""
    label = "onset_label" if task == "B_onset" else "progression_label"
    d = points[points[label].notna()].reset_index(drop=True)
    assert not d.duplicated(["subject_id", "time"]).any(), "a visit appears twice"
    return d, label


def build_points(cfg):
    """Strict follow-up cohort and its prediction points with inputs and labels (deterministic)."""
    fcfg, seed = cfg["followup"], cfg["seed"]
    tables = load_all(cfg)
    egfr = build_egfr(tables["labs"], tables["patients"], cfg)
    timeline = build_timeline(tables, egfr, cfg)
    visits = followup_visits(egfr, fcfg["gap_days"])
    gaps = visits.groupby("subject_id")["time"].diff().dt.total_seconds() / 86400
    per = visits.assign(gap=gaps).groupby("subject_id").agg(n=("time", "size"), max_gap=("gap", "max"))
    keep = per.index[(per["n"] >= fcfg["min_followups"]) & (per["max_gap"] <= fcfg["max_gap_days"])]
    visits = visits[visits["subject_id"].isin(keep)]
    points = history_features(visits, fcfg, seed)
    points = current_features(points, tables, cfg, fcfg)
    points = add_labels(points, egfr, timeline, cfg)
    return points, keep, visits


def run_task(name, data, cfg, seed, report, models_dir):
    d, label = labelled(data, name)
    eligible = data[f"{label}_eligible"].sum()
    y = d[label].astype(int).to_numpy()
    groups = d["subject_id"].to_numpy()

    dev, test = patient_split(d, label, cfg["test_fraction"], seed)
    report.append(f"\n## {name}\n\n{eligible} eligible visits; {eligible - len(d)} left out because the 1-year outcome "
                  f"is unknown. {len(d)} prediction points from {d['subject_id'].nunique()} patients: "
                  f"development {len(dev)} points / {len(set(groups[dev]))} patients, test {len(test)} points / "
                  f"{len(set(groups[test]))} patients. Outcome: {int(y.sum())} positive ({y.mean() * 100:.1f}%), "
                  f"development {y[dev].mean() * 100:.1f}%, test {y[test].mean() * 100:.1f}%.\n")
    print(report[-1].strip(), flush=True)

    folds = cfg["followup"]["tuning"]["cv_folds"]
    rows, tuned_params = [], {}
    for set_name, cols in FEATURE_SETS.items():
        X = d[cols].to_numpy(dtype=float)
        blanks = set_name == "website"
        for kind in ("relu_mlp", "xgboost"):
            label_txt = f"{name} {set_name} {kind}"
            params, cv_f1, n_trials = tune(kind, X[dev], y[dev], groups[dev], cols, blanks, cfg, seed, label_txt)
            tuned_params[f"{set_name}_{kind}"] = {"params": params, "cross_validated_f1": cv_f1, "trials": n_trials}
            print(f"  {label_txt}: {n_trials} trials, cross-validated F1 {cv_f1:.3f}", flush=True)
            for version, p in (("untuned", None), ("tuned", params)):
                make = builder(kind, p, cfg)
                oof = grouped_oof(make, X[dev], y[dev], groups[dev], folds, seed, cols, blanks)
                cutoff = best_cutoff(y[dev], oof)[0]
                calibration = fit_calibration(y[dev], oof)
                pre, model = fit(make, X[dev], y[dev], cols, seed, blanks)
                proba = model.predict_proba(pre.transform(X[test]))[:, 1]
                m = {k: v for k, v in test_metrics(y[test], proba, cutoff).items() if k != "rule"}
                m["brier_calibrated"] = brier_score_loss(y[test], calibrated(calibration, proba))
                row = {"inputs": set_name, "model": kind, "version": version, **m, "cutoff": cutoff}
                if version == "tuned":
                    row["f1_95ci"], row["roc_auc_95ci"] = patient_bootstrap(y[test], proba, cutoff, groups[test], seed)
                    pred = proba >= cutoff
                    row["confusion_tn_fp_fn_tp"] = [int((~pred & (y[test] == 0)).sum()), int((pred & (y[test] == 0)).sum()),
                                                    int((~pred & (y[test] == 1)).sum()), int((pred & (y[test] == 1)).sum())]
                    save_model(models_dir, f"{name}_{set_name}_{kind}", kind, model, pre, cols, cutoff, calibration, m)
                    if set_name == "website" and kind == "relu_mlp":
                        risk = calibrated(calibration, proba)
                        change = d["egfr_change_usual_pct"].to_numpy()[test]
                        report.append("Website ReLU, average estimated 1-year risk at test visits by change from the usual "
                                      f"eGFR of the last 12 months: fell 10%+ {np.nanmean(risk[change <= -10]) * 100:.1f}%, "
                                      f"about the same {np.nanmean(risk[np.abs(change) < 10]) * 100:.1f}%, "
                                      f"rose 10%+ {np.nanmean(risk[change >= 10]) * 100:.1f}%.\n")
                rows.append(row)
                print(f"    {version}: F1 {m['f1']:.3f}, ROC-AUC {m['roc_auc']:.3f}", flush=True)

    table = pd.DataFrame(rows)
    show = ["inputs", "model", "version", "accuracy", "precision", "recall", "specificity", "f1", "roc_auc", "pr_auc",
            "brier_calibrated", "f1_95ci", "roc_auc_95ci"]
    report.append(table[show].round(3).to_markdown(index=False) + "\n")
    return {"points": len(d), "patients": int(d["subject_id"].nunique()), "test_points": len(test),
            "tuned": tuned_params,
            "results": [{k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()} for r in rows]}


def save_model(models_dir, stem, kind, model, pre, cols, cutoff, calibration, metrics):
    """What inference needs: preprocessing, the model, the cutoff and the calibration."""
    meta = {"kind": kind, "cutoff": float(cutoff), "calibration": calibration,
            "preprocess": export_preprocessor(pre, cols), "test_metrics": {k: float(v) for k, v in metrics.items()}}
    if kind == "relu_mlp":
        meta["layers"] = export_network(model)
    else:
        model.model.save_model(str(models_dir / f"{stem}.ubj"))
        meta["booster"] = f"{stem}.ubj"
    (models_dir / f"{stem}.json").write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/full.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    cfg["data_root"] = PROJECT_ROOT / cfg["data_root"]
    fcfg, seed = cfg["followup"], cfg["seed"]
    warnings.filterwarnings("ignore")
    if cfg["mlp"].get("device") == "cuda":
        import torch
        torch.set_num_threads(2)

    t0 = time.time()
    # Strict cohort: 3+ follow-ups and no gap over a year between consecutive follow-ups.
    points, keep, visits = build_points(cfg)
    print(f"{len(keep)} patients, {len(visits)} follow-ups, {len(points)} prediction points "
          f"({(time.time() - t0) / 60:.1f} min)", flush=True)

    out_dir = PROJECT_ROOT / cfg["reports_dir"] / "followup"
    models_dir = PROJECT_ROOT / "models" / "followup"
    out_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)
    missing = points[LAB].isna().mean().sort_values(ascending=False)
    report = ["# Follow-up (longitudinal) models\n",
              f"Strict cohort: {len(keep)} patients with at least {fcfg['min_followups']} follow-ups (kidney tests "
              f"{fcfg['gap_days']}+ days apart) and no gap longer than {fcfg['max_gap_days']} days; {len(visits)} "
              f"follow-ups; {len(points)} prediction points (from the 2nd follow-up, at most "
              f"{fcfg['max_landmarks_per_patient']} per patient). Patients are split 80/20; every point of a test "
              "patient is in the test set. Optuna tuning, cutoffs and calibration use development patients only "
              "(patient-grouped cross-validation).\n",
              "Share of prediction points with each lab-model input missing:\n\n"
              + missing.round(3).to_frame("missing").to_markdown() + "\n",
              f"Points with every lab-model input present: {int(points[LAB].notna().all(axis=1).sum())} "
              f"({points[LAB].notna().all(axis=1).mean() * 100:.1f}%).\n"]
    results = {name: run_task(name, points, cfg, seed, report, models_dir) for name in TASKS}

    (out_dir / "followup_report.md").write_text("\n".join(report), encoding="utf-8")
    (out_dir / "followup_metrics.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
    print(f"Written to {out_dir} and {models_dir} ({(time.time() - t0) / 60:.1f} min)")


if __name__ == "__main__":
    main()
