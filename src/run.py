"""Run the whole pipeline: raw files -> cohorts -> features -> models -> report.

Usage (from the FYP folder):
    python -m src.run --config configs/demo.yaml
"""
import argparse
from pathlib import Path
import pandas as pd

from . import cohort as cohorts
from .checkpoints import save_models
from .config import PROJECT_ROOT, load_config
from .evaluate import FIT_GAP, run_task, score_final
from .features import build_features
from .ingest import load_all
from .labels import build_egfr, build_timeline
from .plots import plot_calibration, plot_confusion_matrices, plot_loss_curves

TASKS = {
    # name: (cohort builder, class names, creatinine and eGFR allowed as inputs?)
    "A_stage": (cohorts.stage_cohort, cohorts.STAGE_CLASSES, False),
    "B_onset": (cohorts.onset_cohort, ["no CKD", "develops CKD"], True),
    "C_progression": (cohorts.progression_cohort, ["stable", "progressed"], True),
}

INDEX = [
    ("Training loss, validation loss", "each task, section 4"),
    ("Accuracy, precision, recall (sensitivity), F1-score, ROC-AUC, PR-AUC", "each task, section 2"),
    ("Overfitting vs. underfitting", "each task, section 3"),
    ("Confusion matrix", "each task, section 5"),
    ("Class imbalance", "each task, section 1"),
    ("Model calibration", "each task, section 6"),
    ("Data leakage", "\"Data leakage\" below, plus section 8 of each task"),
    ("Generalization on unseen test data",
     "\"Generalization on unseen test data\" below, and section 9 of each task when a test set exists"),
]

LEAKAGE_TEXT = """Leakage means the model gets to see something that gives away the answer, so its scores look better than they really are. The pipeline guards against four kinds:

| Kind of leakage | How the code prevents it | Verified how |
|---|---|---|
| The same patient in training and validation | Each row of the feature table is one patient, and folds are split by row | Checked automatically in every fold (section 8 of each task) |
| Information from the future | `_before_cutoff` in `src/features.py` drops every lab, diagnosis, prescription and admission dated after the patient's prediction time | By design, not tested automatically |
| The label hidden inside an input | The stage label is computed from creatinine, so creatinine and eGFR columns are left out for that task | Checked automatically (section 8 of the stage task) |
| Validation data shaping the preprocessing | The imputer and scaler are fitted on the training fold only, then applied to the validation fold (`run_task` in `src/evaluate.py`) | By design, not tested automatically |

One known gap: diagnosis codes used as comorbidity flags are final only at discharge. The code treats them as known at the discharge time, which is correct for the cutoffs used here."""

TEST_SET_TEXT = """A test set was set aside before any training: {share:.0%} of each task's patients, chosen at random with the class mix kept the same. Cross-validation, early stopping and preprocessing only ever saw the other {rest:.0%}. The final models were then trained once on that {rest:.0%} and scored once on the test patients. Those scores are in section 9 of each task.

**What these test scores do and do not show.** The test patients are synthetic, made by the same generator as the training patients, and both sets draw on the same 100 real templates. So the test scores show that a model learned the generator's rules and did not just memorize its training patients. They do not show that it works on real patients."""

REAL_EVAL_TEXT = """Section 9 also scores the same final models on the real demo patients. This is the closest thing to a real-world check that the available data allows, but it is not independent: the generator was calibrated on those same patients, and the real groups are tiny."""

GENERALIZATION_TEXT = """**There is no held-out test set in this demo.** With 31 and 12 patients, setting some aside would leave too few to train on.

The closest thing available is the validation score from cross-validation: each patient is predicted by a model that never saw that patient during training. That is an estimate of generalization, but a weak one here, because the folds are tiny and all patients come from the same 100-patient sample.

A real test needs the full dataset: set aside a group of patients before any tuning, and score the final model on them once (plan.md, section 12.3)."""


def _table(df, digits=3):
    """A DataFrame as a markdown table."""
    df = df.reset_index()
    lines = ["| " + " | ".join(str(c) for c in df.columns) + " |", "|" + "---|" * len(df.columns)]
    for row in df.itertuples(index=False):
        cells = [f"{v:.{digits}f}" if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _mean_std_table(mean, std):
    combined = mean.copy().astype(object)
    for col in mean.columns:
        combined[col] = [f"{m:.3f} ± {s:.3f}" for m, s in zip(mean[col], std[col])]
    return _table(combined)


def _imbalance_section(res, multiclass):
    counts = res["class_counts"]
    table = pd.DataFrame(
        [{"class": k, "patients": v, "share": f"{100 * v / res['n']:.0f}%"} for k, v in counts.items()]
    ).set_index("class")
    smallest = max(min(counts.values()), 1)
    handling = (
        "Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, "
        "and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted."
    )
    return [
        "### 1. Class imbalance", "",
        _table(table), "",
        f"Largest class is {max(counts.values()) / smallest:.1f} times the smallest. {handling}",
    ]


def _task_sections(name, res, figures_dir):
    multiclass = len(res["class_names"]) > 2
    out = _imbalance_section(res, multiclass)
    if "skipped" in res:
        return out + ["", f"**No model was trained:** {res['skipped']}. Sections 2 to 8 do not exist for this task."]
    primary = res["primary_metric"]

    averaging = (
        " Precision, recall, F1, ROC-AUC and PR-AUC are macro averages over the three classes."
        if multiclass else " Recall is the same thing as sensitivity."
    )
    out += [
        "", "### 2. Metrics on validation folds", "",
        f"{res['n_splits']} folds x {res['n_repeats']} repeats, split by patient. "
        f"Mean ± standard deviation across folds.{averaging} For Brier, lower is better.", "",
        _mean_std_table(res["mean"], res["std"]),
        "", "### 3. Overfitting vs. underfitting", "",
        "Each model is scored on the patients it trained on and on the held-out patients. "
        f"Reading: **overfitting** when the training {primary} beats validation by more than {FIT_GAP}; "
        f"**underfitting** when the training {primary} is within {FIT_GAP} of always predicting the most common class; "
        "otherwise **balanced**.", "",
        _table(res["fit"]), "",
        "The reading is a mechanical rule. A perfect training score next to a much lower validation score "
        "means the model memorized the training patients, whatever the label says.",
    ]

    loss_png = f"{name}_loss.png"
    plot_loss_curves(res["loss_curves"], f"ReLU network loss per fold: {name}", figures_dir / loss_png)
    summary = pd.DataFrame(list(res["loss_summary"].items()), columns=["measure", "value"]).set_index("measure")
    out += [
        "", "### 4. Training loss and validation loss (ReLU network)", "",
        "Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the "
        "training fold that is held out for early stopping.", "",
        f"![Loss curves](figures/{loss_png})", "",
        _table(summary),
    ]
    if not any(val for _, val in res["loss_curves"]):
        out += ["", "**No validation loss exists for this task.** The training folds are too small to hold "
                    "patients out for early stopping, so the network trains for a fixed number of epochs."]

    cm_png = f"{name}_confusion.png"
    plot_confusion_matrices(res["confusion"], f"Confusion matrices: {name}", figures_dir / cm_png)
    out += [
        "", "### 5. Confusion matrices", "",
        "Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. "
        "Rows are the true class, columns the predicted class.", "",
        f"![Confusion matrices](figures/{cm_png})",
    ]
    for model, table in res["confusion"].items():
        out += ["", f"{model}:", "", _table(table)]

    cal_png = f"{name}_calibration.png"
    plot_calibration(res["pooled_proba"], res["y"], f"Calibration: {name}", figures_dir / cal_png)
    out += [
        "", "### 6. Model calibration", "",
        "A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. "
        "The Brier score in section 2 measures the same thing as one number.", "",
        f"![Calibration](figures/{cal_png})",
        "", f"### 7. Pooled {primary}, confidence interval and subgroups", "",
        f"Out-of-fold {primary} over all patients, with a 95% bootstrap interval:", "",
        _table(res["pooled"]), "",
        f"By subgroup (`nan` means it cannot be computed for that group):", "",
        _table(res["subgroups"]),
        "", "### 8. Checks", "",
    ]
    out += [f"- {check}: {'PASS' if ok else 'FAIL'}" for check, ok in res["checks"].items()]

    if "test" in res or "real" in res:
        out += ["", "### 9. Generalization on unseen patients", ""]
    if "test" in res:
        out += [f"Final models scored once on the {res['n_test']} held-out synthetic test patients:", "",
                _table(res["test"])]
    if "real" in res:
        real_counts = ", ".join(f"{k}: {v}" for k, v in res["real_counts"].items())
        out += ["", f"The same final models scored on the real demo patients ({real_counts}). "
                    "`nan` means the metric cannot be computed for a group this small:", "",
                _table(res["real"])]
    return out


def write_report(path, cfg, overview, results, figures_dir):
    generalization = GENERALIZATION_TEXT
    if cfg.get("test_fraction"):
        generalization = TEST_SET_TEXT.format(share=cfg["test_fraction"], rest=1 - cfg["test_fraction"])
        if cfg.get("real_eval_root"):
            generalization += "\n\n" + REAL_EVAL_TEXT
    out = [
        f"# {cfg['report']['title']}", "",
        f"**{cfg['report']['note']}**", "",
        "## Where to find each item", "",
        _table(pd.DataFrame(INDEX, columns=["item", "where"]).set_index("item")), "",
        "## Cohort overview", "",
        _table(pd.DataFrame(overview, columns=["measure", "patients"]).set_index("measure")), "",
        "## Data leakage", "", LEAKAGE_TEXT, "",
        "## Generalization on unseen test data", "", generalization,
    ]
    for name, res in results.items():
        held_out = f" ({res['n_test']} of them held out as the test set)" if "n_test" in res else ""
        out += ["", f"## Task {name}", "", f"{res['n']} patients{held_out}, {res['n_features']} input features.", ""]
        out += _task_sections(name, res, figures_dir)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/demo.yaml")
    args = parser.parse_args()

    cfg = load_config(args.config)
    cfg["data_root"] = PROJECT_ROOT / cfg["data_root"]
    processed_dir = PROJECT_ROOT / cfg["processed_dir"]
    reports_dir = PROJECT_ROOT / cfg["reports_dir"]
    figures_dir = reports_dir / "figures"
    models_dir = PROJECT_ROOT / "models" / Path(args.config).stem
    processed_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    if cfg["mlp"].get("device") == "cuda":
        import torch
        torch.set_num_threads(2)  # the GPU does the training; keep the CPU load low

    tables = load_all(cfg)
    egfr = build_egfr(tables["labs"], tables["patients"], cfg)
    timeline = build_timeline(tables, egfr, cfg)

    overview = [
        ("All patients", len(timeline)),
        ("CKD by lab rule", int(timeline["lab_ckd_time"].notna().sum())),
        ("CKD by diagnosis code", int(timeline["code_ckd_time"].notna().sum())),
        ("CKD by both", int((timeline["lab_ckd_time"].notna() & timeline["code_ckd_time"].notna()).sum())),
        ("CKD by either (label used)", int(timeline["ckd_time"].notna().sum())),
        ("End-stage / dialysis code", int(timeline["esrd_time"].notna().sum())),
    ]
    for measure, n in overview:
        print(f"{measure}: {n}")

    real = None  # real patients to score the final models on, when the config names a folder
    if cfg.get("real_eval_root"):
        real_cfg = {**cfg, "data_root": PROJECT_ROOT / cfg["real_eval_root"]}
        real_tables = load_all(real_cfg)
        real_egfr = build_egfr(real_tables["labs"], real_tables["patients"], real_cfg)
        real = (real_cfg, real_tables, real_egfr, build_timeline(real_tables, real_egfr, real_cfg))

    results, metric_rows = {}, []
    for name, (build_cohort, class_names, include_creatinine) in TASKS.items():
        cohort = build_cohort(timeline, egfr, cfg)
        features = build_features(tables, egfr, cohort, cfg, include_creatinine)
        features.assign(label=cohort["label"].values).to_csv(processed_dir / f"{name}.csv")

        res = run_task(features, cohort["label"].to_numpy(), class_names, cfg)
        results[name] = res
        print(f"\nTask {name}: {res['n']} patients, classes {res['class_counts']}, {res['n_features']} features")
        if "skipped" in res:
            print(f"  not trained: {res['skipped']}")
            continue
        if not include_creatinine:
            leaked = [c for c in features.columns if "creatinine" in c or c.startswith("egfr")]
            res["checks"]["No creatinine or eGFR column among the inputs"] = not leaked
        print(res["mean"].round(3).to_string())
        metric_rows.append(res["folds"].assign(task=name))
        saved = save_models(res["final"]["models"], res["final"]["preprocessor"], res["final"]["columns"],
                            class_names, models_dir, name)
        print(f"  saved to {models_dir}: {', '.join(saved)}")
        if "test" in res:
            print("held-out test set:")
            print(res["test"].round(3).to_string())
        if real is not None:
            real_cfg, real_tables, real_egfr, real_timeline = real
            real_cohort = build_cohort(real_timeline, real_egfr, real_cfg)
            real_features = build_features(real_tables, real_egfr, real_cohort, real_cfg, include_creatinine)
            real_y = real_cohort["label"].to_numpy()
            res["real"] = score_final(res["final"], real_features, real_y)
            res["real_counts"] = {c: int((real_y == i).sum()) for i, c in enumerate(class_names)}
            print("real demo patients:")
            print(res["real"].round(3).to_string())

    if metric_rows:
        pd.concat(metric_rows).to_csv(reports_dir / "fold_metrics.csv", index=False)
    report_path = reports_dir / cfg["report"]["file"]
    write_report(report_path, cfg, overview, results, figures_dir)
    print(f"\nReport written to {report_path}")


if __name__ == "__main__":
    main()
