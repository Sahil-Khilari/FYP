# Project memory

A running summary of where this project stands, what has been decided, and what comes next. Read this first when picking the project up on another device or in a new Claude session.

Last updated: 2026-10-15

---

## 1. The project

Final-year project: machine learning for chronic kidney disease (CKD) on the MIMIC-IV hospital dataset.

Three prediction tasks:

| Task | Question | Type |
|---|---|---|
| A. Stage | Which CKD stage is this patient in? (mild G1–G2 / moderate G3 / severe G4–G5) | 3 classes |
| B. Onset | Will a patient with healthy kidneys at their first discharge develop CKD within a year? | Yes / no |
| C. Progression | Will a CKD patient get clearly worse within a year (eGFR drop of 40% or more, or kidney failure / dialysis)? | Yes / no |

Full details: `plan.md`.

## 2. Decisions already made

- **CKD label:** labs first, diagnosis codes as backup. A patient has CKD if two eGFR readings below 60 are at least 90 days apart, or if they have a CKD diagnosis code (ICD-9 585, 403, 404; ICD-10 N18, I12, I13, E10.22, E11.22).
- **eGFR:** not in the data, so it is computed from blood creatinine (lab itemid 50912) with the CKD-EPI 2021 race-free equation.
- **Test model:** a small ReLU neural network in PyTorch (Linear 32 → ReLU → Dropout 0.3 → Linear 16 → ReLU → output). It proves the pipeline works; it is not the final model. Explained in detail in `plan.md` section 8.
- **Baselines:** XGBoost, Naive Bayes, and a majority-class dummy as a floor.
- **Stage task inputs:** creatinine and eGFR are excluded, because the stage label is calculated from them.
- **Splitting:** always by patient, never by admission.
- **Full dataset version:** MIMIC-IV v3.1 (October 2024).

## 3. What exists

| Path | What it is |
|---|---|
| `plan.md` | Full project plan: dataset guide, labels, features, ReLU model, evaluation, roadmap |
| `readme.md` | MIMIC-IV v2.2 dataset reference |
| `src/` | The pipeline (entry point `src/run.py`; ReLU model in `src/models.py`; synthetic data generator in `src/synthesize.py`) |
| `configs/demo.yaml` | Settings for the 100-patient demo |
| `configs/synthetic.yaml` | Settings for the 10,000-patient synthetic data, including the generator's assumptions |
| `reports/demo_report.md` | All results on the demo |
| `reports/synthetic/synthetic_report.md` | All results on the synthetic data |

Not in git, on purpose: `data/` (patient-level tables and the synthetic dataset) and the MIMIC-IV demo files.

## 4. Results so far

### Demo (100 real patients)

Too small to learn from. Only 31 patients have CKD, so each training fold has about 25 patients and 112 features: every model memorizes instead of learning. Onset could not be trained at all (only 1 positive patient). These numbers prove the code runs, nothing more.

| Task | Patients | ReLU accuracy | XGBoost accuracy | Always guessing |
|---|---:|---:|---:|---:|
| Stage | 31 | 37.5% | 35.6% | 41.9% |
| Onset | 20 | not trained | not trained | – |
| Progression | 12 | 82.5% | 16.7% | 83.3% |

### Synthetic (10,000 simulated patients)

Generated from the demo: each synthetic patient starts from a random real demo patient and is randomized. It matches the demo closely (typical creatinine 1.4 vs 1.5 mg/dL, stage mix 21/46/32% vs 26/42/32%).

Scores on the 20% held-out test patients:

| Task | Test patients | ReLU accuracy | ReLU ROC-AUC | XGBoost accuracy | XGBoost ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Stage | 516 | 75.6% | 0.902 | 76.4% | 0.920 |
| Onset | 409 | 89.5% | 0.908 | 93.4% | 0.966 |
| Progression | 225 | 67.6% | 0.743 | 79.1% | 0.804 |

XGBoost matches or beats the ReLU network on every task.

**Limit:** the synthetic data holds no more real medical information than the 100 demo patients, and the onset and progression signal partly comes from assumptions in `configs/synthetic.yaml`. These scores show the pipeline works at scale, not that a model works on real patients.

## 5. Full dataset (MIMIC-IV v3.1)

Checked through the PhysioNet website (not downloaded in full):

- Same 31 files and same columns as the v2.2 demo. No new files.
- Lab itemids are the same as v2.2 (v3.0 changed some by accident; v3.1 restored them). Use v3.1, not v3.0.
- 364,627 patients, 546,028 admissions, 94,458 ICU stays. Stays from 2020–2022 were added in v3.0.

The pipeline needs only 7 files (about 3.1 GB of the 9.8 GB total):

| File | Size | Status |
|---|---|---|
| `hosp/admissions.csv.gz` | 19 MB | downloaded |
| `hosp/patients.csv.gz` | 2.7 MB | to download |
| `hosp/diagnoses_icd.csv.gz` | 32 MB | to download |
| `hosp/omr.csv.gz` | 42 MB | to download |
| `hosp/prescriptions.csv.gz` | 578 MB | to download |
| `hosp/labevents.csv.gz` | 2.4 GB | to download |
| `icu/icustays.csv.gz` | 3.2 MB | to download |
| `SHA256SUMS.txt` | 2.8 KB | to download, for checking the files |

Planned location: `C:\mimic-iv-3.1\` with `hosp\` and `icu\` subfolders, **outside OneDrive** so patient data is not uploaded to the cloud. Keep the files compressed (`.csv.gz`).

## 6. Next steps

1. Finish downloading the 7 files; verify them with `SHA256SUMS.txt` and the row counts above.
2. Add a one-time extraction step that pulls only the 15 needed lab items out of `labevents` into a compact file. The current reader would likely run out of memory on the full file.
3. Add `configs/full.yaml` pointing at `C:\mimic-iv-3.1\`.
4. Run the pipeline on the real data with a held-out test set; re-check cohort sizes and class balance for all three tasks.
5. Tune the models and choose the final one (`plan.md` section 11, phase P7).

Open question: how much RAM the laptop has (decides how compact step 2 must be).

## 7. How to run

The Python environment is at `C:\Users\khila\.venvs\fyp-ckd` (outside OneDrive, so it exists only on the original laptop). On another computer, create one and install `requirements.txt` (PyTorch CPU: `pip install torch --index-url https://download.pytorch.org/whl/cpu`).

From the FYP folder:

```
python -m src.run --config configs/demo.yaml              # demo
python -m src.synthesize --config configs/synthetic.yaml  # generate synthetic data (~15 s)
python -m src.run --config configs/synthetic.yaml         # train on synthetic (~4 min)
```

## 8. Rules for working on this project

- Never commit MIMIC-IV data or anything derived per patient. `data/` and the demo folder are in `.gitignore`.
- Never paste MIMIC-IV patient rows into an online AI service; the data use agreement restricts it. Code, column names and summary numbers are fine.
- Keep explanations simple: the project owner is a beginner in machine learning.

---

## 9. Updates (2026-10-15)

### Larger simulated cohort
- `configs/synthetic_40k.yaml`: 40,000 simulated patients (11.7 million lab results), now with an ICD-9 / ICD-10 mix. Full run: about 1.5 minutes, 1.6 GB RAM.
- Lab loading is now memory-efficient (`src/ingest.py`), needed for the real `labevents` file too.

### Tuning (`src/tune.py`, results in `reports/synthetic_40k/tuning/`)
- Optuna search for F1 on onset and progression, with the decision threshold chosen on development data only.
- Test F1 after tuning: onset 0.737 (XGBoost), progression 0.570 (XGBoost). The 0.90 target was not reached; part of each outcome is random and happens after the prediction time.

### Project report
- `Project_Report_CKD_Prediction_v2.docx` / `.pdf`: 82 pages, results from the 40,000-patient cohort, labelled as simulated from the MIMIC-IV schema and distributions. Only names, roll numbers and the guide are still blank.

### Web dashboard (`frontend/`)
- React + TypeScript app, originally built separately in `Desktop/CKD-UI` (left untouched). Deployed at https://ckd-assessment.vercel.app (Vercel project `ckd-assessment`; it has not been redeployed with this version).
- Runs the trained ReLU networks in the browser, with no server. `python -m src.export_frontend --config configs/synthetic_40k.yaml` exports the models, metrics and figures.
- The app uses "app models": the same ReLU networks trained only on what the form collects. Test ROC-AUC: stage 0.891, onset 0.935, progression 0.805.
- `npm run verify:model` checks the browser predictions against Python (largest difference about 0.0000007).
- New Model Performance page with every model's test results and charts.
- To redeploy from GitHub, set the Vercel root directory to `frontend`.

### Things to know before a demo
- Risk factors come from the model, so some can look counter-intuitive. For example, answering "No" to cardiovascular disease can slightly raise the estimated progression risk, because the simulated data has no real link between the two.
- Leaving many optional lab values empty makes the risk unreliable (it falls towards 0%); the app shows a warning when values are missing.
