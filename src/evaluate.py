"""Cross-validated training and metrics for one task."""
import warnings

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from sklearn.model_selection import train_test_split

from .models import make_models
from .preprocess import make_preprocessor, make_splitter

# A model counts as overfitting when its training score beats its validation score by more
# than this, and as underfitting when its training score is within this of the dummy's.
FIT_GAP = 0.15


def binary_metrics(y, proba):
    p = proba[:, 1]
    pred = (p >= 0.5).astype(int)
    both = len(np.unique(y)) == 2  # ranking metrics need both classes in the fold
    return {
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred, pos_label=1, zero_division=0) if (y == 1).any() else np.nan,
        "specificity": recall_score(y, pred, pos_label=0, zero_division=0) if (y == 0).any() else np.nan,
        "f1": f1_score(y, pred, zero_division=0),
        "roc_auc": roc_auc_score(y, p) if both else np.nan,
        "pr_auc": average_precision_score(y, p) if both else np.nan,
        "brier": brier_score_loss(y, p, labels=[0, 1]),
    }


def multiclass_metrics(y, proba):
    """Precision, recall, F1, ROC-AUC and PR-AUC are macro averages: every class counts equally."""
    n_classes = proba.shape[1]
    labels = np.arange(n_classes)
    pred = proba.argmax(axis=1)
    onehot = np.eye(n_classes)[y]
    all_present = len(np.unique(y)) == n_classes
    return {
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred, labels=labels, average="macro", zero_division=0),
        "recall": recall_score(y, pred, labels=labels, average="macro", zero_division=0),
        "f1": f1_score(y, pred, labels=labels, average="macro", zero_division=0),
        "roc_auc": roc_auc_score(y, proba, multi_class="ovr", labels=labels) if all_present else np.nan,
        "pr_auc": np.mean([average_precision_score(onehot[:, k], proba[:, k]) for k in labels])
        if all_present else np.nan,
        "brier": float(np.mean(np.sum((onehot - proba) ** 2, axis=1))),
        "quadratic_kappa": cohen_kappa_score(y, pred, labels=labels, weights="quadratic"),
    }


def _primary(y, proba, n_classes):
    """The headline metric: ROC-AUC for two classes, macro-F1 for more."""
    if n_classes == 2:
        return roc_auc_score(y, proba[:, 1]) if len(np.unique(y)) == 2 else np.nan
    return f1_score(y, proba.argmax(axis=1), labels=np.arange(n_classes), average="macro", zero_division=0)


def _bootstrap_ci(y, proba, n_classes, n_samples, seed):
    """95% interval of the primary metric, resampling patients with replacement."""
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(n_samples):
        idx = rng.integers(0, len(y), len(y))
        values.append(_primary(y[idx], proba[idx], n_classes))
    values = np.array(values, dtype=float)
    if np.isnan(values).all():
        return np.nan, np.nan
    return np.nanpercentile(values, 2.5), np.nanpercentile(values, 97.5)


def chance_score(y, n_classes):
    """Primary score of always predicting the most common class: the level that means 'learned nothing'."""
    if n_classes == 2:
        return 0.5  # ROC-AUC of a constant prediction
    majority = np.bincount(y, minlength=n_classes).argmax()
    return f1_score(y, np.full(len(y), majority), labels=np.arange(n_classes), average="macro", zero_division=0)


def _fit_table(train_mean, val_mean, primary, chance):
    """Training score next to validation score for each model, with a plain-language reading."""
    rows = []
    dummy_train = chance
    for model in train_mean.index:
        row = {"model": model}
        for metric in ["accuracy", "f1", "roc_auc"]:
            row[f"{metric}_train"] = train_mean.loc[model, metric]
            row[f"{metric}_validation"] = val_mean.loc[model, metric]
        gap = train_mean.loc[model, primary] - val_mean.loc[model, primary]
        row[f"{primary}_gap"] = gap
        if model == "majority_dummy":
            row["reading"] = "reference (learns nothing)"
        elif train_mean.loc[model, primary] - dummy_train < FIT_GAP:
            row["reading"] = "underfitting"
        elif gap > FIT_GAP:
            row["reading"] = "overfitting"
        else:
            row["reading"] = "balanced"
        rows.append(row)
    return pd.DataFrame(rows).set_index("model")


def score_final(final, features, y):
    """Score the final models on patients they never saw. One row of metrics per model."""
    X = final["preprocessor"].transform(features[final["columns"]].to_numpy(dtype=float))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rows = [{"model": name, **final["metric_fn"](y, model.predict_proba(X))}
                for name, model in final["models"].items()]
    return pd.DataFrame(rows).set_index("model")


def run_task(features, y, class_names, cfg):
    """Train and score every model with repeated stratified k-fold on one task.

    Returns a dict with a "skipped" reason, or the fold metrics, summary tables and smoke checks.
    """
    n_classes = len(class_names)
    counts = {name: int((y == i).sum()) for i, name in enumerate(class_names)}
    result = {"n": len(y), "class_counts": counts, "n_features": features.shape[1],
              "class_names": class_names, "y": y}

    # With enough patients, set a test set aside first. Nothing below touches it until the very end.
    test = None
    if cfg.get("test_fraction") and min(counts.values()) >= 2:
        dev_idx, test_idx = train_test_split(
            np.arange(len(y)), test_size=cfg["test_fraction"], stratify=y, random_state=cfg["seed"]
        )
        assert not set(features.index[dev_idx]) & set(features.index[test_idx]), "a patient is in both dev and test"
        test = (features.iloc[test_idx], y[test_idx])
        features, y = features.iloc[dev_idx], y[dev_idx]
        result["y"] = y
        result["n_test"] = len(test_idx)

    y_series = pd.Series(y)
    splitter = make_splitter(y_series, cfg)
    if splitter is None:
        result["skipped"] = "a class has fewer than 2 patients, so no train/validation split is possible"
        return result

    X = features.to_numpy(dtype=float)
    ids = features.index.to_numpy()
    n_repeats = cfg["cv"]["n_repeats"]
    n_splits = splitter.get_n_splits() // n_repeats
    metric_fn = binary_metrics if n_classes == 2 else multiclass_metrics

    fold_rows = []
    oof = {}  # model -> out-of-fold probabilities, one layer per repeat
    loss_curves = []  # (training losses, validation losses) of the ReLU network, one pair per fold
    any_nan = False

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # tiny folds trigger many "class not present" warnings
        for fold, (train_idx, val_idx) in enumerate(splitter.split(X, y)):
            assert not set(ids[train_idx]) & set(ids[val_idx]), "a patient is in both train and validation"
            repeat = fold // n_splits

            pre = make_preprocessor().fit(X[train_idx])  # fitted on the training fold only
            X_train, X_val = pre.transform(X[train_idx]), pre.transform(X[val_idx])

            for name, model in make_models(n_classes, cfg, cfg["seed"] + fold).items():
                model.fit(X_train, y[train_idx])
                proba = model.predict_proba(X_val)
                any_nan |= bool(np.isnan(proba).any())
                oof.setdefault(name, np.full((n_repeats, len(y), n_classes), np.nan))[repeat, val_idx] = proba
                fold_rows.append({"model": name, "fold": fold, "split": "validation",
                                  **metric_fn(y[val_idx], proba)})
                # Scoring the patients the model was trained on shows how much it memorized.
                fold_rows.append({"model": name, "fold": fold, "split": "train",
                                  **metric_fn(y[train_idx], model.predict_proba(X_train))})
                if name == "relu_mlp":
                    any_nan |= bool(np.isnan(model.train_losses).any())
                    loss_curves.append((model.train_losses, model.val_losses))

    folds = pd.DataFrame(fold_rows)
    metric_cols = [c for c in folds.columns if c not in ("model", "fold", "split")]
    order = list(oof)
    val_folds = folds[folds["split"] == "validation"]
    train_folds = folds[folds["split"] == "train"]
    primary_name = "roc_auc" if n_classes == 2 else "f1"
    result["n_splits"] = n_splits
    result["n_repeats"] = n_repeats
    result["folds"] = folds
    result["mean"] = val_folds.groupby("model")[metric_cols].mean().loc[order]
    result["std"] = val_folds.groupby("model")[metric_cols].std().loc[order]
    result["primary_metric"] = primary_name
    result["fit"] = _fit_table(train_folds.groupby("model")[metric_cols].mean().loc[order],
                               result["mean"], primary_name, chance_score(y, n_classes))

    result["loss_curves"] = loss_curves
    with_val = [(t, v) for t, v in loss_curves if v]
    result["loss_summary"] = {
        "folds with a validation split": f"{len(with_val)} of {len(loss_curves)}",
        "mean epochs trained": float(np.mean([len(t) for t, _ in loss_curves])),
        "mean training loss, first epoch": float(np.mean([t[0] for t, _ in loss_curves])),
        "mean training loss, last epoch": float(np.mean([t[-1] for t, _ in loss_curves])),
        "mean validation loss, first epoch": float(np.mean([v[0] for _, v in with_val])) if with_val else np.nan,
        "mean validation loss, best epoch": float(np.mean([min(v) for _, v in with_val])) if with_val else np.nan,
        "mean validation loss, last epoch": float(np.mean([v[-1] for _, v in with_val])) if with_val else np.nan,
    }

    # Each patient is predicted once per repeat; average those for the pooled analyses.
    pooled = {name: np.nanmean(layers, axis=0) for name, layers in oof.items()}
    result["pooled_proba"] = pooled
    result["pooled"] = pd.DataFrame(
        [
            {
                "model": name,
                primary_name: _primary(y, proba, n_classes),
                **dict(zip(["ci_low", "ci_high"],
                           _bootstrap_ci(y, proba, n_classes, cfg["cv"]["bootstrap_samples"], cfg["seed"]))),
            }
            for name, proba in pooled.items()
        ]
    ).set_index("model")

    groups = {
        "female": features["female"].to_numpy() == 1,
        "male": features["female"].to_numpy() == 0,
        "age < 65": features["age"].to_numpy() < 65,
        "age >= 65": features["age"].to_numpy() >= 65,
    }
    result["subgroups"] = pd.DataFrame(
        [
            {"group": g, "n": int(mask.sum()),
             **{name: _primary(y[mask], proba[mask], n_classes) if mask.any() else np.nan
                for name, proba in pooled.items()}}
            for g, mask in groups.items()
        ]
    ).set_index("group")

    labels = np.arange(n_classes)
    result["confusion"] = {
        name: pd.DataFrame(
            # Two classes use the same 0.5 threshold as the metrics, so a tie counts as positive.
            confusion_matrix(y, (proba[:, 1] >= 0.5).astype(int) if n_classes == 2 else proba.argmax(axis=1),
                             labels=labels),
            index=pd.Index(class_names, name="true \\ predicted"), columns=class_names,
        )
        for name, proba in pooled.items()
    }

    result["checks"] = {
        "ReLU network training loss fell in every fold": bool(all(min(t) < t[0] for t, _ in loss_curves)),
        "No NaN in losses or predictions": not any_nan,
        "No patient in both train and validation": True,  # asserted in every fold above
    }

    # Final models: trained once on every patient that is not in the test set.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pre = make_preprocessor().fit(X)
        final_models = make_models(n_classes, cfg, cfg["seed"])
        for model in final_models.values():
            model.fit(pre.transform(X), y)
    result["final"] = {"preprocessor": pre, "models": final_models,
                       "columns": list(features.columns), "metric_fn": metric_fn}
    if test is not None:
        result["test"] = score_final(result["final"], *test)
        result["checks"]["No patient in both the training data and the test set"] = True  # asserted above
    return result
