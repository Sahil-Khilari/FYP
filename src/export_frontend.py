"""Export trained models and results for the web dashboard (frontend/).

Usage (from the FYP folder):
    python -m src.export_frontend --config configs/synthetic_40k.yaml

Two kinds of model are involved:
  - Research models: the models of the report, trained on the full feature set (112 or 127
    features, including test counts and trends over a patient's hospital history).
  - App models: the same ReLU networks, trained on the same patients, labels and split, but
    only on the values the web form collects (age, sex, the latest value of each laboratory
    test, blood pressure, body size and three conditions). A single form submission has no
    test history, so the research models would be applied far outside their training data;
    the app models match what the form provides.

Writes to frontend/src/model/generated/:
  models.json    - app models: feature columns, imputer and scaler values, network weights, cutoff
  metrics.json   - held-out test results of the research models and of the app models
  fixtures.json  - a few test patients with the Python probabilities, used to check the browser code
and copies the result figures to frontend/public/figures/.

All models are trained exactly as in the reports: same development/test split, same seeds,
default settings for the stage model, tuned settings (best_params.json) for onset and progression.
"""
import argparse
import json
import shutil
import warnings

import numpy as np
from sklearn.model_selection import train_test_split

from .config import PROJECT_ROOT, load_config
from .evaluate import binary_metrics, multiclass_metrics
from .features import build_features
from .ingest import load_all
from .labels import build_egfr, build_timeline
from .models import ReluMLPClassifier, make_models
from .preprocess import make_preprocessor
from .run import TASKS
from .tune import TunedXGBoost, best_cutoff, out_of_fold, relu_settings, test_metrics

OUT = PROJECT_ROOT / "frontend" / "src" / "model" / "generated"
FIGURES_OUT = PROJECT_ROOT / "frontend" / "public" / "figures"
DIGITS = 7  # significant digits kept for weights
APP_LABS = ["creatinine", "egfr", "bun", "albumin", "sodium", "potassium", "hemoglobin"]
APP_OTHER = ["sbp_mean", "dbp_mean", "bmi_last", "weight_kg_last", "height_cm_last",
             "dx_hypertension", "dx_diabetes", "dx_cardiovascular"]


def app_columns(columns):
    """The features the web form can provide, in model order."""
    wanted = ["age", "female"] + [f"{lab}_last" for lab in APP_LABS] + APP_OTHER
    return [c for c in wanted if c in columns]


def rounded(a):
    return [float(f"{v:.{DIGITS}g}") for v in np.asarray(a, dtype=float).ravel()]


def export_preprocessor(pre, columns):
    imputer = pre.named_steps["simpleimputer"]
    scaler = pre.named_steps["standardscaler"]
    stats = imputer.statistics_
    kept = [i for i in range(len(columns)) if not np.isnan(stats[i])]  # all-empty columns are dropped
    indicator = imputer.indicator_.features_.tolist() if imputer.indicator_ is not None else []
    return {
        "columns": columns,
        "kept": kept,
        "medians": rounded(stats),
        "indicator": indicator,
        "mean": rounded(scaler.mean_),
        "scale": rounded(scaler.scale_),
    }


def export_network(model):
    layers = []
    for module in model.net.layers:
        if module.__class__.__name__ == "Linear":
            w = module.weight.detach().numpy()
            layers.append({"in": int(w.shape[1]), "out": int(w.shape[0]), "weight": rounded(w),
                           "bias": rounded(module.bias.detach().numpy())})
    return layers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/synthetic_40k.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    cfg["data_root"] = PROJECT_ROOT / cfg["data_root"]
    warnings.filterwarnings("ignore")
    seed = cfg["seed"]
    best = json.loads((PROJECT_ROOT / cfg["reports_dir"] / "tuning" / "best_params.json").read_text())

    tables = load_all(cfg)
    egfr = build_egfr(tables["labs"], tables["patients"], cfg)
    timeline = build_timeline(tables, egfr, cfg)

    models_out, metrics_out, fixtures_out = {}, {"tasks": {}}, {}
    for name, (build_cohort, class_names, include_creatinine) in TASKS.items():
        cohort = build_cohort(timeline, egfr, cfg)
        features = build_features(tables, egfr, cohort, cfg, include_creatinine)
        y = cohort["label"].to_numpy()
        columns = list(features.columns)
        X = features.to_numpy(dtype=float)
        dev, test = train_test_split(np.arange(len(y)), test_size=cfg["test_fraction"], stratify=y, random_state=seed)
        n_classes = len(class_names)
        metric_fn = binary_metrics if n_classes == 2 else multiclass_metrics

        pre = make_preprocessor().fit(X[dev])
        Xd, Xt = pre.transform(X[dev]), pre.transform(X[test])

        # Default models, exactly as the final models of src.run.
        rows = []
        for model_name, model in make_models(n_classes, cfg, seed).items():
            model.fit(Xd, y[dev])
            rows.append({"model": model_name, "version": "default", "cutoff": 0.5,
                         **metric_fn(y[test], model.predict_proba(Xt))})

        if name != "A_stage":
            # Tuned research models, exactly as in src.tune.
            b = best[name]
            relu = ReluMLPClassifier(2, relu_settings(b["relu_mlp"]["params"], cfg["mlp"]), seed).fit(Xd, y[dev])
            xgb = TunedXGBoost(b["xgboost"]["params"], seed).fit(Xd, y[dev])
            for model_name, model in [("xgboost", xgb), ("relu_mlp", relu)]:
                rows.append({"model": model_name, "version": "tuned", **test_metrics(
                    y[test], model.predict_proba(Xt)[:, 1], b[model_name]["cutoff"])})

        # App model: same patients, split and network settings, form features only.
        app_cols = app_columns(columns)
        idx = [columns.index(c) for c in app_cols]
        Xa = X[:, idx]
        app_pre = make_preprocessor().fit(Xa[dev])
        if name == "A_stage":
            app_settings, cutoff = cfg["mlp"], None
        else:
            app_settings = relu_settings(best[name]["relu_mlp"]["params"], cfg["mlp"])
            folds = cfg["tuning"]["relu_mlp"]["cv_folds"]
            # Decision cutoff chosen on development data only (out-of-fold), never on the test set.
            dev_proba = out_of_fold(lambda s: ReluMLPClassifier(2, app_settings, s), Xa[dev], y[dev], folds, seed)
            cutoff = best_cutoff(y[dev], dev_proba)[0]
        exported = ReluMLPClassifier(n_classes, app_settings, seed).fit(app_pre.transform(Xa[dev]), y[dev])
        proba_test = exported.predict_proba(app_pre.transform(Xa[test]))
        app_row = (multiclass_metrics(y[test], proba_test) if cutoff is None
                   else test_metrics(y[test], proba_test[:, 1], cutoff))
        rows.append({"model": "relu_mlp", "version": "app", "cutoff": cutoff if cutoff is not None else 0.5,
                     **{k: v for k, v in app_row.items() if k != "cutoff"}})
        models_out[name] = {
            "classes": class_names,
            "cutoff": cutoff,
            "preprocess": export_preprocessor(app_pre, app_cols),
            "layers": export_network(exported),
            "test_roc_auc": float(app_row["roc_auc"]),
        }
        counts = {c: int((y == i).sum()) for i, c in enumerate(class_names)}
        metrics_out["tasks"][name] = {"patients": int(len(y)), "development": int(len(dev)), "test": int(len(test)),
                                      "class_counts": counts, "features": len(columns),
                                      "results": [{k: (float(v) if isinstance(v, (float, np.floating)) else v)
                                                   for k, v in r.items()} for r in rows]}
        pick = test[:12]
        fixtures_out[name] = [{"features": [None if np.isnan(v) else float(v) for v in Xa[i]],
                               "proba": [float(p) for p in proba_test[list(test).index(i)]]} for i in pick]
        print(f"{name}: {len(y)} patients; app model on {len(app_cols)} form features, "
              f"{len(models_out[name]['layers'])} layers, test ROC-AUC {app_row['roc_auc']:.3f}, "
              f"F1 {app_row['f1']:.3f}" + (f", cutoff {cutoff:.3f}" if cutoff is not None else ""))

    metrics_out["cohort"] = {"description": "Cohort of 40,000 patients simulated from the MIMIC-IV schema and distributions",
                             "patients": int(len(timeline))}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "models.json").write_text(json.dumps(models_out, separators=(",", ":")), encoding="utf-8")
    (OUT / "metrics.json").write_text(json.dumps(metrics_out, indent=1), encoding="utf-8")
    (OUT / "fixtures.json").write_text(json.dumps(fixtures_out, separators=(",", ":")), encoding="utf-8")

    FIGURES_OUT.mkdir(parents=True, exist_ok=True)
    for png in (PROJECT_ROOT / cfg["reports_dir"] / "figures").glob("*.png"):
        shutil.copy(png, FIGURES_OUT / png.name)
    print(f"Written to {OUT} and {FIGURES_OUT}")


if __name__ == "__main__":
    main()
