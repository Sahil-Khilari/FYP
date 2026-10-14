"""Read the raw MIMIC-IV .csv.gz files."""
from pathlib import Path

import pandas as pd


def load_table(data_root, name, usecols=None, parse_dates=None, dtype=None):
    """Load one table, e.g. name="hosp/patients"."""
    path = Path(data_root) / f"{name}.csv.gz"
    return pd.read_csv(path, usecols=usecols, parse_dates=parse_dates, dtype=dtype)


def load_labs(data_root, itemids, chunksize=1_000_000):
    """Load only the wanted lab items from hosp/labevents, kept as small as possible in memory.

    The file is read in chunks and filtered as it goes, so the same code works
    on the full dataset, where labevents has over 100 million rows.

    To save memory, a result that has a number keeps only the number: its text
    columns are emptied, because the pipeline only reads text when there is no
    number (urine protein written as "NEG" or "TR"). The text columns are then
    stored as categories, which cost about one byte per row.
    """
    path = Path(data_root) / "hosp" / "labevents.csv.gz"
    cols = ["subject_id", "itemid", "charttime", "value", "valuenum", "valueuom", "comments"]
    itemids = set(itemids)
    parts = []
    reader = pd.read_csv(
        path,
        usecols=cols,
        dtype={"subject_id": "int32", "itemid": "int32", "valuenum": "float64",
               "value": "object", "valueuom": "object", "comments": "object"},
        parse_dates=["charttime"],
        chunksize=chunksize,
    )
    for chunk in reader:
        chunk = chunk[chunk["itemid"].isin(itemids)].copy()
        chunk.loc[chunk["valuenum"].notna(), ["value", "comments"]] = None
        parts.append(chunk)
    labs = pd.concat(parts, ignore_index=True)
    for col in ["value", "valueuom", "comments"]:
        labs[col] = labs[col].astype("category")
    return labs


def load_all(cfg):
    """Load every table the pipeline needs into a dict of DataFrames."""
    root = cfg["data_root"]
    itemids = list(cfg["labs"].values()) + [cfg["urine_protein_itemid"]]
    return {
        "patients": load_table(root, "hosp/patients", usecols=["subject_id", "gender", "anchor_age", "anchor_year"]),
        "admissions": load_table(
            root, "hosp/admissions",
            usecols=["subject_id", "hadm_id", "admittime", "dischtime"],
            parse_dates=["admittime", "dischtime"],
        ),
        "diagnoses": load_table(
            root, "hosp/diagnoses_icd",
            usecols=["subject_id", "hadm_id", "icd_code", "icd_version"],
            dtype={"icd_code": "string"},
        ),
        "labs": load_labs(root, itemids),
        "omr": load_table(root, "hosp/omr", parse_dates=["chartdate"], dtype={"result_value": "string"}),
        "prescriptions": load_table(
            root, "hosp/prescriptions",
            usecols=["subject_id", "starttime", "drug"],
            parse_dates=["starttime"],
            dtype={"drug": "string"},
        ),
        "icustays": load_table(root, "icu/icustays", usecols=["subject_id", "stay_id", "intime"], parse_dates=["intime"]),
    }
