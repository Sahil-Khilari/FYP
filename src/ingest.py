"""Read the raw MIMIC-IV .csv.gz files."""
import hashlib
import time
from pathlib import Path

import pandas as pd


def table_path(data_root, name):
    """Path of a table, compressed (.csv.gz, as distributed) or unzipped (.csv)."""
    for suffix in (".csv.gz", ".csv"):
        path = Path(data_root) / f"{name}{suffix}"
        if path.exists():
            return path
    raise FileNotFoundError(f"{name}.csv.gz or {name}.csv not found in {data_root}")


def load_table(data_root, name, usecols=None, parse_dates=None, dtype=None):
    """Load one table, e.g. name="hosp/patients"."""
    return pd.read_csv(table_path(data_root, name), usecols=usecols, parse_dates=parse_dates, dtype=dtype)


def load_labs(data_root, itemids, chunksize=1_000_000):
    """The filtered lab results, from a local cache when one exists for this exact file and item list.

    Reading the full labevents file takes many minutes; the filtered result is small, so it is
    saved once under data/cache/ (never committed) and reused by later runs and by tuning.
    """
    path = table_path(data_root, "hosp/labevents")
    stat = path.stat()
    key = hashlib.sha1(f"{path.resolve()}|{stat.st_size}|{stat.st_mtime_ns}|{sorted(itemids)}".encode()).hexdigest()[:16]
    cache = Path(__file__).resolve().parent.parent / "data" / "cache" / f"labs_{key}.pkl"
    if cache.exists():
        print(f"Lab results loaded from cache {cache.name}")
        return pd.read_pickle(cache)
    started = time.time()
    labs = _read_labs(path, itemids, chunksize)
    cache.parent.mkdir(parents=True, exist_ok=True)
    labs.to_pickle(cache)
    print(f"Read {path.name} in {(time.time() - started) / 60:.1f} min; {len(labs):,} lab results kept and cached")
    return labs


def _read_labs(path, itemids, chunksize):
    """Load only the wanted lab items from hosp/labevents, kept as small as possible in memory.

    The file is read in chunks and filtered as it goes, so the same code works
    on the full dataset, where labevents has over 100 million rows.

    To save memory, a result that has a number keeps only the number: its text
    columns are emptied, because the pipeline only reads text when there is no
    number (urine protein written as "NEG" or "TR"). The text columns are then
    stored as categories, which cost about one byte per row.
    """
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


def load_optional(data_root, name, **kwargs):
    """Load a table that the pipeline can do without; None if it is not there."""
    try:
        return load_table(data_root, name, **kwargs)
    except FileNotFoundError:
        print(f"Note: {name} not found; its features are left out.")
        return None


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
        # Optional: without it the medication features are left out.
        "prescriptions": load_optional(
            root, "hosp/prescriptions",
            usecols=["subject_id", "starttime", "drug"],
            parse_dates=["starttime"],
            dtype={"drug": "string"},
        ),
        "icustays": load_table(root, "icu/icustays", usecols=["subject_id", "stay_id", "intime"], parse_dates=["intime"]),
    }
