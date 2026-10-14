# CKD Assessment Dashboard

The web interface of the CKD prediction project. It runs the project's trained ReLU neural networks directly in the browser: there is no server.

## What it does

- **New Assessment:** enter a patient's values. eGFR is calculated from creatinine, age and sex (CKD-EPI 2021) unless entered.
- **CKD stage:** the KDIGO stage (1–5) of the eGFR.
- **1-year risk:** from the onset model when eGFR is 60 or above, or the progression model when eGFR is below 60.
- **Stage model check:** a second network that never sees creatinine or eGFR estimates severity from the other values; its probability for the eGFR stage is shown as "stage model agreement".
- **Risk factors:** each entered value is removed (or a yes/no answer reversed) and the risk recalculated; the change is that value's contribution.
- **Model Performance:** test-set results of every model in the project, with the confusion-matrix, loss and calibration charts.
- **History and Compare:** assessments are saved in the browser's local storage. Three built-in example patients are always listed; their results are also calculated by the models.

The report-upload flow uses example extracted values (report reading is a demonstration); confirming runs the real models on them.

## How the models get here

```
python -m src.export_frontend --config configs/synthetic_40k.yaml   # from the FYP folder
```

This trains the models exactly as in the project reports (same split and seeds) and writes:

- `src/model/generated/models.json`: the app models (preprocessing values, network weights, decision thresholds)
- `src/model/generated/metrics.json`: held-out test results shown on the Model Performance page
- `src/model/generated/fixtures.json`: test patients with Python's predicted probabilities
- `public/figures/`: the result charts

The app models are the project's ReLU networks trained on the same patients, but only on the values the form collects. A single form submission has no test history, so the research models (which use test counts and trends) would be used far outside their training data.

## Commands

```
npm ci                 # install dependencies
npm run dev            # development server
npm run build          # type-check and build into dist/
npm run lint           # oxlint
npm run verify:model   # check the browser models against Python's predictions
```

`verify:model` compares the browser implementation (`src/model/inference.ts`) with the probabilities computed in Python for held-out test patients, checks the eGFR formula against `src/labels.py`, and runs complete assessments.

## Code map

- `src/model/inference.ts`: imputation, scaling and the ReLU network forward pass
- `src/model/features.ts`: form values to model features; CKD-EPI 2021 eGFR
- `src/model/assess.ts`: stage, risk, stage-model check and risk factors for one assessment
- `src/data/assessmentStore.ts`: saved assessments (local storage) and example patients
- `src/pages/performance/ModelPerformancePage.tsx`: the Model Performance page

## Deployment

`vercel.json` rewrites all paths to `index.html` for client-side routing. When deploying from the FYP repository, set the Vercel project's root directory to `frontend`.
