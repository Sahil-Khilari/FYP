"""RenalSense hybrid score: 50% clinical assessment + 50% machine-learning prediction.

Usage (from the FYP folder):
    python -m src.hybrid --config configs/full.yaml

    S_final = 0.50 x S_clinical + 0.50 x S_ML          (both on 0-100)

  S_clinical  exploratory rule-based clinical assessment score (src/clinical_score.py): the share
              of assessable KDIGO-informed concern criteria that are met. Not a probability.
  S_ML        100 x calibrated probability of the task's outcome from a follow-up model
              (src/followup.py): the ReLU neural network or XGBoost, tuned settings. Calibration
              (Platt scaling) is fitted on out-of-fold development predictions.

Two hybrids are built for every task and input set, clinical + ReLU and clinical + XGBoost, and
compared with each part alone and with two simple baselines, on the same held-out test patients
and the same outcome. Decision thresholds are chosen on development patients only (out-of-fold
predictions, F1). S_final is a project decision score, not a probability: the equal weighting is a
design choice, examined in a weight-sensitivity check but not tuned. If S_clinical cannot be
calculated, S_final is not calculated either (no zero is substituted and the weights are not
renormalised).

Outcomes (src/followup.py), from the year after the visit:
  onset       - eGFR >= 60 and no CKD at the visit; CKD (persistent eGFR < 60 for 90+ days, or a CKD
                diagnosis) within 1 year
  progression - CKD at the visit; eGFR 40% below its usual level (confirmed 30+ days apart), or
                end-stage kidney disease / dialysis, within 1 year
These are eGFR-and-diagnosis based outcomes in hospital records, internally validated only.
"""
import argparse
import json
import sys
import time
import warnings

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score

from .clinical_score import ALERTS, CRITERIA, score_frame
from .config import PROJECT_ROOT, load_config
from .export_frontend import calibrated, export_network, export_preprocessor, fit_calibration
from .followup import FEATURE_SETS, TASKS, build_points, builder, fit, grouped_oof, labelled, patient_split
from .tune import best_cutoff, test_metrics

sys.path.insert(0, str(PROJECT_ROOT / "backend"))
from renalsense.model import Network  # noqa: E402  (the website's own inference code)

WEIGHTS = {"clinical": 0.5, "ml": 0.5}


def combine(clinical, ml, weights=WEIGHTS):
    """S_final on 0-100. NaN wherever either component is missing (never zero-filled or reweighted)."""
    clinical, ml = np.asarray(clinical, dtype=float), np.asarray(ml, dtype=float)
    out = weights["clinical"] * clinical + weights["ml"] * ml
    return np.where(np.isnan(clinical) | np.isnan(ml), np.nan, out)


def bands(threshold):
    """Exploratory project-specific bands for S_final, set from the development-selected threshold
    T: lower concern < T/2, moderate T/2-T, high T-(100+T)/2, very high above. Not clinical categories."""
    return [("lower concern", 0.0), ("moderate", threshold / 2), ("high", threshold), ("very high", (100 + threshold) / 2)]


def band_of(score, threshold):
    if score is None or np.isnan(score):
        return None
    name = "lower concern"
    for label, lower in bands(threshold):
        if score >= lower:
            name = label
    return name


def interpret(final, clinical, ml_probability, model_name, task, threshold, alert_reasons):
    """The output the website shows. A clinical alert is always reported, whatever the ML score."""
    outcome = {"B_onset": "CKD diagnosed within 1 year (eGFR now 60 or more, no CKD yet)",
               "C_progression": "eGFR falls 40% below its usual level, or kidney failure, within 1 year"}[task]
    return {
        "final_score": None if final is None or np.isnan(final) else round(float(final), 1),
        "band": band_of(final, threshold),
        "band_note": "Exploratory project-specific band (from the development-selected threshold); not a KDIGO category.",
        "clinical_score": None if clinical is None or np.isnan(clinical) else round(float(clinical), 1),
        "ml_model": model_name,
        "ml_probability_pct": None if ml_probability is None else round(100 * float(ml_probability), 1),
        "outcome": outcome,
        "window": "1 year after the visit",
        "clinical_alert": bool(alert_reasons),
        "alert_reasons": list(alert_reasons),
        "unavailable": None if final is not None and not np.isnan(final) else "Clinical score or ML prediction missing: the 50:50 score was not calculated.",
        "disclaimer": "An exploratory decision score from hospital records, not a diagnosis or a probability of CKD; "
                      "it does not replace clinical assessment.",
    }


def evaluate(y, score, threshold, groups, seed, probability=None, n_boot=200):
    """Metrics at a threshold chosen on development data; 95% intervals resample test patients."""
    m = {k: v for k, v in test_metrics(y, score, threshold).items() if k != "rule"}
    pred = score >= threshold
    m["tn_fp_fn_tp"] = [int((~pred & (y == 0)).sum()), int((pred & (y == 0)).sum()),
                        int((~pred & (y == 1)).sum()), int((pred & (y == 1)).sum())]
    m["brier"] = float(brier_score_loss(y, probability)) if probability is not None else None
    rng = np.random.default_rng(seed)
    ids = np.unique(groups)
    rows_of = pd.Series(np.arange(len(y))).groupby(groups).apply(np.array)
    aucs, f1s = [], []
    for _ in range(n_boot):
        idx = np.concatenate(rows_of.loc[rng.choice(ids, len(ids))].to_numpy())
        if len(np.unique(y[idx])) == 2:
            aucs.append(roc_auc_score(y[idx], score[idx]))
            f1s.append(test_metrics(y[idx], score[idx], threshold)["f1"])
    m["roc_auc_95ci"] = [float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))]
    m["f1_95ci"] = [float(np.percentile(f1s, 2.5)), float(np.percentile(f1s, 97.5))]
    return m


def network_json(model, pre, cols, classes, cutoff, calibration, test_auc):
    return {"classes": classes, "cutoff": cutoff, "calibration": calibration, "preprocess": export_preprocessor(pre, cols),
            "layers": export_network(model), "test_roc_auc": float(test_auc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/full.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    cfg["data_root"] = PROJECT_ROOT / cfg["data_root"]
    seed = cfg["seed"]
    warnings.filterwarnings("ignore")
    if cfg["mlp"].get("device") == "cuda":
        import torch
        torch.set_num_threads(2)
    t0 = time.time()
    tuned = json.loads((PROJECT_ROOT / cfg["reports_dir"] / "followup" / "followup_metrics.json").read_text())
    out_dir = PROJECT_ROOT / cfg["reports_dir"] / "hybrid"
    model_dir = PROJECT_ROOT / "backend" / "model" / "hybrid"
    out_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    points, keep, _ = build_points(cfg)
    clinical = score_frame(points)
    points = points.join(clinical[["clinical_score", "criteria_assessable", "clinical_alert"]])
    print(f"{len(keep)} patients, {len(points)} prediction points ({(time.time() - t0) / 60:.1f} min)", flush=True)

    report = ["# RenalSense hybrid score: 50% clinical + 50% ML\n", __doc__.split("Usage")[0].strip() + "\n",
              "## Clinical assessment score (exploratory, rule-based)\n",
              "S_clinical = 100 x criteria met / criteria assessable. Every criterion counts equally; a criterion "
              "with missing values is not assessable (never assumed normal); the current eGFR is required.\n",
              "| Criterion | Rule | Rationale | Source |\n|---|---|---|---|\n" + "\n".join(
                  f"| {c.key} | {c.description} | {c.rationale} | {c.reference} |" for c in CRITERIA),
              "\nAlerts (reported separately, never reduced by the ML score): " + "; ".join(t for _, t in ALERTS) + ".\n",
              f"Clinical score available for {points['clinical_score'].notna().mean() * 100:.1f}% of prediction points; "
              f"criteria assessable per point: median {points['criteria_assessable'].median():.0f} of {len(CRITERIA)}.\n"]
    config_out = {"weights": WEIGHTS, "criteria": [c.key for c in CRITERIA], "tasks": {}}
    summary = {}

    for task, classes in TASKS.items():
        d, label = labelled(points, task)
        y = d[label].astype(int).to_numpy()
        groups = d["subject_id"].to_numpy()
        dev, test = patient_split(d, label, cfg["test_fraction"], seed)
        s_clin = d["clinical_score"].to_numpy()
        report.append(f"\n## {task}\n\n{len(d)} points / {d['subject_id'].nunique()} patients; development "
                      f"{len(dev)} / {len(set(groups[dev]))}, test {len(test)} / {len(set(groups[test]))}; outcome "
                      f"{y[dev].mean() * 100:.1f}% (development), {y[test].mean() * 100:.1f}% (test).\n")
        rows, sens = [], []
        folds = cfg["followup"]["tuning"]["cv_folds"]

        # Clinical score alone (threshold chosen on development points).
        thr = best_cutoff(y[dev], s_clin[dev])[0]
        rows.append({"inputs": "-", "score": "Clinical assessment alone", "threshold": thr,
                     **evaluate(y[test], s_clin[test], thr, groups[test], seed)})
        # Baselines: always "no outcome"; and a logistic regression on current eGFR and its change.
        rows.append({"inputs": "-", "score": "Baseline: always negative", "threshold": None, "accuracy": float((y[test] == 0).mean()),
                     "precision": 0.0, "recall": 0.0, "specificity": 1.0, "f1": 0.0, "roc_auc": 0.5,
                     "pr_auc": float(y[test].mean())})
        base_cols = ["egfr_last", "egfr_change_usual_pct"]
        med = d.loc[dev, base_cols].median()
        lr = LogisticRegression(max_iter=1000).fit(d.loc[dev, base_cols].fillna(med), y[dev])
        p_dev, p_test = (lr.predict_proba(d.loc[i, base_cols].fillna(med))[:, 1] for i in (dev, test))
        thr = best_cutoff(y[dev], p_dev)[0]
        rows.append({"inputs": "-", "score": "Baseline: eGFR + eGFR change (logistic)", "threshold": thr,
                     **evaluate(y[test], p_test, thr, groups[test], seed, probability=p_test)})

        config_out["tasks"][task] = {}
        for set_name, cols in FEATURE_SETS.items():
            X = d[cols].to_numpy(dtype=float)
            blanks = set_name == "website"
            ml_dev, ml_test = {}, {}
            for kind in ("relu_mlp", "xgboost"):
                params = tuned[task]["tuned"][f"{set_name}_{kind}"]["params"]
                make = builder(kind, params, cfg)
                oof = grouped_oof(make, X[dev], y[dev], groups[dev], folds, seed, cols, blanks)
                calibration = fit_calibration(y[dev], oof)
                pre, model = fit(make, X[dev], y[dev], cols, seed, blanks)
                raw_test = model.predict_proba(pre.transform(X[test]))[:, 1]
                ml_dev[kind] = 100 * calibrated(calibration, oof)
                ml_test[kind] = 100 * calibrated(calibration, raw_test)
                ml_thr = best_cutoff(y[dev], ml_dev[kind])[0]
                name = "ReLU neural network" if kind == "relu_mlp" else "XGBoost"
                ml_eval = evaluate(y[test], ml_test[kind], ml_thr, groups[test], seed, probability=ml_test[kind] / 100)
                rows.append({"inputs": set_name, "score": f"{name} alone (calibrated %)", "threshold": ml_thr, **ml_eval})

                # The 50:50 hybrid: threshold chosen on development out-of-fold scores.
                h_dev, h_test = combine(s_clin[dev], ml_dev[kind]), combine(s_clin[test], ml_test[kind])
                ok_dev, ok_test = ~np.isnan(h_dev), ~np.isnan(h_test)
                h_thr = best_cutoff(y[dev][ok_dev], h_dev[ok_dev])[0]
                h_eval = evaluate(y[test][ok_test], h_test[ok_test], h_thr, groups[test][ok_test], seed)
                rows.append({"inputs": set_name, "score": f"Hybrid: 50% clinical + 50% {name}", "threshold": h_thr,
                             "not_calculated": int((~ok_test).sum()), **h_eval})
                band_rate = {}
                for band_name, _ in bands(h_thr):
                    sel = np.array([band_of(s, h_thr) == band_name for s in h_test])
                    band_rate[band_name] = [int(sel.sum()), float(y[test][sel].mean()) if sel.any() else None]
                rho = spearmanr(s_clin[test], ml_test[kind], nan_policy="omit").correlation
                for w in (0.0, 0.25, 0.5, 0.75, 1.0):
                    weights = {"clinical": w, "ml": 1 - w}
                    hd, ht = combine(s_clin[dev], ml_dev[kind], weights), combine(s_clin[test], ml_test[kind], weights)
                    sens.append({"inputs": set_name, "ml": name, "clinical_weight": w,
                                 "dev_oof_roc_auc": roc_auc_score(y[dev][ok_dev], hd[ok_dev]),
                                 "test_roc_auc": roc_auc_score(y[test][ok_test], ht[ok_test])})

                # Inference files: the website runs these with backend/renalsense/model.py (or XGBoost).
                stem = f"{task}_{set_name}_{kind}"
                if kind == "relu_mlp":
                    # The decision thresholds (calibrated %, hybrid 0-100) are kept in hybrid.json.
                    meta = network_json(model, pre, cols, classes, None, calibration, ml_eval["roc_auc"])
                    net = Network.from_json(meta)
                    check = net.calibrated_from_logit(net.logits(net.preprocess(X[test][:200]))[:, 0])
                    assert np.max(np.abs(check * 100 - ml_test[kind][:200])) < 1e-3, "exported network differs"
                else:
                    model.model.save_model(str(model_dir / f"{stem}.ubj"))
                    meta = {"kind": "xgboost", "booster": f"{stem}.ubj", "preprocess": export_preprocessor(pre, cols),
                            "calibration": calibration, "classes": classes}
                (model_dir / f"{stem}.json").write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")
                config_out["tasks"][task][f"{set_name}_{kind}"] = {
                    "model_file": f"{stem}.json", "columns": cols, "ml_threshold_pct": ml_thr,
                    "hybrid_threshold": h_thr, "bands": bands(h_thr)}
                report.append(f"{set_name} / {name}: Spearman correlation of clinical and ML scores on test points "
                              f"{rho:.2f}. Test outcome rate by hybrid band: " + ", ".join(
                                  f"{b} {n} points ({r * 100:.1f}%)" if r is not None else f"{b} 0 points" for b, (n, r) in band_rate.items()) + ".\n")
                print(f"  {task} {set_name} {kind}: ML F1 {ml_eval['f1']:.3f} AUC {ml_eval['roc_auc']:.3f} | "
                      f"hybrid F1 {h_eval['f1']:.3f} AUC {h_eval['roc_auc']:.3f} ({(time.time() - t0) / 60:.1f} min)", flush=True)

        table = pd.DataFrame(rows)
        show = ["inputs", "score", "threshold", "accuracy", "precision", "recall", "specificity", "f1", "roc_auc", "pr_auc", "brier"]
        fmt = table[show].copy()
        for c in show[2:]:
            fmt[c] = fmt[c].map(lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.3f}")
        fmt["ROC-AUC 95% CI"] = table.get("roc_auc_95ci").map(lambda v: f"{v[0]:.3f}-{v[1]:.3f}" if isinstance(v, list) else "")
        fmt["confusion (tn, fp, fn, tp)"] = table.get("tn_fp_fn_tp").map(lambda v: ", ".join(map(str, v)) if isinstance(v, list) else "")
        report.append("Test results (thresholds chosen on development patients):\n\n" + fmt.to_markdown(index=False) + "\n")
        report.append("Weight sensitivity (S = w x clinical + (1 - w) x ML; the project uses w = 0.5, not tuned):\n\n"
                      + pd.DataFrame(sens).round(3).to_markdown(index=False) + "\n")
        summary[task] = {"rows": table.to_dict(orient="records"), "weight_sensitivity": sens}

    report.append("\n## Limitations\n\n"
                  "- The clinical score is an exploratory concern measure (equal-weight count of criteria), not a validated "
                  "risk score and not a probability; the 50:50 hybrid is therefore an exploratory decision score.\n"
                  "- Urine protein is a dipstick result; the albumin-to-creatinine ratio was not used.\n"
                  "- Outcomes come from hospital laboratory results and diagnosis codes (MIMIC-IV, one hospital); results "
                  "are internal (held-out patients), not external validation. Patients were split at random, not by time.\n"
                  "- Patients in the strict cohort are those who were tested repeatedly, which is not a random sample.\n")
    (out_dir / "hybrid_report.md").write_text("\n".join(report), encoding="utf-8")
    (out_dir / "hybrid_metrics.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
    (model_dir / "hybrid.json").write_text(json.dumps(config_out, indent=1, default=float), encoding="utf-8")
    print(f"Written to {out_dir} and {model_dir} ({(time.time() - t0) / 60:.1f} min)")


if __name__ == "__main__":
    main()
