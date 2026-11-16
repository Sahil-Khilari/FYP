"""Reads kidney-related values from an uploaded lab report (PDF or image).

  1. Text: a PDF's own text layer (pypdf); for scanned PDFs and photos, optical character
     recognition with RapidOCR (runs offline, on the CPU). OCR words are joined into lines by
     their position on the page.
  2. Values: each line is matched against the names labs use for each test ("S. Creatinine",
     "Blood Urea Nitrogen", "Haemoglobin", ...). The first number after the name that is not
     part of a reference range ("0.6 - 1.3") is the result. Units are read from the same line and
     converted to the form's units (for example creatinine in µmol/L ÷ 88.4 = mg/dL).
  3. Values outside the form's limits are dropped; everything found is shown to the user for
     review before any assessment is run. The uploaded file itself is never stored.
"""
from __future__ import annotations

import io
import os
import re
import threading
from dataclasses import dataclass, field
from typing import Callable

NUMBER = re.compile(r"(?<![\w.])(\d{1,4}(?:[.,]\d+)?)(?![\d])")
RANGE = re.compile(r"\d+(?:[.,]\d+)?\s*(?:-|–|—|to)\s*\d+(?:[.,]\d+)?")


@dataclass
class Target:
    key: str
    label: str
    names: list[str]  # regular expressions, matched case-insensitively
    unit: str
    reference: str
    lo: float
    hi: float
    exclude: list[str] = field(default_factory=list)
    # (pattern on the line, conversion to the form's unit, note)
    conversions: list[tuple[str, Callable[[float], float], str]] = field(default_factory=list)


TARGETS = [
    Target("serumCreatinine", "Serum Creatinine", [r"(?:\b|serum)creat(?:inine|\.)?\b", r"\bs\.?\s*cr\b"], "mg/dL", "0.6 - 1.3 mg/dL", 0.1, 30,
           exclude=[r"clearance", r"urin", r"ratio", r"/\s*creat", r"creat\w*\s*/", r"kinase", r"\bck\b", r"egfr|\bgfr\b"],
           conversions=[(r"[µu]mo[l1i|]", lambda v: v / 88.4, "converted from µmol/L")]),
    Target("egfr", "eGFR", [r"\be-?gfr\b", r"glomerular filtration"], "mL/min/1.73m²", "> 90 mL/min/1.73m²", 1, 200),
    Target("bloodUrea", "Blood Urea Nitrogen (BUN)", [r"\bbun\b", r"urea\s*nitrogen"], "mg/dL", "7 - 20 mg/dL", 1, 300,
           exclude=[r"ratio", r"/\s*creat", r"urin"],
           conversions=[(r"mmo[l1i|]", lambda v: v * 2.8, "converted from mmol/L")]),
    Target("urea", "Urea", [r"\burea\b"], "mg/dL", "15 - 45 mg/dL", 1, 300,
           exclude=[r"nitrogen", r"\bbun\b", r"ratio", r"urin"],
           conversions=[(r"mmo[l1i|]", lambda v: v * 6.006, "converted from mmol/L")]),
    Target("albumin", "Albumin", [r"(?:\b|serum)albumin\b"], "g/dL", "3.4 - 5.4 g/dL", 1, 7,
           exclude=[r"globulin", r"ratio", r"micro", r"urin", r"\ba\s*/\s*g\b", r"creat"],
           conversions=[(r"g\s*/\s*l\b", lambda v: v / 10, "converted from g/L")]),
    Target("sodium", "Sodium", [r"\bsodium\b", r"\bna\+?(?=[\s:]|$)"], "mEq/L", "135 - 145 mEq/L", 100, 180, exclude=[r"urin"]),
    Target("potassium", "Potassium", [r"\bpotassium\b", r"\bk\+?(?=[\s:]|$)"], "mEq/L", "3.5 - 5.0 mEq/L", 1, 10, exclude=[r"urin"]),
    Target("hemoglobin", "Hemoglobin", [r"\bha?emoglobin\b", r"\bhb\b", r"\bhgb\b"], "g/dL", "12 - 17 g/dL", 3, 25,
           exclude=[r"a1c", r"glyc", r"\bmch", r"mean\s+corp"],
           conversions=[(r"g\s*/\s*l\b", lambda v: v / 10, "converted from g/L")]),
]

BP = re.compile(r"(?:blood\s*pressure|\bb\.?p\.?\b)[^\d]{0,20}(\d{2,3})\s*/\s*(\d{2,3})", re.I)
AGE = re.compile(r"\bage\b[^\d]{0,12}(\d{1,3})", re.I)
# "Sex: Male", "58 Y / M", and after an Age/Sex label also without the "Y" ("Age/Sex: 67 / Male")
SEX = re.compile(r"\b(?:sex|gender)\b\s*[:\-]?\s*(male|female|m|f)\b|\b\d{1,3}\s*(?:y|yrs?|years?)\s*/\s*(m|f|male|female)\b"
                 r"|\bage\s*/\s*(?:sex|gender)\b[^\d\n]{0,12}\d{1,3}\s*/\s*(m|f|male|female)\b", re.I)
WEIGHT = re.compile(r"\bweight\b[^\d]{0,12}(\d{2,3}(?:\.\d+)?)\s*kg", re.I)
HEIGHT = re.compile(r"\bheight\b[^\d]{0,12}(\d{2,3}(?:\.\d+)?)\s*cm", re.I)

# Conditions are read only from history lines ("Clinical History: known hypertensive, no diabetes").
HISTORY = re.compile(r"history|k\s*/\s*c\s*/\s*o|known\s*case|diagnos|co-?morbid|\bh\s*/\s*o\b")
CONDITIONS = [
    ("hypertension", r"hypertensi|\bhtn\b|high\s*blood\s*pressure"),
    ("diabetes", r"diabet|\b(?:t[12])?dm\b"),
    ("cardiovascularDisease", r"cardiovascular|coronary|\bcad\b|\bihd\b|heart\s*(?:disease|failure|attack)|myocardial|\bmi\b|stroke|angina"),
]
# "no", "not", ... also when OCR joins the next word ("Noknown hypertension")
NEGATION = re.compile(r"\b(?:(?:no|not|nil|denies|denied|without|negative)(?![a-jl-z])|non-?)")
AFFIRMATION = re.compile(r"known|k\s*/\s*c\s*/\s*o|case\s*of|h\s*/\s*o|diagnos|history|:")


@dataclass
class Line:
    text: str
    confidence: float


class ExtractionError(ValueError):
    """The file could not be read (the message is shown to the user)."""


# ----------------------------------------------------------------------------- reading text

_ocr = None
# Longest image side given to OCR. An A4 scan read at 2000 px needs about 690 MB of memory, at
# 1024 px about 330 MB, and the sample reports are read the same; the free hosting plan has 512 MB.
OCR_MAX_SIDE = int(os.environ.get("RENALSENSE_OCR_MAX_SIDE", "1024"))
_ocr_lock = threading.Lock()  # one OCR at a time, so memory use stays bounded


def _ocr_engine():
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR  # loaded on first use (about a second)
        _ocr = RapidOCR(max_side_len=OCR_MAX_SIDE)
    return _ocr


def ocr_lines(image_bytes: bytes) -> list[Line]:
    """OCR an image and join the recognised words into lines, left to right."""
    import numpy as np
    from PIL import Image, ImageOps

    with _ocr_lock:
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
        except Exception as exc:  # noqa: BLE001 - any decoding error means an unreadable image
            raise ExtractionError("The image could not be opened.") from exc
        if max(img.size) > OCR_MAX_SIDE:
            img.thumbnail((OCR_MAX_SIDE, OCR_MAX_SIDE))
        result, _ = _ocr_engine()(np.asarray(img)[:, :, ::-1])  # RapidOCR expects BGR
        del img
    boxes = []
    for box, text, conf in result or []:
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        boxes.append((min(ys), max(ys), min(xs), text, float(conf)))
    boxes.sort(key=lambda b: (b[0] + b[1]) / 2)
    rows: list[list[tuple]] = []
    for b in boxes:
        center = (b[0] + b[1]) / 2
        if rows:
            last = rows[-1]
            top, bottom = min(x[0] for x in last), max(x[1] for x in last)
            if top <= center <= bottom:  # same printed line
                last.append(b)
                continue
        rows.append([b])
    lines = []
    for row in rows:
        row.sort(key=lambda b: b[2])
        lines.append(Line("  ".join(b[3] for b in row), sum(b[4] for b in row) / len(row)))
    return lines


def _page_text(page) -> str:
    """A page's text with the words of one printed row on one line. Lab reports are tables, and many
    PDF writers put every cell in its own text object, which the plain mode returns as separate lines
    ("Serum Creatinine", "1.8", "mg/dL"); the layout mode places text by position on the page."""
    try:
        return page.extract_text(extraction_mode="layout") or ""
    except Exception:  # noqa: BLE001 - unusual PDFs: fall back to the plain mode
        return page.extract_text() or ""


def pdf_lines(data: bytes) -> tuple[list[Line], str]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ExtractionError("This PDF is password-protected. Please upload an unlocked copy.")
        pages = reader.pages[:10]
        text = "\n".join(_page_text(page) for page in pages)
    except ExtractionError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ExtractionError("The PDF could not be read.") from exc
    if len(re.findall(r"[A-Za-z]{3,}", text)) >= 5:
        # Column gaps become two spaces, as between OCR words, so "Blood Pressure ... 112/72" stays close.
        return [Line(re.sub(r"\s{2,}", "  ", t).strip(), 0.99) for t in text.splitlines() if t.strip()], "pdf-text"
    # Scanned PDF: OCR the page images.
    lines: list[Line] = []
    for page in pages:
        for image in page.images:
            lines.extend(ocr_lines(image.data))
    return lines, "pdf-ocr"


def read_lines(data: bytes, filename: str) -> tuple[list[Line], str]:
    name = filename.lower()
    if data[:5] == b"%PDF-" or name.endswith(".pdf"):
        return pdf_lines(data)
    if name.endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")) or data[:4] in (b"\x89PNG", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1"):
        return ocr_lines(data), "ocr"
    raise ExtractionError("Unsupported file type. Upload a PDF, JPG or PNG report.")


# ----------------------------------------------------------------------------- finding values


def _result_number(after: str) -> float | None:
    """The first number that is not part of a reference range ("0.6 - 1.3")."""
    after = re.sub(r"\([^)]*\)", " ", after)  # "(CKD-EPI 2021)", "(Jaffe)"
    ranges = [m.span() for m in RANGE.finditer(after)]
    for m in NUMBER.finditer(after):
        if any(a <= m.start() < b for a, b in ranges):
            continue
        before = after[max(0, m.start() - 1):m.start()]
        if before in "<>":
            continue
        return float(m.group(1).replace(",", "."))
    return None


def _negated(before: str) -> bool:
    """Whether the words before a condition deny it. "No known hypertension, diabetes or heart disease" denies all
    three; in "no diabetes, known hypertensive" the comma ends the denial."""
    for part in reversed(re.split(r",|\bbut\b", before)):
        if NEGATION.search(part):
            return True
        if AFFIRMATION.search(part):
            return False
    return False


def find_conditions(lines: list[Line]) -> dict[str, bool]:
    """Hypertension, diabetes and cardiovascular disease, when a history line mentions them (True or False)."""
    found: dict[str, bool] = {}
    for line in lines:
        low = line.text.lower()
        if not (h := HISTORY.search(low)):
            continue
        for clause in re.split(r"[.;]", low[h.start():]):
            for key, pattern in CONDITIONS:
                if key not in found and (m := re.search(pattern, clause)):
                    found[key] = not _negated(clause[:m.start()])
    return found


def find_values(lines: list[Line]) -> tuple[list[dict], dict, list[str]]:
    fields: dict[str, dict] = {}
    for line in lines:
        text = line.text
        low = text.lower()
        for t in TARGETS:
            if t.key in fields:
                continue
            match = None
            for pattern in t.names:
                match = re.search(pattern, low)
                if match:
                    break
            if not match or any(re.search(x, low) for x in t.exclude):
                continue
            value = _result_number(text[match.end():])
            if value is None:
                continue
            note = None
            for pattern, convert, why in t.conversions:
                if re.search(pattern, low[match.end():]):
                    value, note = convert(value), why
                    break
            value = round(value, 2)
            if not t.lo <= value <= t.hi:
                continue
            fields[t.key] = {
                "key": t.key, "label": t.label, "value": value, "unit": t.unit, "referenceRange": t.reference,
                "confidence": round(line.confidence, 2), "provenance": "ocr", "source_text": text.strip()[:160],
                **({"note": note} if note else {}),
            }
    # A BUN result makes a separately printed "urea" line redundant (the form uses one of them).
    if "bloodUrea" in fields:
        fields.pop("urea", None)

    patient: dict = {}
    full = "\n".join(line.text for line in lines)
    for line in lines:
        m = BP.search(line.text)
        if m and "systolicBP" not in fields:
            s, d = float(m.group(1)), float(m.group(2))
            if 50 <= s <= 260 and 30 <= d <= 160:
                for key, label, v, ref in [("systolicBP", "Systolic Blood Pressure", s, "90 - 120 mmHg"),
                                           ("diastolicBP", "Diastolic Blood Pressure", d, "60 - 80 mmHg")]:
                    fields[key] = {"key": key, "label": label, "value": v, "unit": "mmHg", "referenceRange": ref,
                                   "confidence": round(line.confidence, 2), "provenance": "ocr", "source_text": line.text.strip()[:160]}
    if (m := AGE.search(full)) and 18 <= int(m.group(1)) <= 120:
        patient["age"] = int(m.group(1))
    if m := SEX.search(full):
        word = (m.group(1) or m.group(2) or m.group(3)).lower()
        patient["gender"] = "female" if word.startswith("f") else "male"
    if (m := WEIGHT.search(full)) and 1 <= float(m.group(1)) <= 400:
        patient["weight"] = float(m.group(1))
    if (m := HEIGHT.search(full)) and 30 <= float(m.group(1)) <= 250:
        patient["height"] = float(m.group(1))
    patient.update(find_conditions(lines))

    warnings = []
    if "serumCreatinine" not in fields and "egfr" not in fields:
        warnings.append("Serum creatinine was not found. It is required: please add it before running the assessment.")
    order = [t.key for t in TARGETS] + ["systolicBP", "diastolicBP"]
    return sorted(fields.values(), key=lambda f: order.index(f["key"])), patient, warnings


def extract_report(data: bytes, filename: str) -> dict:
    lines, method = read_lines(data, filename)
    if not lines:
        raise ExtractionError("No text could be read from this file. Try a clearer photo or enter the values manually.")
    fields, patient, warnings = find_values(lines)
    if not fields:
        warnings.append("No kidney-related test results were recognised in this report.")
    return {"method": method, "fields": fields, "patient": patient, "warnings": warnings, "lines_read": len(lines)}
