# RenalSense: follow-up models and the 50:50 hybrid score

How the longitudinal (follow-up) models, the clinical assessment score and the hybrid score were
built, step by step. All numbers come from MIMIC-IV v3.1 and the runs saved in
`reports/full/followup/` and `reports/full/hybrid/`.

---

## 1. The idea in one paragraph

A patient's kidney function is followed over time. At each follow-up visit, RenalSense looks at
the patient's earlier tests and today's values, and gives two separate things:

1. **A machine-learning (ML) estimate** of the chance of a kidney outcome in the next year.
2. **A clinical assessment score**: how many recognised warning signs are present today.

These are combined half and half into one **hybrid score (0–100)**:

```
Final score = 0.5 × Clinical score + 0.5 × ML score
```

Two versions are built and compared: clinical + **ReLU neural network**, and clinical +
**XGBoost**.

---

## 2. Pipeline

```
MIMIC-IV lab results, diagnoses, blood pressure, body size
        │
        ▼
Creatinine → eGFR (CKD-EPI 2021, race-free)
        │
        ▼
Follow-ups: kidney tests at least 30 days apart
        │
        ▼
Strict cohort: 3+ follow-ups, no gap longer than 1 year
        │
        ▼
Prediction points: every follow-up from the 2nd one on
  inputs  = that visit + earlier follow-ups only
  outcome = what happened in the next 1 year
        │
        ├──► Clinical assessment score (12 rules)      ──┐
        │                                                ├─► Hybrid = 50% + 50%
        └──► ML model (ReLU or XGBoost, calibrated %)  ──┘
```

Code: `src/followup.py` (data and models), `src/clinical_score.py` (rules), `src/hybrid.py`
(combination and evaluation).

---

## 3. Data: follow-ups and the strict cohort

**Follow-up.** All creatinine tests of a patient are grouped by day (the day's median value).
A follow-up is a test day **at least 30 days after the previous follow-up**. Tests in between
(for example, daily tests during one hospital stay) do not count as new follow-ups.

**Strict cohort.** A patient is used only if:
- they have **at least 3 follow-ups** (repeated patients only), and
- **no gap between two consecutive follow-ups is longer than 1 year**.
A patient with any longer gap is left out completely.

| | Count |
|---|---|
| Patients with a kidney test | 295,011 |
| Patients with 2+ follow-ups | 150,310 |
| **Strict cohort (3+ follow-ups, every gap ≤ 1 year)** | **48,614 patients** |
| Follow-ups in the strict cohort | 474,067 |
| Prediction points | 280,616 |

**Prediction points.** From a patient's 2nd follow-up on, each follow-up is a prediction point
(at most 12 per patient, picked at random when there are more, so frequently tested patients do
not dominate).

Example, patient Ravi:

| Follow-up | Date | eGFR | Used as |
|---|---|---|---|
| 1 | Jan 2015 | 72 | history only |
| 2 | Mar 2015 | 66 | prediction point (history: visit 1) |
| 3 | Jul 2015 | 58 | prediction point (history: visits 1–2) |
| 4 | Dec 2015 | 51 | prediction point (history: visits 1–3) |

At visit 3, the model sees visits 1–3 and predicts what happens between Jul 2015 and Jul 2016.

---

## 4. Inputs

**History (11 inputs, from earlier follow-ups):** number of follow-ups, years followed, eGFR at
the previous follow-up, days since it, change since it, change per year, usual eGFR (median of
the follow-ups in the last 12 months), % change from the usual eGFR, best eGFR of the last
12 months, days since that best value, eGFR trend over all follow-ups (per year).

**Website inputs (17, what the form asks):** age, sex, creatinine, eGFR, BUN, albumin, sodium,
potassium, hemoglobin, systolic and diastolic blood pressure, BMI, weight, height, diagnosed
hypertension, diabetes, cardiovascular disease.

**Extra lab inputs (9):** chloride, bicarbonate, anion gap, hematocrit, glucose, phosphate,
calcium, HbA1c, urine protein (dipstick level).

Every lab value is the latest result at or before the visit (within 1 year).

Two input sets, so two models per task:
- **Lab model** = website + extra lab + history (37 inputs), for patients who have every value.
- **Website model** = website + history (28 inputs), for everyone else. It is also trained on
  copies of patients with optional values blanked, so empty form fields are handled properly.

Only 11.7% of prediction points have every lab-model input, so most users will use the website
model.

---

## 5. Outcomes (labels)

Measured in the **1 year after the visit**:

| Task | Who | Positive (1) | Negative (0) |
|---|---|---|---|
| **Onset** | eGFR ≥ 60 and no CKD at the visit | CKD within 1 year (eGFR < 60 lasting 90+ days, or a CKD diagnosis) | no CKD, and followed for the full year |
| **Progression** | CKD at the visit, not end-stage | eGFR 40% below its usual level of the previous 12 months (two low results 30+ days apart), or kidney failure / dialysis | neither, and followed at least 6 months |

**Unknown outcomes are never called negative.** A visit without enough follow-up after it is
left out:

| Task | Eligible visits | Left out (outcome unknown) | Used | Patients | Outcome rate |
|---|---|---|---|---|---|
| Onset | 175,886 | 97,268 | 78,618 | 19,178 | 18.7% |
| Progression | 86,170 | 26,162 | 60,008 | 11,011 | 14.1% |

Note: one eGFR below 60 is never taken as CKD; CKD needs persistence (90+ days) or a diagnosis.

---

## 6. Leakage prevention (how cheating is avoided)

- **Split by patient, not by visit.** 80% of patients for development, 20% for testing; all
  visits of a patient are on the same side (checked in code).
- **Only the past as input.** Every input uses data at or before the visit; results after the
  visit are used only to build the outcome.
- **Preprocessing fitted on development data only** (missing-value filling, scaling).
- **Tuning, thresholds and calibration** use only development patients, with patient-grouped
  cross-validation (3 folds). The test patients are used once, at the end.
- **No visit appears twice** (checked in code).
- **Same test patients** for every model, clinical score and hybrid.

---

## 7. The ML models

### ReLU neural network (PyTorch)
- Input → hidden layers with **ReLU** → one output (sigmoid probability).
- Tuned with Optuna. For onset (both input sets) and progression (lab set): 3 hidden layers of
  **128 → 64 → 32**, dropout 0.46, learning rate 0.00015, batch 256, class weighting on.
  Progression (website set): 2 layers of 64 → 32, dropout 0.43, learning rate 0.0016, batch 128.
- Adam optimiser with weight decay; binary cross-entropy loss (positive class weighted when
  class weighting is on); early stopping on a validation part of the training data
  (up to 300 epochs, patience 30). Seed 42.

### XGBoost
- Gradient-boosted decision trees, same inputs, same patients, same split.
- Tuned with Optuna (25 trials each). Example, onset lab model: 925 trees, depth 6, learning
  rate 0.014, row sampling 0.69, column sampling 0.73, class weighting on.

### Tuning
Optuna, maximising cross-validated F1 on development patients (patient-grouped 3-fold),
up to 25 trials or 15 minutes per model.

### Calibration
The raw model output is mapped to a real chance with **Platt scaling**, fitted on
out-of-fold development predictions. Calibrated Brier scores on test: 0.094–0.099 (onset),
0.083–0.085 (progression). So **S_ML = 100 × calibrated probability** is a real estimated chance
of the outcome.

---

## 8. The clinical assessment score (0–100)

This is an **exploratory, rule-based concern score**, informed by KDIGO guidance. It is **not an
official KDIGO score** and **not a probability**.

```
Clinical score = 100 × (criteria met) / (criteria that can be assessed)
```

| # | Criterion | Rule | Why |
|---|---|---|---|
| 1 | Reduced filtration | eGFR < 60 | KDIGO G3a–G5 (this visit only, not a CKD diagnosis) |
| 2 | Severely reduced | eGFR < 30 | KDIGO G4–G5, referral level |
| 3 | Recent fall | eGFR ≥ 20% below its usual 12-month level | monitoring criterion (KDIGO: confirm changes by repeat testing) |
| 4 | Rapid decline | trend falling > 5 per year | KDIGO definition of rapid progression |
| 5 | Proteinuria | urine protein ≥ 30 mg/dL (dipstick 1+) | marker of kidney damage (dipstick, not ACR) |
| 6 | Hyperkalemia | potassium > 5.5 | CKD complication |
| 7 | Acidosis | bicarbonate < 22 | KDIGO: treat metabolic acidosis |
| 8 | Anemia | Hb < 13 (men) / < 12 (women) | KDIGO anemia definition |
| 9 | High phosphate | phosphate > 4.5 | CKD mineral-bone disorder |
| 10 | Low albumin | serum albumin < 3.5 | protein loss, poor outcomes |
| 11 | Diabetes | diagnosis, or HbA1c ≥ 6.5% | leading cause of CKD |
| 12 | Hypertension | diagnosis, or BP ≥ 140/90 | CKD risk factor |

Sources: KDIGO 2024 CKD guideline, KDIGO 2012 anemia guideline, KDIGO 2021 blood pressure
guideline, ADA diabetes standards.

**Rules of the score**
- Every criterion counts equally (no invented point values).
- **Missing values are not normal:** a criterion with missing values is "not assessable" and is
  left out of both counts. The number of criteria assessed is reported with the score
  (median 11 of 12).
- The current eGFR is required; without it the score is not calculated.

**Clinical alert (separate from the score):** eGFR fell 20%+ (repeat the test), rapid decline,
eGFR < 30 (nephrology review), potassium ≥ 6.0 (urgent review). Alerts are always shown and are
**never hidden by a low ML score**.

Example: eGFR 42, fell 25%, trend −7/year, potassium 6.1, Hb 11 (man), diabetes, BP 150/85 →
7 of 8 assessable criteria met → **clinical score 87.5**, with 3 alerts.

---

## 9. The hybrid score

```
S_final = 0.50 × S_clinical + 0.50 × S_ML
```

Example: clinical score 60, ML probability 30% → 0.5 × 60 + 0.5 × 30 = **45 / 100**.
This is a **decision score of 45/100, not a 45% chance**.

- Two hybrids: clinical + ReLU, clinical + XGBoost.
- If either part is missing, the final score is **not calculated** (no zero filled in, weights
  not changed).
- The decision threshold for each hybrid is chosen on development patients (best F1).
- **Bands** (exploratory, project-specific, set from that threshold T):
  lower concern < T/2, moderate T/2–T, high T–(100+T)/2, very high above.

How well the bands separate outcomes (test patients, lab model with XGBoost):

| Band | Onset: outcome rate | Progression: outcome rate |
|---|---|---|
| Lower concern | 4.3% | 3.6% |
| Moderate | 16.2% | 11.6% |
| High | 56.4% | 44.5% |
| Very high | 92.8% | 75.5% |

---

## 10. Results (held-out test patients)

Thresholds chosen on development patients; 95% intervals resample test patients.

**Onset** (15,745 test visits, 3,836 patients)

| Score | F1 | ROC-AUC (95% CI) | Precision | Recall | Specificity |
|---|---|---|---|---|---|
| Clinical score alone | 0.376 | 0.652 (0.637–0.668) | 0.257 | 0.701 | 0.539 |
| Baseline: eGFR + its change | 0.510 | 0.794 | 0.447 | 0.595 | 0.832 |
| ReLU alone (lab) | 0.607 | 0.871 (0.860–0.882) | 0.575 | 0.642 | 0.892 |
| **Hybrid: clinical + ReLU (lab)** | 0.594 | 0.852 (0.840–0.864) | 0.580 | 0.609 | 0.900 |
| XGBoost alone (lab) | **0.628** | **0.884** (0.874–0.894) | 0.591 | 0.670 | 0.895 |
| **Hybrid: clinical + XGBoost (lab)** | 0.612 | 0.862 (0.851–0.874) | 0.573 | 0.656 | 0.889 |

**Progression** (12,146 test visits, 2,203 patients)

| Score | F1 | ROC-AUC (95% CI) | Precision | Recall | Specificity |
|---|---|---|---|---|---|
| Clinical score alone | 0.413 | 0.750 (0.729–0.771) | 0.356 | 0.492 | 0.862 |
| Baseline: eGFR + its change | 0.428 | 0.719 | 0.441 | 0.415 | 0.918 |
| ReLU alone (lab) | 0.524 | 0.845 (0.828–0.860) | 0.503 | 0.546 | 0.916 |
| **Hybrid: clinical + ReLU (lab)** | 0.521 | 0.823 (0.805–0.842) | 0.499 | 0.545 | 0.915 |
| XGBoost alone (lab) | **0.531** | **0.853** (0.836–0.868) | 0.530 | 0.532 | 0.927 |
| **Hybrid: clinical + XGBoost (lab)** | 0.520 | 0.825 (0.807–0.842) | 0.495 | 0.548 | 0.913 |

Website-model results are within about 0.01 of these (full tables in
`reports/full/hybrid/hybrid_report.md`, with confusion matrices).

**What the results show**
1. Both hybrids are much better than the clinical score alone and the simple baselines.
2. Each hybrid is slightly below its ML model alone (about 0.02 lower ROC-AUC).
3. XGBoost-based scores are slightly ahead of ReLU-based ones, but the 95% intervals overlap.

**Is 50:50 the best weighting?** No. A sensitivity check (not used to choose anything) shows that
more weight on the clinical score lowers ROC-AUC (onset, XGBoost: 0.884 at 0%, 0.862 at 50%,
0.652 at 100% clinical). 50:50 is kept as the project's design choice because the clinical part
makes the score explainable with recognised warning signs; the trade-off is reported openly.

---

## 11. Tests

`python -m pytest tests` (18 tests) and `python -m pytest backend/tests` (25 tests), all passing.

| Area | What is checked |
|---|---|
| Clinical rules | each rule switches at its boundary; women/men anemia limits |
| Score maths | score = criteria met / assessable × 100 |
| Missing / invalid values | missing values are "not assessable", not normal; no eGFR → no score |
| eGFR % change | correct values; invalid inputs give no result |
| Follow-ups | 30-day spacing; history uses only earlier visits |
| No future data | the latest-value lookup never takes a result after the visit |
| Labels | positive, negative and unknown outcomes; progression needs a confirmed drop |
| Patient split | no patient on both sides; same split every run |
| Model inference | exported ReLU network gives the same output as PyTorch; saved XGBoost gives the same predictions |
| Calibration | stays between 0 and 1 and never reorders patients |
| 50:50 formula | 60 and 30 give 45; missing part → no score |
| Interpretation | bands, alerts kept when ML is low, disclaimer |

---

## 12. How to run

From the `FYP` folder, with the project Python environment:

```
python -m src.followup --config configs/full.yaml   # follow-up models + tuning   (~2 hours, GPU)
python -m src.hybrid   --config configs/full.yaml   # clinical score + hybrids     (~35 minutes)
python -m pytest tests                              # tests
```

Settings: `configs/full.yaml` (section `followup`).

| Output | Where |
|---|---|
| Follow-up model results | `reports/full/followup/followup_report.md` |
| Hybrid results, rules, limitations | `reports/full/hybrid/hybrid_report.md` |
| Models for the website | `backend/model/hybrid/` (ReLU networks, XGBoost models, `hybrid.json` with thresholds and bands) |

---

## 13. Limitations

- The clinical score is an exploratory concern measure, not a validated risk score; the hybrid
  is therefore an exploratory decision score, not a probability and not clinically validated.
- Data from one hospital (MIMIC-IV); results are internal (held-out patients), not external.
  Patients were split at random, not by time.
- The strict cohort includes only patients who were tested repeatedly, so it is not a random
  sample of all patients.
- Urine protein is a dipstick result; the albumin-to-creatinine ratio was not used.
- Outcomes come from hospital lab results and diagnosis codes, which can be incomplete.
- ReLU tuning had few trials within the time limit (4–16), so it may be under-tuned.

## 14. Not done yet

- Showing the hybrid scores, both parts, alerts and eGFR history on the website.
- Routing on the website: all lab values present → lab model, otherwise website model.
- Storing every test with its date, so a user's own follow-ups feed the model.
