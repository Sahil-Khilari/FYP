"""Make a full, lab-style sample report with every value the RenalSense models use (all made up):

  full_lab_report.pdf          a text PDF, like a report downloaded from a lab portal
  full_lab_report.png          page 1 as a 300 dpi picture (read with OCR)
  full_lab_report_scanned.pdf  both pages as pictures in a PDF with no text layer (a scanned report)

Model inputs on the report: age, sex, serum creatinine, eGFR, BUN, albumin, sodium, potassium,
haemoglobin, blood pressure, weight, height (BMI) and the three conditions (clinical history).
Other tests (urea, uric acid, CBC indices, glucose, ...) are there because a real report has them.

Run: python backend/samples/make_full_report.py   (needs reportlab and pypdfium2)
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent

PATIENT = {
    "name": "Ms. Healthy Sample", "age": 21, "sex": "Female", "id": "RS-26-004512", "lab_no": "CDL2610250187",
    "ref_by": "Dr. R. Mehta (MD Medicine)", "collected": "25-10-2026 08:12", "received": "25-10-2026 09:05",
    "reported": "25-10-2026 14:40", "weight": 56, "height": 162, "bp": "112/72",
    "history": "No known hypertension, diabetes mellitus or cardiovascular disease. Not on regular medication.",
}

# (test, result, flag, unit, reference interval, method); a None result starts a sub-heading
SECTIONS = [
    ("KIDNEY FUNCTION TEST (KFT / RFT)", [
        ("Serum Creatinine", "0.73", "", "mg/dL", "0.50 - 1.10", "Enzymatic"),
        ("eGFR (CKD-EPI 2021)", "120", "", "mL/min/1.73m2", "> 90", "Calculated"),
        ("Blood Urea Nitrogen (BUN)", "11", "", "mg/dL", "7 - 20", "Urease GLDH"),
        ("Urea", "23.5", "", "mg/dL", "15 - 45", "Calculated"),
        ("BUN / Creatinine Ratio", "15.1", "", "", "10 - 20", "Calculated"),
        ("Uric Acid", "4.1", "", "mg/dL", "2.6 - 6.0", "Uricase"),
        ("Calcium", "9.4", "", "mg/dL", "8.6 - 10.2", "Arsenazo III"),
        ("Phosphorus", "3.6", "", "mg/dL", "2.5 - 4.5", "Molybdate UV"),
    ]),
    ("SERUM ELECTROLYTES", [
        ("Sodium (Na+)", "139", "", "mmol/L", "135 - 145", "ISE Indirect"),
        ("Potassium (K+)", "4.1", "", "mmol/L", "3.5 - 5.1", "ISE Indirect"),
        ("Chloride (Cl-)", "103", "", "mmol/L", "98 - 107", "ISE Indirect"),
        ("Bicarbonate (HCO3)", "25", "", "mmol/L", "22 - 29", "Enzymatic"),
    ]),
    ("SERUM PROTEINS", [
        ("Total Protein", "7.2", "", "g/dL", "6.4 - 8.3", "Biuret"),
        ("Serum Albumin", "4.6", "", "g/dL", "3.5 - 5.2", "BCG"),
        ("Globulin", "2.6", "", "g/dL", "2.0 - 3.5", "Calculated"),
        ("A/G Ratio", "1.77", "", "", "1.2 - 2.2", "Calculated"),
    ]),
    ("COMPLETE BLOOD COUNT (CBC)", [
        ("Haemoglobin", "13.4", "", "g/dL", "12.0 - 15.5", "Photometry"),
        ("Total RBC Count", "4.62", "", "mill/cumm", "3.8 - 5.2", "Impedance"),
        ("Packed Cell Volume (PCV)", "40.1", "", "%", "36 - 46", "Calculated"),
        ("Total WBC Count", "6800", "", "cells/cumm", "4000 - 11000", "Impedance"),
        ("Platelet Count", "2.65", "", "lakh/cumm", "1.5 - 4.5", "Impedance"),
    ]),
    ("GLUCOSE AND URINE", [
        ("Fasting Blood Glucose", "86", "", "mg/dL", "70 - 100", "GOD-POD"),
        ("Glycated Haemoglobin (HbA1c)", "5.1", "", "%", "< 5.7", "HPLC"),
        ("Urine Albumin/Creatinine Ratio", "8", "", "mg/g", "< 30", "Immunoturbidimetry"),
    ]),
]

NAVY = colors.HexColor("#123a6b")
LIGHT = colors.HexColor("#e8eef6")
GREY = colors.HexColor("#555555")
COLS = [18 * mm, 82 * mm, 100 * mm, 112 * mm, 140 * mm, 168 * mm]  # test, result, flag, unit, reference, method
PAGES = [SECTIONS[:4], SECTIONS[4:]]  # every model input is on page 1, so one photo of it is enough


def row(c, y, cells) -> None:
    """Draw (x, font, text) cells as one text run, so a PDF reader keeps the row on one line."""
    t = c.beginText()
    for x, font, text, *size in cells:
        t.setTextOrigin(x, y)
        t.setFont(font, size[0] if size else 9)
        t.textOut(text)
    c.drawText(t)


def header(c, p) -> float:
    """Lab header and patient box (repeated on every page); returns the y below them."""
    W, H = A4
    c.setFillColor(NAVY)
    c.rect(0, H - 30 * mm, W, 30 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(18 * mm, H - 14 * mm, "CITY DIAGNOSTICS LABORATORY")
    c.setFont("Helvetica", 8.5)
    c.drawString(18 * mm, H - 19.5 * mm, "Plot 14, Sector 9, Main Road, Sample City 400001   |   Fictitious lab for testing")
    c.drawString(18 * mm, H - 24 * mm, "Sample report for software testing - not a real patient or a real laboratory")
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(W - 18 * mm, H - 14 * mm, "LABORATORY REPORT")
    c.setFont("Helvetica", 8.5)
    c.drawRightString(W - 18 * mm, H - 19.5 * mm, "Lab No: " + p["lab_no"])

    top = H - 36 * mm
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.8)
    c.rect(15 * mm, top - 31 * mm, W - 30 * mm, 31 * mm, stroke=1, fill=0)
    left = [("Patient Name", p["name"]), ("Age / Sex", f"{p['age']} Years / {p['sex']}"),
            ("Patient ID", p["id"]), ("Referred By", p["ref_by"])]
    right = [("Sample Collected", p["collected"]), ("Sample Received", p["received"]),
             ("Report Released", p["reported"]), ("Sample Type", "Serum, EDTA blood, Urine")]
    for k, ((l1, v1), (l2, v2)) in enumerate(zip(left, right)):
        c.setFillColor(colors.black)
        row(c, top - 7 * mm - k * 6.5 * mm, [(18 * mm, "Helvetica", l1), (45 * mm, "Helvetica-Bold", ": " + v1),
                                            (110 * mm, "Helvetica", l2), (140 * mm, "Helvetica-Bold", ": " + v2)])
    return top - 38 * mm


def footer(c, page: int, last: bool) -> None:
    W, _ = A4
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawRightString(W - 18 * mm, 24 * mm, "Dr. S. Kulkarni, MD (Pathology)")
    c.setFont("Helvetica", 8)
    c.drawRightString(W - 18 * mm, 20 * mm, "Consultant Pathologist")
    c.setFillColor(GREY)
    end = "*** End of Report ***   " if last else "Continued on next page   "
    c.drawCentredString(W / 2, 12 * mm, f"{end}Page {page} of {len(PAGES)}")


def table(c, y, sections) -> float:
    W, _ = A4
    c.setFillColor(NAVY)
    c.rect(15 * mm, y - 2 * mm, W - 30 * mm, 7 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    row(c, y, [(x, "Helvetica-Bold", head, 8.5) for x, head in
               zip(COLS, ["TEST DESCRIPTION", "RESULT", "FLAG", "UNITS", "REF. INTERVAL", "METHOD"])])
    y -= 8 * mm
    for title, rows in sections:
        c.setFillColor(LIGHT)
        c.rect(15 * mm, y - 1.8 * mm, W - 30 * mm, 6 * mm, stroke=0, fill=1)
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(18 * mm, y, title)
        y -= 6.5 * mm
        for test, result, flag, unit, ref, method in rows:
            c.setFillColor(colors.black)
            row(c, y, [(COLS[0], "Helvetica", test), (COLS[1], "Helvetica-Bold", result), (COLS[2], "Helvetica", flag),
                       (COLS[3], "Helvetica", unit), (COLS[4], "Helvetica", ref), (COLS[5], "Helvetica-Oblique", method, 7.5)])
            y -= 5.6 * mm
        y -= 1.5 * mm
    return y


def draw(path: Path) -> None:
    p = PATIENT
    W, _ = A4
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle("Laboratory Report - " + p["name"])
    for page, sections in enumerate(PAGES, start=1):
        y = header(c, p)
        if page == 1:  # vitals and clinical history
            bmi = p["weight"] / (p["height"] / 100) ** 2
            c.setFont("Helvetica-Bold", 9.5)
            c.setFillColor(NAVY)
            c.drawString(18 * mm, y, "VITALS AND CLINICAL HISTORY")
            c.setFillColor(colors.black)
            y -= 5.5 * mm
            row(c, y, [(18 * mm, "Helvetica", f"Blood Pressure : {p['bp']} mmHg"), (75 * mm, "Helvetica", f"Weight : {p['weight']} kg"),
                       (115 * mm, "Helvetica", f"Height : {p['height']} cm"), (155 * mm, "Helvetica", f"BMI : {bmi:.1f} kg/m2")])
            y -= 5.5 * mm
            c.setFont("Helvetica", 9)
            c.drawString(18 * mm, y, "Clinical History : " + p["history"])
            y -= 9 * mm
        y = table(c, y, sections)
        last = page == len(PAGES)
        if last:  # interpretation
            c.setStrokeColor(colors.HexColor("#999999"))
            c.line(15 * mm, y, W - 15 * mm, y)
            y -= 5 * mm
            c.setFillColor(colors.black)
            c.setFont("Helvetica-Bold", 8.5)
            c.drawString(18 * mm, y, "Interpretation")
            c.setFont("Helvetica", 8)
            for note in ["Kidney function within normal limits (KDIGO category G1 A1).",
                         "The estimated filtration rate is calculated with the race-free CKD-EPI 2021 equation."]:
                y -= 4.2 * mm
                c.drawString(18 * mm, y, note)
        assert y > 32 * mm, f"page {page} overflows into the footer"
        footer(c, page, last)
        c.showPage()
    c.save()


def rasterize(pdf: Path, png: Path, scanned: Path) -> None:
    import pypdfium2 as pdfium

    images = [page.render(scale=300 / 72).to_pil().convert("RGB") for page in pdfium.PdfDocument(str(pdf))]
    images[0].save(png)  # page 1 holds every model input
    images[0].save(scanned, "PDF", resolution=300, save_all=True, append_images=images[1:])


if __name__ == "__main__":
    draw(HERE / "full_lab_report.pdf")
    rasterize(HERE / "full_lab_report.pdf", HERE / "full_lab_report.png", HERE / "full_lab_report_scanned.pdf")
    print(f"Written full_lab_report.pdf, full_lab_report.png and full_lab_report_scanned.pdf in {HERE}")
