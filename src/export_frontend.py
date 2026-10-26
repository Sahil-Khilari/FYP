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

Writes:
  backend/model/models.json    - app models, run by the RenalSense server (backend/renalsense/model.py):
                                 feature columns, imputer and scaler values, network weights, cutoff,
                                 and (onset, progression) a Platt calibration of the probability
  backend/model/fixtures.json  - a few test patients with the PyTorch probabilities, used by the
                                 backend tests to check the server's numpy implementation (local only)
  frontend/src/model/generated/metrics.json - held-out test results of the research and app models
and copies the result figures to frontend/public/figures/.

All models are trained exactly as in the reports: same development/test split, same seeds,
default settings for the stage model, tuned settings (best_params.json) for onset and progression.
"""
import argparse
import json
import shutil
import warnings

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import StratifiedKFold, train_test_split

from .config import PROJECT_ROOT, load_config
from .evaluate import binary_metrics, multiclass_metrics
from .features import build_features
from .ingest import load_all
from .labels import build_egfr, build_timeline
from .models import ReluMLPClassifier, make_models
from .preprocess import make_preprocessor
from .run import TASKS
from .tune import TunedXGBoost, best_cutoff, relu_settings, test_metrics

OUT = PROJECT_ROOT / "frontend" / "src" / "model" / "generated"
MODEL_OUT = PROJECT_ROOT / "backend" / "model"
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
            w = module.weight.detach().cpu().numpy()  # weights may live on the GPU
            layers.append({"in": int(w.shape[1]), "out": int(w.shape[0]), "weight": rounded(w),
                           "bias": rounded(module.bias.detach().cpu().numpy())})
    return layers


# Values a user may leave empty on the form, blanked together (a blood pressure reading has both
# numbers; weight, height and BMI come from the same two fields).
OPTIONAL_GROUPS = [["bun_last"], ["albumin_last"], ["sodium_last"], ["potassium_last"], ["hemoglobin_last"],
                   ["sbp_mean", "dbp_mean"], ["bmi_last", "weight_kg_last", "height_cm_last"]]


def with_blanks(X, y, columns, seed):
    """The training rows plus a copy in which optional values are blanked at random.

    Hospital patients almost always had these tests, so a network trained on them alone reads
    an empty form field as a strong (and wrong) signal. In the copy each optional group is
    blanked with probability 1/2, and one row in five has every optional value blanked, so the
    network learns to rely on age, sex and creatinine when that is all it is given.
    """
    rng = np.random.default_rng(seed)
    blanked = X.copy()
    every = rng.random(len(X)) < 0.2
    for group in OPTIONAL_GROUPS:
        idx = [columns.index(c) for c in group if c in columns]
        if idx:
            rows = every | (rng.random(len(X)) < 0.5)
            blanked[np.ix_(rows, idx)] = np.nan
    return np.vstack([X, blanked]), np.concatenate([y, y])


def fit_app_model(n_classes, settings, X, y, columns, seed):
    """Preprocessor and ReLU network of a website model, trained with blanked copies."""
    Xb, yb = with_blanks(X, y, columns, seed)
    pre = make_preprocessor().fit(Xb)
    return pre, ReluMLPClassifier(n_classes, settings, seed).fit(pre.transform(Xb), yb)


def app_out_of_fold(settings, X, y, columns, n_folds, seed):
    """Out-of-fold probabilities on the real (not blanked) development rows."""
    proba = np.zeros(len(y))
    for k, (tr, va) in enumerate(StratifiedKFold(n_folds, shuffle=True, random_state=seed).split(X, y)):
        pre, model = fit_app_model(2, settings, X[tr], y[tr], columns, seed + k)
        proba[va] = model.predict_proba(pre.transform(X[va]))[:, 1]
    return proba


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def fit_calibration(y, proba):
    """Platt scaling: calibrated = sigmoid(slope * logit(p) + intercept), fitted on out-of-fold
    development probabilities. Class weighting and the F1 cutoff push the network's raw output
    away from the real frequency; this maps it back so the website can show it as a chance."""
    lr = LogisticRegression(C=1e6).fit(logit(proba).reshape(-1, 1), y)
    return {"slope": float(lr.coef_[0, 0]), "intercept": float(lr.intercept_[0])}


def calibrated(cal, p):
    return 1 / (1 + np.exp(-(cal["slope"] * logit(p) + cal["intercept"])))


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

        b = best.get(name)
        if b:
            # Tuned research models, exactly as in src.tune: tuned settings and the decision rule chosen
            # on development data (a cutoff for two classes, class weights for three).
            tuned = {
                "xgboost": TunedXGBoost(b["xgboost"]["params"], seed, cfg["xgboost"].get("device", "cpu")),
                "relu_mlp": ReluMLPClassifier(n_classes, relu_settings(b["relu_mlp"]["params"], cfg["mlp"]), seed),
            }
            for model_name, model in tuned.items():
                proba = model.fit(Xd, y[dev]).predict_proba(Xt)
                rule = b[model_name]["rule"]
                row = test_metrics(y[test], proba[:, 1] if n_classes == 2 else proba,
                                   rule if n_classes == 2 else np.asarray(rule))
                rows.append({"model": model_name, "version": "tuned",
                             "cutoff": float(rule) if n_classes == 2 else 0.5,
                             **{k: v for k, v in row.items() if k != "rule"}})

        # App model: same patients, split and network settings, form features only.
        if name == "A_stage":
            # The website's stage model also sees the entered creatinine (with age and sex, the
            # basis of eGFR): its stage estimate is then anchored on kidney function and not only
            # on indirect signs. eGFR itself stays out (it is the stage's definition).
            app_table = build_features(tables, egfr, cohort, cfg, include_creatinine=True)
            app_cols = [c for c in app_columns(list(app_table.columns)) if not c.startswith("egfr")]
            Xa = app_table[app_cols].to_numpy(dtype=float)
        else:
            app_cols = app_columns(columns)
            Xa = X[:, [columns.index(c) for c in app_cols]]
        app_settings = relu_settings(b["relu_mlp"]["params"], cfg["mlp"]) if b else cfg["mlp"]
        calibration = None
        if name == "A_stage":
            cutoff = None
        else:
            folds = cfg["tuning"]["relu_mlp"]["cv_folds"]
            # Decision cutoff chosen on development data only (out-of-fold), never on the test set.
            dev_proba = app_out_of_fold(app_settings, Xa[dev], y[dev], app_cols, folds, seed)
            cutoff = best_cutoff(y[dev], dev_proba)[0]
            calibration = fit_calibration(y[dev], dev_proba)
        app_pre, exported = fit_app_model(n_classes, app_settings, Xa[dev], y[dev], app_cols, seed)
        proba_test = exported.predict_proba(app_pre.transform(Xa[test]))
        app_row = (multiclass_metrics(y[test], proba_test) if cutoff is None
                   else test_metrics(y[test], proba_test[:, 1], cutoff))
        if calibration:
            app_row["brier"] = brier_score_loss(y[test], calibrated(calibration, proba_test[:, 1]))
            # The website shows the cutoff on the calibrated scale; keep both on the performance page.
            app_row["cutoff_calibrated"] = float(calibrated(calibration, np.array(cutoff)))
        rows.append({"model": "relu_mlp", "version": "app", "cutoff": cutoff if cutoff is not None else 0.5,
                     **{k: v for k, v in app_row.items() if k not in ("cutoff", "rule")}})
        models_out[name] = {
            "classes": class_names,
            "cutoff": cutoff,
            "calibration": calibration,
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
              f"F1 {app_row['f1']:.3f}" + (f", cutoff {cutoff:.3f}" if cutoff is not None else "")
              + (f", calibrated Brier {app_row['brier']:.3f}" if calibration else ""))

    metrics_out["cohort"] = {"description": cfg.get("dataset_description", cfg["report"]["title"]),
                             "patients": int(len(timeline))}
    OUT.mkdir(parents=True, exist_ok=True)
    MODEL_OUT.mkdir(parents=True, exist_ok=True)
    (MODEL_OUT / "models.json").write_text(json.dumps(models_out, separators=(",", ":")), encoding="utf-8")
    (MODEL_OUT / "fixtures.json").write_text(json.dumps(fixtures_out, separators=(",", ":")), encoding="utf-8")
    (OUT / "metrics.json").write_text(json.dumps(metrics_out, indent=1), encoding="utf-8")

    FIGURES_OUT.mkdir(parents=True, exist_ok=True)
    for png in (PROJECT_ROOT / cfg["reports_dir"] / "figures").glob("*.png"):
        shutil.copy(png, FIGURES_OUT / png.name)
    print(f"Written to {MODEL_OUT}, {OUT} and {FIGURES_OUT}")


if __name__ == "__main__":
    main()
