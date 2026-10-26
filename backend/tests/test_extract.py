"""Reading values from uploaded lab reports."""
from pathlib import Path

import pytest

from conftest import signup
from renalsense.extract import Line, extract_report, find_values

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def values(lines):
    fields, patient, _ = find_values([Line(t, 0.99) for t in lines])
    return {f["key"]: f["value"] for f in fields}, patient


def test_reference_ranges_and_methods_are_not_results():
    v, _ = values(["Serum Creatinine (Jaffe)   0.7 - 1.3   1.6 mg/dL",
                   "eGFR (CKD-EPI 2021)  44 mL/min/1.73m2  > 90",
                   "HbA1c  7.2 %", "Haemoglobin  12.9  g/dL  13.0-17.0"])
    assert v == {"serumCreatinine": 1.6, "egfr": 44, "hemoglobin": 12.9}


def test_lookalike_tests_are_ignored():
    v, _ = values(["Urine Creatinine  110 mg/dL", "Albumin/Creatinine Ratio  45 mg/g", "Creatinine Kinase 150 U/L",
                   "Microalbumin 30 mg/L", "A/G Ratio 1.2", "BUN/Creatinine Ratio 18"])
    assert v == {}


def test_units_are_converted():
    v, _ = values(["Creatinine 168 umol/L", "Urea 11.4 mmol/L", "Albumin 36 g/L", "Hemoglobin 108 g/L"])
    assert v == {"serumCreatinine": 1.9, "urea": 68.47, "albumin": 3.6, "hemoglobin": 10.8}


def test_patient_details_and_blood_pressure():
    v, patient = values(["Age/Sex: 58 Y / M", "BP: 146/92 mmHg"])
    assert patient == {"age": 58, "gender": "male"} and v == {"systolicBP": 146, "diastolicBP": 92}


def test_age_sex_without_years():
    assert values(["Age/Sex: 67 / Male"])[1] == {"age": 67, "gender": "male"}
    assert values(["Age / Sex  45/F"])[1] == {"age": 45, "gender": "female"}
    assert "gender" not in values(["Blood Pressure 120/80 mmHg"])[1]


def table_pdf(rows):
    """A one-page PDF with every table cell in its own text object, as many report generators write
    tables (pypdf's plain mode returns each cell as a separate line)."""
    ops, y = [], 780
    for row in rows:
        for x, text in zip((50, 230, 300, 380), row):
            ops.append(f"BT /F1 10 Tf {x} {y} Td ({text}) Tj ET")
        y -= 16
    content = "\n".join(ops).encode("latin-1")
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream"]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for k, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{k} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def test_pdf_table_cells_are_read_by_row():
    pdf = table_pdf([("Age/Sex", "67 / Male"), ("Test", "Result", "Unit", "Range"),
                     ("Serum Creatinine", "1.8", "mg/dL", "0.7 - 1.3"), ("Blood Urea Nitrogen", "28", "mg/dL", "7 - 20"),
                     ("Haemoglobin", "11.2", "g/dL", "13.0 - 17.0"), ("Blood Pressure", "148/92", "mmHg", "")])
    r = extract_report(pdf, "report.pdf")
    assert r["method"] == "pdf-text" and r["patient"] == {"age": 67, "gender": "male"}
    assert {f["key"]: f["value"] for f in r["fields"]} == {
        "serumCreatinine": 1.8, "bloodUrea": 28, "hemoglobin": 11.2, "systolicBP": 148, "diastolicBP": 92}


def test_conditions_from_clinical_history():
    _, p = values(["Clinical History:Noknown hypertension, diabetesmellitus or cardiovascular disease."])
    assert p == {"hypertension": False, "diabetes": False, "cardiovascularDisease": False}
    _, p = values(["K/C/O DM, HTN; denies heart disease"])
    assert p == {"hypertension": True, "diabetes": True, "cardiovascularDisease": False}
    _, p = values(["Clinical History: no diabetes, known hypertensive", "Diabetes screening: HbA1c 5.1 %"])
    assert p == {"hypertension": True, "diabetes": False}
    assert values(["Past medical history: nil", "Fasting glucose 86 mg/dL"])[1] == {}


FULL_REPORT = {"serumCreatinine": 0.73, "egfr": 120, "bloodUrea": 11, "albumin": 4.6, "sodium": 139, "potassium": 4.1,
               "hemoglobin": 13.4, "systolicBP": 112, "diastolicBP": 72}


@pytest.mark.parametrize("name, method", [("full_lab_report.pdf", "pdf-text"), ("full_lab_report.png", "ocr"),
                                          ("full_lab_report_scanned.pdf", "pdf-ocr")])
def test_full_sample_report(name, method):
    r = extract_report((SAMPLES / name).read_bytes(), name)
    assert r["method"] == method and r["warnings"] == []
    assert r["patient"] == {"age": 21, "gender": "female", "weight": 56, "height": 162,
                            "hypertension": False, "diabetes": False, "cardiovascularDisease": False}
    assert {f["key"]: f["value"] for f in r["fields"]} == pytest.approx(FULL_REPORT)


def test_upload_endpoint(client):
    pdf = (SAMPLES / "full_lab_report.pdf").read_bytes()
    assert client.post("/api/reports/extract", files={"file": ("r.pdf", pdf, "application/pdf")}).status_code == 401
    signup(client)
    r = client.post("/api/reports/extract", files={"file": ("r.pdf", pdf, "application/pdf")})
    assert r.status_code == 200 and len(r.json()["fields"]) == 9
    r = client.post("/api/reports/extract", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 422
