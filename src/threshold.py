"""How much does eGFR have to fall between two tests to signal danger?

Usage (from the FYP folder):
    python -m src.threshold --config configs/full.yaml

  1. Follow-ups: kidney (creatinine) test days at least 30 days apart (src/followup.py).
  2. Patients: at least 3 follow-ups, and every gap between consecutive follow-ups at most
     6 months. A patient with any longer gap is left out completely.
  3. Each consecutive pair of tests (previous -> current) is one row:
       change = eGFR at the current test vs the previous test, in percent.
  4. Danger: within 1 year after the current test, eGFR falls 40% or more below its value at
     the current test (two low results at least 30 days apart), or end-stage kidney disease /
     dialysis is recorded. Rows without a positive outcome need at least 6 months of follow-up.
  5. One threshold for everyone: "a drop of more than X% between two tests". X is chosen on
     80% of the patients (the value that best separates danger from no danger, Youden's J),
     then checked once on the other 20%. All rows of a patient are on the same side.
"""
import argparse
import warnings

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from .config import PROJECT_ROOT, load_config
from .followup import followup_visits
from .ingest import load_all
from .labels import build_egfr, build_timeline

MAX_GAP_DAYS = 182
HORIZON = pd.Timedelta(days=365)


def danger_labels(rows, egfr, timeline, cfg):
    r = cfg["labels"]["progression"]
    e = egfr[["subject_id", "charttime", "egfr"]].astype({"subject_id": "int64"})
    rows = rows.reset_index(drop=True).assign(pid=lambda d: d.index)
    event = pd.Series(False, index=rows["pid"])
    sids = rows["subject_id"].unique()
    for chunk in np.array_split(sids, max(1, len(sids) // 5000)):
        m = rows[rows["subject_id"].isin(chunk)].merge(e[e["subject_id"].isin(chunk)], on="subject_id")
        after = m[(m["charttime"] > m["time"]) & (m["charttime"] <= m["time"] + HORIZON)]
        low = after[after["egfr"] <= (1 - r["egfr_drop_fraction"]) * after["egfr_x"]]
        span = low.groupby("pid")["charttime"].agg(lambda s: s.max() - s.min())
        event.loc[span.index[span >= pd.Timedelta(days=r["confirm_gap_days"])]] = True
    tl = timeline.reindex(rows["subject_id"].to_numpy())
    esrd, end = pd.to_datetime(tl["esrd_time"].to_numpy()), pd.to_datetime(tl["followup_end"].to_numpy())
    t = pd.to_datetime(rows["time"].to_numpy())
    already_esrd = esrd.notna() & (esrd <= t)
    esrd_event = (esrd > t) & (esrd <= t + HORIZON)
    danger = event.to_numpy() | esrd_event
    observed = end >= t + pd.Timedelta(days=r["min_followup_days"])
    keep = ~already_esrd & (danger | observed)
    return rows[keep].assign(danger=danger[keep].astype(int))


def summary(change, danger, threshold):
    flagged = change <= -threshold
    tp, fp = (flagged & (danger == 1)).sum(), (flagged & (danger == 0)).sum()
    fn, tn = (~flagged & (danger == 1)).sum(), (~flagged & (danger == 0)).sum()
    return {"sensitivity": tp / (tp + fn), "specificity": tn / (tn + fp), "precision": tp / max(tp + fp, 1),
            "danger if flagged": tp / max(tp + fp, 1), "danger if not flagged": fn / max(fn + tn, 1),
            "rows flagged": flagged.mean()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/full.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    cfg["data_root"] = PROJECT_ROOT / cfg["data_root"]
    warnings.filterwarnings("ignore")

    tables = load_all(cfg)
    egfr = build_egfr(tables["labs"], tables["patients"], cfg)
    timeline = build_timeline(tables, egfr, cfg)
    visits = followup_visits(egfr, cfg["followup"]["gap_days"]).sort_values(["subject_id", "time"])
    visits["gap_days"] = visits.groupby("subject_id")["time"].diff().dt.total_seconds() / 86400
    per_patient = visits.groupby("subject_id").agg(n=("time", "size"), max_gap=("gap_days", "max"))
    chosen = per_patient.index[(per_patient["n"] >= 3) & (per_patient["max_gap"] <= MAX_GAP_DAYS)]
    v = visits[visits["subject_id"].isin(chosen)].copy()
    v["egfr_prev"] = v.groupby("subject_id")["egfr"].shift()
    rows = v.dropna(subset=["egfr_prev"]).rename(columns={"egfr": "egfr_x"})
    rows["change_pct"] = (rows["egfr_x"] / rows["egfr_prev"] - 1) * 100
    rows["subject_id"] = rows["subject_id"].astype("int64")
    labelled = danger_labels(rows, egfr, timeline, cfg)

    lines = ["# eGFR drop threshold between two tests\n",
             f"Patients with at least 3 follow-ups (tests 30+ days apart) and no gap longer than 6 months: "
             f"{len(chosen)} (dropped: {int((per_patient['n'] >= 2).sum() - len(chosen))} other patients with 2+ follow-ups).",
             f"Test pairs: {len(rows)}; with a known 1-year outcome: {len(labelled)} from {labelled['subject_id'].nunique()} patients; "
             f"danger in {labelled['danger'].mean() * 100:.1f}%.\n"]

    # Patient-level 80/20 split.
    rng = np.random.default_rng(cfg["seed"])
    patients = labelled["subject_id"].unique().copy()
    rng.shuffle(patients)
    test_ids = set(patients[: int(len(patients) * cfg["test_fraction"])])
    test = labelled["subject_id"].isin(test_ids).to_numpy()
    change, danger = labelled["change_pct"].to_numpy(), labelled["danger"].to_numpy()

    candidates = np.arange(1, 61, 1.0)
    j = [summary(change[~test], danger[~test], x) for x in candidates]
    youden = [s["sensitivity"] + s["specificity"] - 1 for s in j]
    best = candidates[int(np.argmax(youden))]
    lines.append(f"**Threshold (chosen on development patients): a drop of {best:.0f}% or more in eGFR between two tests.**\n")
    for name, mask in [("development", ~test), ("test", test)]:
        s = summary(change[mask], danger[mask], best)
        lines.append(f"{name} ({mask.sum()} pairs): " + ", ".join(f"{k} {v * 100:.1f}%" for k, v in s.items()))
    lines.append(f"\nROC-AUC of the eGFR change alone on test patients: {roc_auc_score(danger[test], -change[test]):.3f}\n")

    bands = pd.cut(labelled["change_pct"], [-np.inf, -40, -30, -20, -10, 10, np.inf],
                   labels=["fell 40%+", "fell 30-40%", "fell 20-30%", "fell 10-20%", "within 10%", "rose 10%+"])
    table = labelled.assign(band=bands).groupby("band", observed=True)["danger"].agg(pairs="size", danger_pct="mean")
    table["danger_pct"] = (table["danger_pct"] * 100).round(1)
    lines.append("Danger within 1 year by change between the two tests:\n\n" + table.to_markdown())

    out = PROJECT_ROOT / cfg["reports_dir"] / "followup"
    out.mkdir(parents=True, exist_ok=True)
    (out / "threshold_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
