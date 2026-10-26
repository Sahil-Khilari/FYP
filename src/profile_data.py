"""Describe a MIMIC-IV extract before training: follow-up, units, CKD cases and task cohorts.

Usage (from the FYP folder):
    python -m src.profile_data --config configs/full.yaml

Writes <reports_dir>/data_profile.md with aggregate numbers only (no patient rows).
"""
import argparse

import numpy as np
import pandas as pd

from .config import PROJECT_ROOT, load_config
from .ingest import load_all
from .labels import build_egfr, build_timeline
from .run import TASKS


def pct(part, whole):
    return f"{100 * part / whole:.1f}%" if whole else "-"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/full.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    cfg["data_root"] = PROJECT_ROOT / cfg["data_root"]
    out = PROJECT_ROOT / cfg["reports_dir"]
    out.mkdir(parents=True, exist_ok=True)

    t = load_all(cfg)
    pat, adm, labs = t["patients"], t["admissions"], t["labs"]
    lines = [f"# Data profile: {cfg['report']['title']}", ""]

    def section(title, rows):
        lines.extend([f"## {title}", "", "| Measure | Value |", "|---|---|"])
        lines.extend(f"| {a} | {b} |" for a, b in rows)
        lines.append("")
        print(f"\n{title}")
        for a, b in rows:
            print(f"  {a}: {b}")

    n_pat = len(pat)
    apc = adm.groupby("subject_id").size().reindex(pat["subject_id"], fill_value=0)
    section("Patients and admissions", [
        ("Patients", f"{n_pat:,}"),
        ("Admissions", f"{len(adm):,}"),
        ("Patients with no admission", f"{(apc == 0).sum():,} ({pct((apc == 0).sum(), n_pat)})"),
        ("Patients with exactly 1 admission", f"{(apc == 1).sum():,} ({pct((apc == 1).sum(), n_pat)})"),
        ("Patients with 2 or more admissions", f"{(apc >= 2).sum():,} ({pct((apc >= 2).sum(), n_pat)})"),
        ("Patients with 5 or more admissions", f"{(apc >= 5).sum():,} ({pct((apc >= 5).sum(), n_pat)})"),
        ("ICU stays", f"{len(t['icustays']):,}"),
        ("Prescriptions table", "present" if t.get("prescriptions") is not None else "not provided (medication features left out)"),
    ])

    # Units: the pipeline assumes one unit per test.
    names = {v: k for k, v in cfg["labs"].items()}
    names[cfg["urine_protein_itemid"]] = "urine_protein"
    unit_rows = []
    for itemid, g in labs.groupby("itemid", observed=True):
        units = g["valueuom"].astype("string").fillna("(none)").value_counts()
        top = units.index[0]
        unit_rows.append((f"{names.get(itemid, itemid)} ({itemid})",
                          f"{len(g):,} results, {g['subject_id'].nunique():,} patients; unit {top} "
                          f"({pct(units.iloc[0], len(g))}){'; other units: ' + ', '.join(f'{u} {n:,}' for u, n in units.iloc[1:4].items()) if len(units) > 1 else ''}"))
    section("Laboratory tests and units", unit_rows)

    egfr = build_egfr(labs, pat, cfg)
    per = egfr.groupby("subject_id")["charttime"].agg(["count", "min", "max"])
    span = (per["max"] - per["min"]).dt.days
    # Tests outside any hospital stay (outpatient follow-up).
    a = adm[["subject_id", "admittime", "dischtime"]].sort_values("admittime")
    e = egfr[["subject_id", "charttime"]].astype({"subject_id": "int64"}).sort_values("charttime")
    m = pd.merge_asof(e, a, left_on="charttime", right_on="admittime", by="subject_id", direction="backward")
    outpatient = (m["dischtime"].isna() | (m["charttime"] > m["dischtime"])).sum()
    n_c = len(per)
    section("Creatinine follow-up", [
        ("Valid creatinine results", f"{len(egfr):,}"),
        ("Results taken outside a hospital stay", f"{outpatient:,} ({pct(outpatient, len(egfr))})"),
        ("Patients with at least one result", f"{n_c:,} ({pct(n_c, n_pat)} of all patients)"),
        ("Results per patient, median", f"{per['count'].median():.0f}"),
        ("Patients with 2 or more results", f"{(per['count'] >= 2).sum():,} ({pct((per['count'] >= 2).sum(), n_c)})"),
        ("Time from first to last result, median", f"{span.median():.0f} days"),
        ("Patients followed 90 days or more", f"{(span >= 90).sum():,} ({pct((span >= 90).sum(), n_c)})"),
        ("Patients followed 1 year or more", f"{(span >= 365).sum():,} ({pct((span >= 365).sum(), n_c)})"),
        ("Patients followed 2 years or more", f"{(span >= 730).sum():,} ({pct((span >= 730).sum(), n_c)})"),
    ])

    tl = build_timeline(t, egfr, cfg)
    lab_ckd, code_ckd = tl["lab_ckd_time"].notna(), tl["code_ckd_time"].notna()
    section("CKD case identification", [
        ("CKD by laboratory rule", f"{lab_ckd.sum():,}"),
        ("CKD by diagnosis code", f"{code_ckd.sum():,}"),
        ("CKD by both", f"{(lab_ckd & code_ckd).sum():,}"),
        ("CKD by either (definition used)", f"{tl['ckd_time'].notna().sum():,} ({pct(tl['ckd_time'].notna().sum(), n_pat)})"),
        ("End-stage kidney disease or dialysis code", f"{tl['esrd_time'].notna().sum():,}"),
    ])

    rows = []
    for name, (build_cohort, class_names, _) in TASKS.items():
        c = build_cohort(tl, egfr, cfg)
        counts = ", ".join(f"{cls} {int((c['label'] == i).sum()):,}" for i, cls in enumerate(class_names))
        rows.append((name, f"{len(c):,} patients ({counts})"))
    section("Task cohorts", rows)

    (out / "data_profile.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWritten to {out / 'data_profile.md'}")


if __name__ == "__main__":
    main()
