"""Tune XGBoost and the ReLU network for F1, then score the tuned models once on the test set.

Usage (from the FYP folder):
    python -m src.tune --config configs/synthetic_40k.yaml
    python -m src.tune --config configs/synthetic_40k.yaml --quick   # 2 trials each, to check it runs

How it avoids fooling itself:
  - The test set is the same 20% that src.run holds out. It is split off first and
    used exactly once, at the very end.
  - Every tuning trial is scored by cross-validation on the other 80% only.
  - The decision cutoff (the probability above which a patient counts as positive)
    is chosen from out-of-fold predictions on that 80%, never from the test set.
"""
import argparse
import json
import time
import warnings

import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

from .config import PROJECT_ROOT, load_config
from .features import build_features
from .ingest import load_all
from .labels import build_egfr, build_timeline
from .models import ReluMLPClassifier, XGBoostBaseline
from .preprocess import make_preprocessor
from .run import TASKS


# ---------------------------------------------------------------------------
# Models built from a set of tuned settings
# ---------------------------------------------------------------------------

class TunedXGBoost:
    def __init__(self, params, seed):
        params = dict(params)
        self.weighting = params.pop("class_weighting")
        self.model = XGBClassifier(**params, tree_method="hist", random_state=seed, n_jobs=-1)

    def fit(self, X, y):
        weights = compute_sample_weight("balanced", y) if self.weighting else None
        self.model.fit(X, y, sample_weight=weights)
        return self

    def predict_proba(self, X):
        return self.model.predict_proba(X)


def suggest_xgboost(trial):
    return {
        "n_estimators": trial.suggest_int("n_estimators", 100, 1500, log=True),
        "max_depth": trial.suggest_int("max_depth", 2, 10),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
        "subsample": trial.suggest_float("subsample", 0.5, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.3, 1.0),
        "min_child_weight": trial.suggest_float("min_child_weight", 1, 20, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 10, log=True),
        "reg_alpha": trial.suggest_float("reg_alpha", 1e-3, 10, log=True),
        "class_weighting": trial.suggest_categorical("class_weighting", [True, False]),
    }


def suggest_relu(trial):
    n_layers = trial.suggest_int("n_layers", 1, 3)
    first = trial.suggest_categorical("first_layer", [32, 64, 128, 256])
    return {
        # Each further layer is half the size of the one before.
        "hidden": [max(first // 2**i, 8) for i in range(n_layers)],
        "dropout": trial.suggest_float("dropout", 0.0, 0.5),
        "lr": trial.suggest_float("lr", 1e-4, 1e-2, log=True),
        "weight_decay": trial.suggest_float("weight_decay", 1e-6, 1e-2, log=True),
        "batch_size": trial.suggest_categorical("batch_size", [64, 128, 256]),
        "class_weighting": trial.suggest_categorical("class_weighting", [True, False]),
    }


def relu_settings(params, base_cfg):
    """Full training settings for the ReLU network: tuned values on top of the defaults."""
    if "hidden" not in params:  # rebuilt from the values Optuna stored
        params = {**params, "hidden": [max(params["first_layer"] // 2**i, 8) for i in range(params["n_layers"])]}
    keep = ["hidden", "dropout", "lr", "weight_decay", "batch_size", "class_weighting"]
    return {**base_cfg, **{k: params[k] for k in keep}}


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def out_of_fold(make_model, X, y, n_folds, seed):
    """Probability of the positive class for every patient, each from a model that never saw them."""
    proba = np.zeros(len(y))
    for k, (tr, va) in enumerate(StratifiedKFold(n_folds, shuffle=True, random_state=seed).split(X, y)):
        pre = make_preprocessor().fit(X[tr])
        model = make_model(seed + k).fit(pre.transform(X[tr]), y[tr])
        proba[va] = model.predict_proba(pre.transform(X[va]))[:, 1]
    return proba


def best_cutoff(y, proba):
    """The probability cutoff that gives the highest F1, and that F1."""
    precision, recall, cutoffs = precision_recall_curve(y, proba)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    i = int(np.argmax(f1[:-1]))
    return float(cutoffs[i]), float(f1[i])


def test_metrics(y, proba, cutoff):
    pred = (proba >= cutoff).astype(int)
    return {
        "cutoff": cutoff,
        "f1": f1_score(y, pred, zero_division=0),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred, zero_division=0),
        "specificity": recall_score(y, pred, pos_label=0, zero_division=0),
        "accuracy": accuracy_score(y, pred),
        "roc_auc": roc_auc_score(y, proba),
        "pr_auc": average_precision_score(y, proba),
    }


def fit_and_predict(make_model, X_dev, y_dev, X_test):
    pre = make_preprocessor().fit(X_dev)
    model = make_model().fit(pre.transform(X_dev), y_dev)
    return model.predict_proba(pre.transform(X_test))[:, 1]


# ---------------------------------------------------------------------------
# One task
# ---------------------------------------------------------------------------

def tune_task(name, features, y, cfg, quick):
    seed = cfg["seed"]
    tcfg = cfg["tuning"]
    # The same split as src.run, so the test patients are identical.
    dev_idx, test_idx = train_test_split(np.arange(len(y)), test_size=cfg["test_fraction"], stratify=y,
                                         random_state=seed)
    X = features.to_numpy(dtype=float)
    X_dev, y_dev, X_test, y_test = X[dev_idx], y[dev_idx], X[test_idx], y[test_idx]
    print(f"\n=== {name}: {len(dev_idx)} development patients, {len(test_idx)} test patients, "
          f"{y.mean():.1%} positive")

    makers = {
        "xgboost": (suggest_xgboost, lambda p: (lambda s: TunedXGBoost(p, s))),
        "relu_mlp": (suggest_relu, lambda p: (lambda s: ReluMLPClassifier(2, relu_settings(p, cfg["mlp"]), s))),
    }
    defaults = {
        "xgboost": lambda s: XGBoostBaseline(2, cfg["xgboost"], s),
        "relu_mlp": lambda s: ReluMLPClassifier(2, cfg["mlp"], s),
    }

    rows, best = [], {}
    for model_name, (suggest, build) in makers.items():
        mcfg = tcfg[model_name]
        n_trials, n_folds = (2, 2) if quick else (mcfg["n_trials"], mcfg["cv_folds"])
        started = time.time()

        def objective(trial):
            proba = out_of_fold(build(suggest(trial)), X_dev, y_dev, n_folds, seed)
            return best_cutoff(y_dev, proba)[1]

        study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
        study.optimize(objective, n_trials=n_trials, timeout=None if quick else mcfg["timeout_minutes"] * 60)
        params = study.best_params
        print(f"  {model_name}: {len(study.trials)} trials in {(time.time() - started) / 60:.1f} min, "
              f"best cross-validated F1 {study.best_value:.3f}")

        # Settle the cutoff with the winning settings, still on development data only.
        cutoff, cv_f1 = best_cutoff(y_dev, out_of_fold(build(params), X_dev, y_dev, n_folds, seed))
        best[model_name] = {"params": params, "cutoff": cutoff, "cross_validated_f1": cv_f1,
                            "trials": len(study.trials)}

        # The test set, used once: untuned at 0.5, untuned with a tuned cutoff, then fully tuned.
        default_dev = out_of_fold(defaults[model_name], X_dev, y_dev, n_folds, seed)
        default_cutoff = best_cutoff(y_dev, default_dev)[0]
        default_test = fit_and_predict(lambda: defaults[model_name](seed), X_dev, y_dev, X_test)
        tuned_test = fit_and_predict(lambda: build(params)(seed), X_dev, y_dev, X_test)
        rows += [
            {"model": model_name, "version": "untuned, cutoff 0.5", **test_metrics(y_test, default_test, 0.5)},
            {"model": model_name, "version": "untuned, tuned cutoff", **test_metrics(y_test, default_test, default_cutoff)},
            {"model": model_name, "version": "tuned settings and cutoff", **test_metrics(y_test, tuned_test, cutoff)},
        ]
    return pd.DataFrame(rows), best, {"dev": len(dev_idx), "test": len(test_idx), "positive_share": float(y.mean())}


def _table(df):
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in row) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Tune models for F1 on the onset and progression tasks.")
    parser.add_argument("--config", default="configs/synthetic_40k.yaml")
    parser.add_argument("--quick", action="store_true", help="2 trials per model, to check the script runs")
    args = parser.parse_args()
    cfg = load_config(args.config)
    cfg["data_root"] = PROJECT_ROOT / cfg["data_root"]
    out_dir = PROJECT_ROOT / cfg["reports_dir"] / "tuning"
    out_dir.mkdir(parents=True, exist_ok=True)
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    warnings.filterwarnings("ignore")

    tables = load_all(cfg)
    egfr = build_egfr(tables["labs"], tables["patients"], cfg)
    timeline = build_timeline(tables, egfr, cfg)

    report = [f"# Tuning report: {cfg['report']['title']}", "",
              "Each model's settings were tuned for F1 by cross-validation on the development patients (80%). "
              "The decision cutoff was chosen on those patients too. The test patients (20%, the same ones as "
              "in the main report) were used once, at the end.", ""]
    all_best = {}
    for name in cfg["tuning"]["tasks"]:
        build_cohort, _, include_creatinine = TASKS[name]
        cohort = build_cohort(timeline, egfr, cfg)
        features = build_features(tables, egfr, cohort, cfg, include_creatinine)
        results, best, sizes = tune_task(name, features, cohort["label"].to_numpy(), cfg, args.quick)
        all_best[name] = best
        print(results.round(3).to_string(index=False))
        report += [f"## Task {name}", "",
                   f"{sizes['dev']} development patients, {sizes['test']} test patients, "
                   f"{sizes['positive_share']:.1%} positive.", "",
                   "Scores on the test patients:", "", _table(results), ""]
        for model_name, b in best.items():
            report += [f"{model_name}: {b['trials']} trials, cross-validated F1 {b['cross_validated_f1']:.3f}, "
                       f"cutoff {b['cutoff']:.3f}.", "", "```", json.dumps(b["params"], indent=2), "```", ""]

    suffix = "_quick" if args.quick else ""
    (out_dir / f"best_params{suffix}.json").write_text(json.dumps(all_best, indent=2), encoding="utf-8")
    (out_dir / f"tuning_report{suffix}.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"\nReport written to {out_dir / f'tuning_report{suffix}.md'}")


if __name__ == "__main__":
    main()
