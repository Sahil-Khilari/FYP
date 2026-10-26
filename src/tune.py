"""Tune XGBoost and the ReLU network for F1, then score the tuned models once on the test set.

Usage (from the FYP folder):
    python -m src.tune --config configs/full.yaml
    python -m src.tune --config configs/full.yaml --quick   # 2 trials each, to check it runs

What is tuned:
  - Model settings, searched with Optuna (TPE). For the ReLU network this includes the number
    of hidden layers (1-4), their width (up to 512 units) and shape, dropout, learning rate,
    weight decay, batch size and class weighting.
  - The decision rule. Two classes: the probability cutoff. Three classes (stage): a weight per
    class applied to the predicted probabilities before choosing the most likely class.

How it avoids fooling itself:
  - The test set is the same 20% that src.run holds out. It is split off first and
    used exactly once, at the very end.
  - Every tuning trial is scored by cross-validation on the other 80% only.
  - The decision rule is chosen from out-of-fold predictions on that 80%, never from the test set.
"""
import argparse
import itertools
import json
import pathlib
import time
import warnings

import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    cohen_kappa_score,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

from .checkpoints import save_models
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
    def __init__(self, params, seed, device="cpu"):
        params = dict(params)
        self.weighting = params.pop("class_weighting")
        # On the GPU the CPU only feeds data, so two CPU threads are enough.
        self.model = XGBClassifier(**params, tree_method="hist", random_state=seed, device=device,
                                   n_jobs=2 if device == "cuda" else -1)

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


def hidden_layers(n_layers, first, shape):
    """Layer widths: 'taper' halves each further layer, 'constant' keeps the width."""
    if shape == "constant":
        return [first] * n_layers
    return [max(first // 2**i, 8) for i in range(n_layers)]


def suggest_relu(trial):
    n_layers = trial.suggest_int("n_layers", 1, 4)
    first = trial.suggest_categorical("first_layer", [64, 128, 256, 512])
    shape = trial.suggest_categorical("shape", ["taper", "constant"])
    return {
        "hidden": hidden_layers(n_layers, first, shape),
        "dropout": trial.suggest_float("dropout", 0.0, 0.5),
        "lr": trial.suggest_float("lr", 1e-4, 1e-2, log=True),
        "weight_decay": trial.suggest_float("weight_decay", 1e-6, 1e-2, log=True),
        "batch_size": trial.suggest_categorical("batch_size", [64, 128, 256, 512]),
        "class_weighting": trial.suggest_categorical("class_weighting", [True, False]),
    }


def relu_settings(params, base_cfg):
    """Full training settings for the ReLU network: tuned values on top of the defaults."""
    if "hidden" not in params:  # rebuilt from the values Optuna stored
        params = {**params, "hidden": hidden_layers(params["n_layers"], params["first_layer"],
                                                    params.get("shape", "taper"))}
    keep = ["hidden", "dropout", "lr", "weight_decay", "batch_size", "class_weighting"]
    return {**base_cfg, **{k: params[k] for k in keep}}


# ---------------------------------------------------------------------------
# Decision rules and scoring
# ---------------------------------------------------------------------------

def out_of_fold(make_model, X, y, n_folds, seed):
    """Class probabilities for every patient, each from a model that never saw them.

    Two classes: the probability of the positive class (1-D). More classes: the full matrix.
    """
    n_classes = len(np.unique(y))
    proba = np.zeros((len(y), n_classes))
    for k, (tr, va) in enumerate(StratifiedKFold(n_folds, shuffle=True, random_state=seed).split(X, y)):
        pre = make_preprocessor().fit(X[tr])
        model = make_model(seed + k).fit(pre.transform(X[tr]), y[tr])
        proba[va] = model.predict_proba(pre.transform(X[va]))
    return proba[:, 1] if n_classes == 2 else proba


def best_cutoff(y, proba):
    """The probability cutoff that gives the highest F1, and that F1."""
    precision, recall, cutoffs = precision_recall_curve(y, proba)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    i = int(np.argmax(f1[:-1]))
    return float(cutoffs[i]), float(f1[i])


def best_class_weights(y, proba):
    """Per-class weights on the probabilities that give the highest macro F1, and that F1."""
    grid = np.round(np.linspace(0.5, 2.0, 16), 3)
    best_w, best_f1 = np.ones(proba.shape[1]), -1.0
    labels = np.arange(proba.shape[1])
    for rest in itertools.product(grid, repeat=proba.shape[1] - 1):
        w = np.array((1.0, *rest))
        f1 = f1_score(y, (proba * w).argmax(axis=1), labels=labels, average="macro", zero_division=0)
        if f1 > best_f1:
            best_w, best_f1 = w, f1
    return best_w, float(best_f1)


def best_rule(y, proba):
    """Decision rule chosen on development data: a cutoff (two classes) or class weights (more)."""
    return best_cutoff(y, proba) if proba.ndim == 1 else best_class_weights(y, proba)


def test_metrics(y, proba, rule):
    if proba.ndim == 1:
        pred = (proba >= rule).astype(int)
        return {
            "rule": f"cutoff {rule:.3f}",
            "accuracy": accuracy_score(y, pred),
            "precision": precision_score(y, pred, zero_division=0),
            "recall": recall_score(y, pred, zero_division=0),
            "specificity": recall_score(y, pred, pos_label=0, zero_division=0),
            "f1": f1_score(y, pred, zero_division=0),
            "roc_auc": roc_auc_score(y, proba),
            "pr_auc": average_precision_score(y, proba),
        }
    labels = np.arange(proba.shape[1])
    pred = (proba * rule).argmax(axis=1)
    onehot = np.eye(proba.shape[1])[y]
    return {
        "rule": "weights " + "/".join(f"{w:g}" for w in rule),
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred, labels=labels, average="macro", zero_division=0),
        "recall": recall_score(y, pred, labels=labels, average="macro", zero_division=0),
        "f1": f1_score(y, pred, labels=labels, average="macro", zero_division=0),
        "roc_auc": roc_auc_score(y, proba, multi_class="ovr", labels=labels),
        "pr_auc": float(np.mean([average_precision_score(onehot[:, k], proba[:, k]) for k in labels])),
        "quadratic_kappa": cohen_kappa_score(y, pred, labels=labels, weights="quadratic"),
    }


def fit_and_predict(make_model, X_dev, y_dev, X_test):
    """Test-set probabilities (as in out_of_fold), plus the fitted preprocessor and model."""
    pre = make_preprocessor().fit(X_dev)
    model = make_model().fit(pre.transform(X_dev), y_dev)
    proba = model.predict_proba(pre.transform(X_test))
    return (proba[:, 1] if proba.shape[1] == 2 else proba), pre, model


# ---------------------------------------------------------------------------
# One task
# ---------------------------------------------------------------------------

def tune_task(name, features, y, class_names, cfg, quick):
    seed = cfg["seed"]
    tcfg = cfg["tuning"]
    n_classes = len(class_names)
    neutral = 0.5 if n_classes == 2 else np.ones(n_classes)  # untuned decision rule
    # The same split as src.run, so the test patients are identical.
    dev_idx, test_idx = train_test_split(np.arange(len(y)), test_size=cfg["test_fraction"], stratify=y,
                                         random_state=seed)
    X = features.to_numpy(dtype=float)
    X_dev, y_dev, X_test, y_test = X[dev_idx], y[dev_idx], X[test_idx], y[test_idx]
    print(f"\n=== {name}: {len(dev_idx)} development patients, {len(test_idx)} test patients, "
          f"classes {np.bincount(y).tolist()}", flush=True)

    makers = {
        "xgboost": (suggest_xgboost, lambda p: (lambda s: TunedXGBoost(p, s, cfg["xgboost"].get("device", "cpu")))),
        "relu_mlp": (suggest_relu, lambda p: (lambda s: ReluMLPClassifier(n_classes, relu_settings(p, cfg["mlp"]), s))),
    }
    defaults = {
        "xgboost": lambda s: XGBoostBaseline(n_classes, cfg["xgboost"], s),
        "relu_mlp": lambda s: ReluMLPClassifier(n_classes, cfg["mlp"], s),
    }

    rows, best = [], {}
    for model_name, (suggest, build) in makers.items():
        mcfg = tcfg[model_name]
        n_trials, n_folds = (2, 2) if quick else (mcfg["n_trials"], mcfg["cv_folds"])
        started = time.time()

        def objective(trial):
            proba = out_of_fold(build(suggest(trial)), X_dev, y_dev, n_folds, seed)
            return best_rule(y_dev, proba)[1]

        def progress(study, trial):
            print(f"    {model_name} trial {trial.number + 1}: F1 {trial.value:.3f} "
                  f"(best {study.best_value:.3f}, {(time.time() - started) / 60:.1f} min)", flush=True)

        study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
        study.optimize(objective, n_trials=n_trials, timeout=None if quick else mcfg["timeout_minutes"] * 60,
                       callbacks=[progress])
        params = study.best_params
        print(f"  {model_name}: {len(study.trials)} trials in {(time.time() - started) / 60:.1f} min, "
              f"best cross-validated F1 {study.best_value:.3f}", flush=True)

        # Settle the decision rule with the winning settings, still on development data only.
        rule, cv_f1 = best_rule(y_dev, out_of_fold(build(params), X_dev, y_dev, n_folds, seed))
        best[model_name] = {"params": params, "rule": np.asarray(rule).tolist(), "cross_validated_f1": cv_f1,
                            "trials": len(study.trials)}

        # The test set, used once: untuned, untuned with a tuned decision rule, then fully tuned.
        default_rule = best_rule(y_dev, out_of_fold(defaults[model_name], X_dev, y_dev, n_folds, seed))[0]
        default_test = fit_and_predict(lambda: defaults[model_name](seed), X_dev, y_dev, X_test)[0]
        tuned_test, tuned_pre, tuned_model = fit_and_predict(lambda: build(params)(seed), X_dev, y_dev, X_test)
        save_models({model_name: tuned_model}, tuned_pre, list(features.columns), class_names,
                    cfg["_models_dir"], f"{name}_tuned")
        rows += [
            {"model": model_name, "version": "untuned", **test_metrics(y_test, default_test, neutral)},
            {"model": model_name, "version": "untuned, tuned decision rule", **test_metrics(y_test, default_test, default_rule)},
            {"model": model_name, "version": "tuned settings and decision rule", **test_metrics(y_test, tuned_test, rule)},
        ]
    return pd.DataFrame(rows), best, {"dev": len(dev_idx), "test": len(test_idx),
                                      "class_counts": np.bincount(y).tolist()}


def limit_cpu_when_gpu(cfg):
    """When training runs on the GPU, keep PyTorch's CPU threads to a minimum."""
    if cfg.get("mlp", {}).get("device") == "cuda":
        import torch
        torch.set_num_threads(2)
        print(f"GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'not available, using CPU'}", flush=True)


def _table(df):
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in row) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Tune models for F1 and score them once on the test set.")
    parser.add_argument("--config", default="configs/full.yaml")
    parser.add_argument("--quick", action="store_true", help="2 trials per model, to check the script runs")
    args = parser.parse_args()
    cfg = load_config(args.config)
    cfg["data_root"] = PROJECT_ROOT / cfg["data_root"]
    out_dir = PROJECT_ROOT / cfg["reports_dir"] / "tuning"
    cfg["_models_dir"] = PROJECT_ROOT / "models" / pathlib.Path(args.config).stem / "tuned"
    out_dir.mkdir(parents=True, exist_ok=True)
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    warnings.filterwarnings("ignore")
    limit_cpu_when_gpu(cfg)

    tables = load_all(cfg)
    egfr = build_egfr(tables["labs"], tables["patients"], cfg)
    timeline = build_timeline(tables, egfr, cfg)

    report = [f"# Tuning report: {cfg['report']['title']}", "",
              "Each model's settings were tuned for F1 by cross-validation on the development patients (80%). "
              "The decision rule (probability cutoff, or class weights for the three-class stage task) was chosen "
              "on those patients too. The test patients (20%, the same ones as in the main report) were used once, "
              "at the end. For the stage task, precision, recall, F1, ROC-AUC and PR-AUC are macro averages.", ""]
    all_best = {}
    for name in cfg["tuning"]["tasks"]:
        build_cohort, class_names, include_creatinine = TASKS[name]
        cohort = build_cohort(timeline, egfr, cfg)
        features = build_features(tables, egfr, cohort, cfg, include_creatinine)
        results, best, sizes = tune_task(name, features, cohort["label"].to_numpy(), class_names, cfg, args.quick)
        all_best[name] = best
        print(results.round(3).to_string(index=False), flush=True)
        report += [f"## Task {name}", "",
                   f"{sizes['dev']} development patients, {sizes['test']} test patients, class counts "
                   f"{sizes['class_counts']}.", "", "Scores on the test patients:", "", _table(results), ""]
        for model_name, b in best.items():
            report += [f"{model_name}: {b['trials']} trials, cross-validated F1 {b['cross_validated_f1']:.3f}, "
                       f"decision rule {b['rule']}.", "", "```", json.dumps(b["params"], indent=2), "```", ""]
        # Written after every task, so finished results survive an interruption.
        suffix = "_quick" if args.quick else ""
        (out_dir / f"best_params{suffix}.json").write_text(json.dumps(all_best, indent=2), encoding="utf-8")
        (out_dir / f"tuning_report{suffix}.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"\nReport written to {out_dir}")


if __name__ == "__main__":
    main()
