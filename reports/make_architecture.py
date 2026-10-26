"""Draws the RenalSense architecture diagram: python reports/make_architecture.py"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent / "architecture.png"

LAYERS = [
    ("1. Data", "#e8eef7", "#2b4c7e", [
        ("MIMIC-IV v3.1", "labs, patients, admissions,\ndiagnoses, BP/BMI (CSV)"),
        ("Data pipeline", "ingest · eGFR (CKD-EPI 2021)\nlabels · cohorts · features"),
        ("Follow-up builder", "tests 30 days–1 year apart\nstrict, repeated patients"),
    ]),
    ("2. Machine learning (GPU)", "#eaf5ee", "#21654a", [
        ("ReLU neural network", "PyTorch, class weighting,\nearly stopping"),
        ("XGBoost", "gradient-boosted trees\n(comparison model)"),
        ("Tuning & validation", "Optuna · patient-wise 80/20\ncross-validation · calibration"),
    ]),
    ("3. Backend server (FastAPI)", "#fdf3ec", "#a04d22", [
        ("API", "sign up / log in, profile,\nassessments, report upload"),
        ("Model runner", "stage · 1-year risk ·\nexact SHAP explanation"),
        ("Report reader", "PDF text + OCR (photos)\nunit conversion"),
        ("Database (SQLite)", "users · sessions ·\nassessments"),
    ]),
    ("4. Website (React)", "#f4eefa", "#5b3a87", [
        ("Account pages", "login, sign up,\nreset password"),
        ("New assessment", "enter values or\nupload a report"),
        ("Results", "stage, risk, Understand My\nResults, risk factors"),
        ("History & performance", "compare visits,\nmodel test results"),
    ]),
]
PLANNED = "Next: clinical score (0–100) + hybrid 50% clinical + 50% ML (ReLU / XGBoost) · lab/website model routing · store every test with its date"

fig, ax = plt.subplots(figsize=(14, 11))
ax.set_xlim(0, 14)
ax.set_ylim(0, 11.6)
ax.axis("off")
ax.text(7, 11.2, "RenalSense — system architecture", ha="center", fontsize=18, weight="bold", color="#201c18")

row_h, top = 2.25, 10.6
centers = []
for i, (title, fill, edge, boxes) in enumerate(LAYERS):
    y = top - i * (row_h + 0.35)
    ax.add_patch(FancyBboxPatch((0.3, y - row_h), 13.4, row_h, boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc=fill, ec=edge, lw=1.5))
    ax.text(0.55, y - 0.3, title, fontsize=12.5, weight="bold", color=edge, va="center")
    n = len(boxes)
    w = (12.8 - 0.3 * (n - 1)) / n
    for j, (name, desc) in enumerate(boxes):
        x = 0.6 + j * (w + 0.3)
        ax.add_patch(FancyBboxPatch((x, y - row_h + 0.2), w, 1.45, boxstyle="round,pad=0.02,rounding_size=0.1",
                                    fc="white", ec=edge, lw=1))
        ax.text(x + w / 2, y - row_h + 1.33, name, ha="center", fontsize=11, weight="bold", color="#201c18")
        ax.text(x + w / 2, y - row_h + 0.72, desc, ha="center", va="center", fontsize=9.3, color="#443d33")
    centers.append(y)

for i in range(len(centers) - 1):
    y1, y2 = centers[i] - row_h, centers[i + 1]
    ax.add_patch(FancyArrowPatch((7, y1 - 0.02), (7, y2 + 0.02), arrowstyle="-|>", mutation_scale=18, lw=1.8, color="#5a5142"))
labels = ["features for training", "saved models (JSON)", "HTTP API (/api)"]
for i, text in enumerate(labels):
    ax.text(7.2, centers[i] - row_h - 0.18, text, fontsize=9, color="#5a5142", va="center")

ax.text(7, 0.25, PLANNED, ha="center", fontsize=9.5, style="italic", color="#7d715a")
fig.savefig(OUT, dpi=160, bbox_inches="tight", facecolor="white")
print(OUT)
