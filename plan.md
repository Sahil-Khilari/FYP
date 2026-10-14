# Project Plan: CKD Prediction on MIMIC-IV v2.2

**Status:** the demo pipeline (phases P0 and P2–P5) is implemented and runs. Results are in `reports/demo_report.md`.
**Run it:** from this folder, `C:\Users\khila\.venvs\fyp-ckd\Scripts\python.exe -m src.run --config configs/demo.yaml`
**Data in hand:** MIMIC-IV v2.2 *demo* (100 patients) in `mimic-iv-clinical-database-demo-2.2/`.
**Companion document:** `readme.md` (dataset reference).

All numbers in this plan were measured directly from the demo files.

---

## 1. Goal and scope

Build a machine-learning pipeline for chronic kidney disease (CKD) with three prediction tasks:

| Task | Question | Type |
|---|---|---|
| **A. Stage** | Which CKD stage is this patient in? | 3-class classification |
| **B. Onset** | Will a patient with normal kidney function develop CKD later? | Binary classification |
| **C. Progression** | Will a CKD patient get significantly worse? | Binary classification |

**What the demo is for.** The demo has only 100 patients. That is enough to build and debug every step of the pipeline, and far too little to prove a model works. Any accuracy number from the demo is a "does the code run" check, not a result to report.

**What the ReLU model is for.** A small PyTorch neural network with ReLU activations is the test model. It is not the final model. The final model is chosen later, on the full dataset (section 11, phase P7). Section 8 explains in detail how it is built, trained and used.

---

## 2. MIMIC-IV for beginners

### 2.1 What the dataset is
MIMIC-IV is de-identified hospital records from Beth Israel Deaconess Medical Center in Boston. Each table is a compressed CSV file (`.csv.gz`). pandas, DuckDB and Polars can all read these directly without unzipping.

There are two folders (called modules):

- **`hosp`**: data from the whole hospital. Admissions, lab tests, diagnoses, medications.
- **`icu`**: data from the intensive care unit only. Minute-by-minute vital signs, fluids, procedures.

CKD is a long-term disease, so most of what this project needs is in `hosp`.

### 2.2 The three ID levels

```
subject_id   one patient
   └── hadm_id   one hospital admission (a patient can have many)
          └── stay_id   one ICU stay inside an admission (an admission can have 0, 1 or more)
```

- `subject_id` links everything about one person.
- `hadm_id` links everything about one hospital visit. It can be empty: 28,420 of the 107,727 lab rows in the demo have no `hadm_id`, because the test was done outside an admission (for example at an outpatient clinic). These rows are valuable for CKD, so keep them.
- `stay_id` is used only by ICU tables.

### 2.3 Dictionary tables and `itemid`
Event tables store a number (`itemid`) instead of a name. A dictionary table tells you what the number means.

| Event table | Dictionary | Example |
|---|---|---|
| `labevents` | `d_labitems` | itemid 50912 = Creatinine (blood) |
| ICU event tables | `d_items` | itemid → vital sign or fluid name |
| `diagnoses_icd` | `d_icd_diagnoses` | N183 (version 10) = CKD stage 3 |

For diagnoses, always match on **both** `icd_code` and `icd_version`. The demo is about half ICD-9 (2,193 rows) and half ICD-10 (2,313 rows), and the same disease has a different code in each version.

### 2.4 Shifted dates and age
To protect privacy, every patient's dates are shifted into the future (years 2100–2200), by a different amount for each patient.

- Time gaps **within one patient** are real. "This test was 95 days after that one" is correct.
- Dates **across patients** cannot be compared.
- Age at any event: `anchor_age + (year of event − anchor_year)`.
- Patients older than 89 are all recorded as 91.

### 2.5 `value`, `valuenum`, `valueuom`
- `value`: the result as text. It can be a number or a word such as "NEG".
- `valuenum`: the result as a number. Empty when the result is not numeric.
- `valueuom`: the unit, for example mg/dL.

Use `valuenum` for modelling, and check the unit first.

### 2.6 Row grain
"Row grain" means what one row represents. In `patients`, one row is one patient. In `labevents`, one row is one test result. If you join a per-patient table to a per-test table, you get one row per test, not per patient.

The rule for this project: **summarize event tables first (for example, mean creatinine per patient), then join.** The final table for the model has exactly one row per patient (or one per patient and prediction time).

---

## 3. Table guide

Legend: ★ core for CKD, ◐ useful extra, ○ not needed for now.

### 3.1 `hosp` module

| | Table | Demo rows | What it holds | Key columns for this project |
|---|---|---:|---|---|
| ★ | `patients` | 100 | One row per patient | `subject_id`, `gender`, `anchor_age`, `anchor_year`, `dod` (death date) |
| ★ | `admissions` | 275 | One row per hospital visit | `hadm_id`, `admittime`, `dischtime`, `admission_type`, `race`, `hospital_expire_flag` |
| ★ | `diagnoses_icd` | 4,506 | Billed diagnoses per admission | `hadm_id`, `seq_num` (rank), `icd_code`, `icd_version` |
| ★ | `d_icd_diagnoses` | 109,775 | Names of diagnosis codes | `icd_code`, `icd_version`, `long_title` |
| ★ | `labevents` | 107,727 | Every lab test result | `itemid`, `charttime`, `valuenum`, `valueuom`, `flag`, `hadm_id` |
| ★ | `d_labitems` | 1,622 | Names of lab tests | `itemid`, `label`, `fluid`, `category` |
| ★ | `omr` | 2,964 | Blood pressure, weight, height, BMI | `chartdate`, `result_name`, `result_value` |
| ◐ | `procedures_icd` | 722 | Billed procedures (includes dialysis) | `icd_code`, `icd_version`, `chartdate` |
| ◐ | `d_icd_procedures` | 85,257 | Names of procedure codes | `icd_code`, `icd_version`, `long_title` |
| ◐ | `prescriptions` | 18,087 | Medicines ordered | `drug`, `starttime`, `stoptime`, `route` |
| ○ | `pharmacy` | 15,306 | Pharmacy details of prescriptions | |
| ○ | `emar` | 35,835 | Medicines actually given | |
| ○ | `emar_detail` | 72,018 | Dose details for `emar` | |
| ○ | `poe` | 45,154 | Doctor's orders | |
| ○ | `poe_detail` | 3,795 | Extra order details | |
| ○ | `microbiologyevents` | 2,899 | Infection cultures | |
| ○ | `drgcodes` | 454 | Billing groups | |
| ○ | `hcpcsevents` | 61 | Billed services | |
| ○ | `d_hcpcs` | 89,200 | Names of service codes | |
| ○ | `transfers` | 1,190 | Ward-to-ward moves | |
| ○ | `services` | 319 | Clinical service in charge | |
| ○ | `provider` | 40,508 | Anonymous provider IDs | |

### 3.2 `icu` module

| | Table | Demo rows | What it holds |
|---|---|---:|---|
| ◐ | `icustays` | 140 | One row per ICU stay: `stay_id`, `intime`, `outtime`, `los` |
| ◐ | `chartevents` | 668,862 | Charted vital signs and observations |
| ◐ | `outputevents` | 9,362 | Outputs, including urine volume |
| ◐ | `d_items` | 4,014 | Names for ICU `itemid` values |
| ○ | `inputevents` | 20,404 | IV fluids and drugs given |
| ○ | `ingredientevents` | 25,728 | Ingredients of the inputs |
| ○ | `procedureevents` | 1,468 | ICU procedures |
| ○ | `datetimeevents` | 15,280 | Events whose value is a date |
| ○ | `caregiver` | 15,468 | Anonymous caregiver IDs |

ICU tables are optional. All 100 demo patients have an ICU stay, but in the full dataset most patients do not (73,181 ICU stays across 299,712 patients), so ICU features would be missing for them. It also means the demo patients are sicker than a typical hospital population.

---

## 4. CKD background

### 4.1 Definition
CKD means the kidneys have worked poorly **for at least 3 months**. The main measure is **eGFR** (estimated glomerular filtration rate): roughly, how much blood the kidneys clean per minute. Lower is worse. The international guideline (KDIGO) defines CKD as eGFR below 60 lasting 90 days or more, or other signs of kidney damage such as protein in the urine.

The 90-day rule matters. A hospital patient can have a sudden, temporary drop in kidney function called acute kidney injury (AKI). One low reading is not CKD.

### 4.2 Stages

| Stage | eGFR (mL/min/1.73 m²) | Meaning |
|---|---|---|
| G1 | ≥ 90 | Normal (CKD only if other damage is present) |
| G2 | 60–89 | Mildly reduced |
| G3a | 45–59 | Mild to moderate |
| G3b | 30–44 | Moderate to severe |
| G4 | 15–29 | Severe |
| G5 | < 15 | Kidney failure |

### 4.3 Computing eGFR
The demo has **no eGFR lab item**, so it must be calculated from blood creatinine (itemid 50912) with the CKD-EPI 2021 equation, which does not use race:

```
eGFR = 142 × min(Scr/κ, 1)^α × max(Scr/κ, 1)^(−1.200) × 0.9938^age × (1.012 if female)

Scr = creatinine in mg/dL
κ   = 0.7 (female) or 0.9 (male)
α   = −0.241 (female) or −0.302 (male)
```

### 4.4 Diagnosis codes

| Group | ICD-9 | ICD-10 |
|---|---|---|
| CKD | 585.x, 403.x, 404.x | N18.x, I12.x, I13.x, E10.22, E11.22 |
| End-stage kidney disease / dialysis | 585.6, V45.11 | N18.6, Z99.2 |
| Acute kidney injury (AKI) | 584.x | N17.x |

In the files, codes are stored without the dot (`N183`, `5853`).

### 4.5 What the demo contains

| Measure | Patients (of 100) |
|---|---:|
| CKD by diagnosis code | 26 |
| CKD by lab rule (eGFR < 60, readings ≥ 90 days apart) | 20 |
| Both | 15 |
| **Either (the label used in this project)** | **31** |
| AKI code | 35 |
| AKI and a CKD code (585/N18) | 20 |

Codes and labs disagree for 16 patients. That is normal: codes are written for billing, and labs can miss patients with too few readings. Using both is the reason for the "labs first, codes as backup" label.

---

## 5. Label definitions

**CKD-positive** = meets the lab rule (two eGFR readings below 60 at least 90 days apart) **or** has a CKD diagnosis code.

**Index time** = the moment the model makes its prediction. Features come from before it. Outcomes come from after it.

### Task A: Stage
- **Who:** CKD-positive patients (31 in the demo).
- **Label:** the median eGFR over the observation window, mapped to a stage. A dialysis or end-stage code forces the highest class.
- **Classes:** merged into three, because the demo has too few per stage.

| Class | Stages | Demo patients |
|---|---|---:|
| Mild | G1–G2 | 8 |
| Moderate | G3a–G3b | 13 |
| Severe | G4–G5 | 10 |

- **Caution:** the label is computed from creatinine, so creatinine and eGFR cannot be input features for this task. Otherwise the model only re-does the formula. The useful question is whether the *other* data (blood urea nitrogen (BUN), electrolytes, hemoglobin, blood pressure, comorbidities) can predict the stage.

### Task B: Onset
- **Index time:** discharge from the first admission, so that admission's labs and diagnosis codes can be used.
- **Who:** median eGFR up to the index time ≥ 60, and not CKD-positive by then.
- **Positive:** becomes CKD-positive within the horizon (1 year in the demo; 1–2 years on full data). Patients without a full horizon of follow-up are left out unless they are positive.
- **Features:** only data up to the index time.
- **Demo count:** 20 eligible patients, **1 positive**. No model can be trained on one positive, so the pipeline builds the cohort and features and then skips training for this task.

### Task C: Progression
- **Index time:** the first time the patient qualifies as CKD-positive.
- **Who:** CKD-positive patients who are not already end-stage at the index time, with at least 180 days of follow-up (or a progression event).
- **Baseline:** median eGFR in the year up to the index time.
- **Positive:** within 1 year, an eGFR drop of 40% or more from baseline, confirmed by another low reading at least 30 days later, **or** a new dialysis / end-stage code dated after the index time.
- **Demo count:** 12 eligible, **2 positives**. Enough to run 2-fold cross-validation, nothing more.

### Leakage rules (apply to all tasks)
"Leakage" is when the model sees information that reveals the answer. It gives results that look excellent and are worthless.

1. Any data used to build a label is never an input feature for that task.
2. For tasks B and C, nothing recorded after the index time is used.
3. Diagnosis codes belong to a whole admission and are only final at discharge. Treat them as known at `dischtime`, not at `admittime`.
4. Kidney-specific codes and dialysis records are never inputs for tasks B and C.
5. All of one patient's data stays in the same split (section 7.4).

---

## 6. Features

One row per patient (task A) or per patient and index time (tasks B and C).

### 6.1 Demographics
- Age at index time, sex.
- Race is kept for fairness checks only and is not a model input.

### 6.2 Blood labs
Coverage in the demo is excellent for the main kidney panel.

| Lab | itemid | Rows | Patients | Why it matters for CKD |
|---|---:|---:|---:|---|
| Creatinine | 50912 | 3,003 | 100 | Basis of eGFR |
| Urea nitrogen (BUN) | 51006 | 2,974 | 100 | Waste product cleared by kidneys |
| Potassium | 50971 | 3,022 | 100 | Rises when kidneys fail |
| Sodium | 50983 | 3,007 | 100 | Fluid balance |
| Chloride | 50902 | 2,981 | 100 | Acid-base balance |
| Bicarbonate | 50882 | 2,863 | 100 | Falls in CKD (acidosis) |
| Anion gap | 50868 | 2,860 | 100 | Acid-base balance |
| Hemoglobin | 51222 | 2,787 | 100 | CKD causes anemia |
| Hematocrit | 51221 | 2,913 | 100 | Anemia |
| Glucose | 50931 | 2,711 | 100 | Diabetes is the top cause of CKD |
| Phosphate | 50970 | 2,337 | 100 | Rises in CKD |
| Calcium, total | 50893 | 2,377 | 99 | Bone-mineral disorder |
| Albumin | 50862 | 625 | 80 | Nutrition, protein loss |
| HbA1c | 50852 | 117 | 44 | Long-term diabetes control |

For each lab, per patient, within the allowed time window: **first, last, minimum, maximum, mean, count, and slope** (trend over time). Also the BUN-to-creatinine ratio.

### 6.3 Urine labs (sparse)
| Lab | itemid | Patients | Note |
|---|---:|---:|---|
| Urine protein | 51492 | 86 | 164 of 339 results are words ("NEG", "TR"); convert to ordered levels |
| Urine creatinine | 51082 | 35 | |
| Urine albumin/creatinine ratio | 51070 | 8 | Clinically important, but too rare in the demo |
| Parathyroid hormone | 50965 | 9 | Too rare in the demo |
| Uric acid | 51007 | 8 | Too rare in the demo |

Urine protein is the only one usable in the demo. The others are worth re-checking on the full dataset.

### 6.4 Body measurements (`omr`)
| `result_name` | Rows | Processing |
|---|---:|---|
| Blood Pressure | 866 | Text like "120/80"; split into systolic and diastolic |
| Weight (Lbs) | 941 | Convert to kg |
| BMI (kg/m2) | 773 | Use as is |
| Height (Inches) | 378 | Convert to cm |

### 6.5 Other conditions (from diagnosis codes)
Yes/no flags: hypertension, diabetes, heart failure, cardiovascular disease, history of AKI. Target-related kidney codes are excluded according to the leakage rules.

### 6.6 Medicines (`prescriptions`)
Yes/no flags by matching drug names: ACE inhibitors and ARBs (kidney-protective blood pressure drugs), diuretics, SGLT2 inhibitors, NSAIDs (can harm kidneys).

### 6.7 Hospital use
Number of previous admissions, any ICU stay, total days in hospital.

### 6.8 Missing-value flags
For each sparse feature, an extra yes/no column: "was this ever measured?" In hospital data, whether a test was ordered is itself informative.

---

## 7. Preprocessing pipeline

### 7.1 Ingest
- Read each `.csv.gz` with explicit column types. Keep IDs as integers, not decimals.
- Parse timestamps.
- Log row and column counts for each table and compare them with section 3.
- Verify the files against `SHA256SUMS.txt`.

### 7.2 Clean
- Use numeric `valuenum` only. Confirm each lab has a single unit (true in the demo for every core lab).
- Set impossible values to missing instead of deleting the row, for example creatinine ≤ 0 or > 25 mg/dL.
- Do not delete repeated measurements. They are real and clinically meaningful.
- Parse blood pressure text. Map urine protein words to ordered levels.

### 7.3 Build the patient table
1. Compute age and eGFR for every creatinine row.
2. Build the cohort and index time for each task.
3. Filter events to the allowed time window.
4. Aggregate each event table to one row per patient.
5. Join everything on `subject_id`. Check the row count equals the cohort size.

### 7.4 Split
- **Always split by patient.** In the demo, 48 patients have more than one admission, and one has 20. If one patient's admissions land in both train and test, the model is tested on someone it has already seen.
- With 100 patients, a single train/test split is too unstable. Use **repeated stratified k-fold cross-validation** (for example 5 folds, repeated 10 times). "Stratified" keeps the class balance equal across folds.

### 7.5 Impute and scale
- Missing values: fill with the median, plus the missing-value flag from section 6.8.
- Scale numeric features (standard or robust scaling). Neural networks train poorly on unscaled inputs.
- **Fit the imputer and scaler on the training fold only**, then apply them to the validation fold. Fitting on all data is a form of leakage.

### 7.6 Class imbalance
Use a weighted loss so the rare class counts more. No synthetic oversampling in the demo; there are too few examples to copy from.

---

## 8. The ReLU model: how it is built, trained and used

**Role in the project:** the ReLU network is the test model. It proves the pipeline works end to end and gives a first neural-network result. It is not the final model; that choice is made on the full dataset (section 11, phase P7).

**Where it lives:** `src/models.py`. The class `ReluNet` is the network. The class `ReluMLPClassifier` trains it and makes predictions. Its settings are in the `mlp` section of `configs/demo.yaml`.

### 8.1 What ReLU is

A neural network is a chain of layers. Each layer multiplies its inputs by a set of numbers (weights), adds them up, and passes the result on. If that were all, the whole network could only draw straight-line relationships, however many layers it had.

An activation function between the layers fixes that. ReLU ("rectified linear unit") is the simplest one in common use:

```
ReLU(x) = max(0, x)
```

A negative number becomes 0; a positive number passes through unchanged. That small bend is enough to let the network learn curved relationships, for example "phosphate only matters once kidney function is already low".

It is used here because it is the standard default: fast to compute, and it trains reliably.

### 8.2 The network

```
input features
   -> Linear(32) -> ReLU -> Dropout(0.3)
   -> Linear(16) -> ReLU
   -> output layer
```

| Part | What it does |
|---|---|
| Input | One number per feature for one patient |
| Linear(32) | First hidden layer: 32 units, each a weighted sum of all inputs |
| ReLU | Sets negative results to 0 |
| Dropout(0.3) | During training only, switches off a random 30% of the 32 units at each step, so the network cannot lean on any single one. This reduces memorizing |
| Linear(16) -> ReLU | Second hidden layer: 16 units |
| Output layer | Turns the 16 values into the prediction (section 8.4) |

The network is small on purpose: a few thousand weights in total. A large network would memorize 100 patients instantly.

### 8.3 What goes in

The network never sees raw hospital records. It sees the one-row-per-patient feature table from section 6, after the preparation in section 7:

1. **Feature table:** 112 features for the stage task, 127 for onset and progression. The stage task has fewer because creatinine and eGFR are removed (its label is calculated from them).
2. **Missing values:** each gap is filled with the median of that feature, and an extra yes/no column records that the value was missing.
3. **Scaling:** every column is rescaled to mean 0 and spread 1. Without this, a feature with large numbers (glucose, around 100) would drown out one with small numbers (creatinine, around 1).

Steps 2 and 3 are calculated from the training patients only, then applied to the others (section 5, leakage rules).

### 8.4 What comes out

One separate network is trained for each task. They share nothing.

| Task | Output layer | Turned into a probability by | Final prediction |
|---|---|---|---|
| A. Stage | 3 values, one per class | Softmax: the three become probabilities that add up to 1 | The class with the highest probability |
| B. Onset | 1 value | Sigmoid: becomes one probability between 0 and 1 | "Develops CKD" if 0.5 or above |
| C. Progression | 1 value | Sigmoid | "Progressed" if 0.5 or above |

The probabilities, not just the final class, are kept. ROC-AUC, PR-AUC and calibration (section 9) are all calculated from them.

### 8.5 How it learns

Training repeats one cycle: predict, measure the error, adjust the weights to shrink the error.

**The error measure (loss).**

| Task | Loss | Class weighting |
|---|---|---|
| A. Stage | Cross-entropy | Each class is weighted so that rare classes count as much as common ones |
| B. Onset, C. Progression | Binary cross-entropy | Positive patients are weighted by (number of negatives / number of positives) |

The weighting matters because the classes are uneven. In the synthetic onset task only 7% of patients are positive. Without weighting, the network could reach 93% accuracy by always answering "no CKD".

**The optimizer.** Adam, with learning rate 0.001 and weight decay 0.0001. The learning rate sets the size of each adjustment. Weight decay gently pulls weights towards zero, which also reduces memorizing.

**Batches.** The training patients are fed in groups of 128, reshuffled every round. When there are 128 or fewer (always the case in the demo), they all go in as one group.

**Epochs and early stopping.** One pass over all training patients is an epoch.

1. Before training, 20% of the training patients are set aside as a validation group, keeping the class mix the same.
2. After each epoch, the loss is measured on that group.
3. Training stops when the validation loss has not improved for 30 epochs in a row, or at 300 epochs.
4. The weights from the best epoch are restored. The later, worse ones are thrown away.

This validation group comes out of the training data. It is never the fold or test set the model is scored on.

If there are too few patients to set any aside (the demo progression task trains on about 6), there is no early stopping and the network trains for a fixed 100 epochs.

**Reproducibility.** Every random choice (starting weights, dropout, shuffling, the validation split) is driven by a fixed seed, so a rerun gives the same numbers.

### 8.6 How many times it is trained

A fresh network is trained from scratch for every fold. Nothing carries over from one to the next.

| Run | Task | Networks trained | Trained on | Scored on |
|---|---|---|---|---|
| Demo | Stage | 50 (5 folds x 10 repeats) | about 25 patients each | about 6 held-out patients each |
| Demo | Onset | 0 | Only 1 positive patient, so no split is possible | |
| Demo | Progression | 20 (2 folds x 10 repeats) | 6 patients each | 6 held-out patients each |
| Synthetic | Each task | 10 (5 folds x 2 repeats) for cross-validation, then 1 final | 80% of the patients | Folds, then the 20% test set once |

The trained networks are not saved to disk. They exist while the pipeline runs, and the reports keep their scores.

### 8.7 What it is compared against

Three other models are trained on exactly the same patients and scored the same way:

- **XGBoost:** gradient-boosted decision trees, usually the strongest model for table-shaped medical data. Kept small here (100 trees, depth 2).
- **Naive Bayes** (Gaussian): a very simple probabilistic model that assumes the features are independent of each other.
- **Majority-class dummy:** always predicts the most common class. It is a floor: any real model must beat it.

### 8.8 Results so far

**On the real demo (100 patients).** Full report: `reports/demo_report.md`.

| Task | Patients | ReLU result | Reading |
|---|---|---|---|
| Stage | 31 | F1 0.297 on held-out patients, 0.719 on its own training patients | Heavy overfitting: it memorizes. Expected with 112 features and 31 patients |
| Onset | 20 | Not trained | Only 1 positive patient |
| Progression | 12 | ROC-AUC 0.880 | Noise: only 2 positive patients |

The demo proves the code runs. It says nothing about how good the model is.

**On the synthetic data (10,000 patients).** Full report: `reports/synthetic/synthetic_report.md`. Scores are on the held-out test patients, which the model never saw.

| Task | Trained on | Tested on | ReLU ROC-AUC | ReLU F1 | XGBoost ROC-AUC | XGBoost F1 |
|---|---:|---:|---:|---:|---:|---:|
| Stage | 2,064 | 516 | 0.902 | 0.759 | 0.920 | 0.768 |
| Onset | 1,634 | 409 | 0.908 | 0.494 | 0.966 | 0.649 |
| Progression | 896 | 225 | 0.743 | 0.425 | 0.804 | 0.515 |

- The network learns properly at this scale: it typically stops after 40 to 50 epochs, and on the stage task its test score matches its cross-validation score.
- XGBoost matches or beats it on every task.
- On onset and progression the network starts to overfit if left running: its validation loss climbs again after the best epoch. Early stopping rolls it back to that best epoch.
- These scores show the model learned the rules of the synthetic generator. They do not show it works on real patients (section 14).

### 8.9 Pass criteria for the smoke test

- Runs from raw files to metrics with one command.
- Training loss goes down in every fold.
- No NaN values anywhere.
- No patient appears in both train and validation.
- All metrics in section 9 are produced for every task that can be trained.

All of these pass on both the demo and the synthetic run.

### 8.10 What the ReLU model does not do yet

- **No tuning.** The layer sizes, dropout and learning rate are first guesses. Nothing has been searched or optimized.
- **No saved model.** It cannot be reloaded to predict for a new patient without retraining.
- **Summaries, not timelines.** It sees each lab as a handful of summary numbers (first, last, mean, trend), not as the full sequence of readings over time. A sequence model could use more of the information (section 11, phase P7).
- **No explanation of predictions.** Which features drive a prediction is not analysed yet (section 9.3).

---

## 9. Evaluation

### 9.1 Metrics

**Binary tasks (B, C):**
- AUROC: how well the model ranks positives above negatives (0.5 = chance, 1.0 = perfect).
- AUPRC: similar, but more honest when positives are rare.
- Sensitivity (share of true cases caught) and specificity (share of healthy correctly cleared) at a chosen threshold.
- F1 score.
- Calibration: Brier score and a reliability plot. Checks whether a predicted "30% risk" really happens about 30% of the time.

**Stage task (A):**
- Macro-F1 and balanced accuracy (both treat the three classes equally).
- Confusion matrix.
- Quadratic weighted kappa: stages are ordered, so predicting "moderate" for a "severe" patient is a smaller error than predicting "mild". This metric accounts for that.

### 9.2 Reporting
- Mean ± standard deviation across folds.
- Bootstrap confidence intervals.
- Subgroup results by sex and age band.
- The model, the baselines and the dummy side by side in one table.

### 9.3 Explainability
Permutation importance or SHAP values to show which features drive predictions. Reserved for the final model on full data; on the demo it would mostly show noise.

### 9.4 Demo disclaimer
Every demo report states: *100 patients, pipeline test only, results do not generalize.*

---

## 10. Planned folder structure

```
FYP/
├── readme.md                  dataset reference
├── plan.md                    this file
├── requirements.txt           pandas, numpy, scikit-learn, xgboost, pyyaml, torch, matplotlib
├── .gitignore                 excludes data/
├── configs/
│   └── demo.yaml              data path, item IDs, code lists, horizons, model settings
├── data/
│   └── processed/             one-row-per-patient table for each task (patient-level, not in git)
├── src/
│   ├── ingest.py              read raw files (labevents in filtered chunks)
│   ├── labels.py              eGFR, CKD rule, per-patient timeline
│   ├── cohort.py              who is included, index times and labels for tasks A/B/C
│   ├── features.py            lab, OMR, comorbidity, medication, utilization features
│   ├── preprocess.py          split, impute, scale
│   ├── models.py              ReLU network and baselines
│   ├── evaluate.py            cross-validation and metrics
│   ├── plots.py               loss curves, confusion matrices, calibration plots
│   └── run.py                 runs everything and writes the report
└── reports/
    ├── demo_report.md         everything in one report
    ├── figures/               the plots the report shows
    └── fold_metrics.csv       metrics for every fold
```

Not built yet: the EDA notebook (`notebooks/01_eda.ipynb`) and checksum verification of the raw files.

Every setting that differs between demo and full data lives in the config file, so the code itself does not change during migration.

---

## 11. Roadmap

| Phase | Work | Output |
|---|---|---|
| P0 ✔ | Set up the Python environment (a virtual environment at `C:\Users\khila\.venvs\fyp-ckd`, kept outside OneDrive) | Working environment |
| P1 | Explore the data in a notebook: distributions, missing values, timelines | EDA notebook |
| P2 ✔ | Cohorts and labels for tasks A, B, C | Label tables with counts |
| P3 ✔ | Feature engineering | One-row-per-patient tables |
| P4 ✔ | ReLU smoke test | Pipeline runs end to end |
| P5 ✔ | Baselines and evaluation | Demo report |
| P6 | Move to the full dataset | Full-size tables, re-checked labels |
| P7 | Final model | Tuned model with held-out test results |
| P8 | Write-up | FYP report |

**Final model candidates (P7):**
- Gradient-boosted trees (XGBoost, LightGBM): usually the strongest choice for table-shaped medical data. A good default.
- Sequence models (GRU, transformer): use the full timeline of lab values instead of summaries. Relevant for tasks B and C.
- Survival analysis (Cox model): predicts *when* an event happens, not just whether. A natural fit for onset and progression.

---

## 12. Moving to the full dataset

### 12.1 What stays the same
The full dataset has the same file names and the same columns as the demo. In principle only the data path in the config changes.

### 12.2 What changes: size

| Table | Demo rows | Full v2.2 rows (approx.) |
|---|---:|---:|
| `patients` | 100 | 299,712 |
| `admissions` | 275 | 431,231 |
| `icustays` | 140 | 73,181 |
| `labevents` | 107,727 | ~118 million |
| `chartevents` | 668,862 | ~313 million |

The large tables will not fit in memory with plain pandas. Options:

- Filter to the needed `itemid` values **while** loading. The project uses 15 of the 1,622 lab items. `src/ingest.py` already reads `labevents` in chunks and keeps only those items, so it should work on the full file, though slowly. This has not been tested on the full data.
- **DuckDB** or **Polars**: both query `.csv.gz` files directly and are much faster. Worth switching to if the chunked read is too slow.
- Convert each large table to **Parquet** once. It is much faster to re-read.

### 12.3 Re-checks after migration
- Recount cohorts and labels for all three tasks.
- Re-check class balance and follow-up time. Lengthen the horizon for tasks B and C if the data supports it.
- Re-check lab units and value ranges; the full data will contain oddities the demo does not.
- Re-evaluate the sparse features from section 6.3.
- Replace cross-validation with a fixed train / validation / test split by patient. **Set the test set aside before any tuning and use it once, at the end.**

### 12.4 What to expect
- Tasks B and C become properly testable.
- Task A can use all six stages instead of three merged classes.
- The ReLU smoke-test model is replaced by the final model.

### 12.5 Data handling
- Never commit raw or derived patient data to git. `data/` goes in `.gitignore`.
- Share code and summary numbers only, not patient-level rows.

---

## 13. Risks and limitations

| Risk | Effect | Handling |
|---|---|---|
| Demo is tiny | Metrics are unstable and meaningless as results | Treat as a pipeline test; state it in every report |
| Diagnosis codes are written for billing | CKD is under-coded; 16 demo patients have a code or a lab finding but not both | Combined label |
| Hospital creatinine is affected by AKI | Temporary drops can look like CKD | 90-day persistence rule; AKI flag as a feature |
| Short follow-up | Median creatinine span is 40 days; only 31 patients have a year or more | Limits tasks B and C in the demo |
| Missing outpatient history | A "new" CKD case may be an old one first seen here | State as a limitation |
| Empty death date | Does not prove the patient is alive | Do not use it as a survival label |
| Hospital population | Patients are sicker than the general public | Results apply to hospital patients only |
| Age capped at 91 | Exact age unknown for the oldest patients | Accept; affects eGFR slightly |
| Leakage | Inflated, false results | Rules in section 5; split by patient; fit preprocessing on training data only |

---

## 14. Synthetic dataset (10,000 patients)

Added so the models can be trained and tested at a realistic scale before the full dataset is available.

- **Generate:** `python -m src.synthesize --config configs/synthetic.yaml` writes `data/synthetic/mimic-iv-synthetic/` in MIMIC-IV file format.
- **Train and report:** `python -m src.run --config configs/synthetic.yaml` writes `reports/synthetic/synthetic_report.md`.
- **How patients are made:** each one starts from a random real demo patient (age, sex, kidney function level, conditions, visit timing), is randomized, and gets lab values simulated from regressions measured on the demo. Code: `src/synthesize.py`.
- **Assumed, not measured:** yearly eGFR decline, AKI rates and diagnosis-coding rates. They are listed in `configs/synthetic.yaml`. The demo is too small to measure them.
- **Evaluation:** 20% of patients are held out as a test set and scored once. The final models are also scored on the real demo patients.

**Limit:** the synthetic data holds no more real medical information than the 100 demo patients. Scores on it show that the pipeline and models work at scale, not that a model works on real patients. It does not replace the full dataset (section 12).
