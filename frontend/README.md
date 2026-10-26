# RenalSense

The website of the CKD prediction project, a React app. It talks to the RenalSense server
(`backend/`), which holds user accounts and assessments in its database, runs the trained
models and reads uploaded reports. See `backend/README.md` to run the whole application.

## What it does

- **Accounts:** sign up, log in, profile, change or reset password, delete account. Every page except the landing and account pages needs a signed-in user.
- **New Assessment:** enter values, or upload a lab report (PDF or photo) and confirm what was read. eGFR is calculated from creatinine, age and sex (CKD-EPI 2021) unless entered.
- **CKD stage:** three stages from eGFR: mild (G1–G2), moderate (G3), severe (G4–G5), the groups the stage model was trained on.
- **1-year risk:** from the onset model when eGFR is 60 or above, or the progression model when eGFR is below 60 (calibrated probabilities).
- **Understand My Results / Risk Factors:** exact SHAP explanations in plain language: each value against its usual range, and how much it moved the estimate compared with a typical patient.
- **Model Performance:** test-set results of every model in the project (MIMIC-IV), with the charts.
- **History and Compare:** all of the user's saved assessments.

## Commands

```
npm ci                 # install dependencies
npm run dev            # development server on :5173 (needs python backend/run.py for the API)
npm run build          # type-check and build into dist/
npm run lint           # oxlint
```

## Code map

- `src/api/client.ts`: calls to the server (`/api/...`), with the session cookie
- `src/auth/session.ts`: the signed-in user; sign up, log in, log out
- `src/data/assessmentStore.ts`: the user's assessments, loaded from and saved to the server
- `src/data/reportDraft.ts`: values read from an uploaded report, between the upload and review pages
- `src/data/plainLanguage.ts`: plain-language descriptions and usual ranges of every value
- `src/layouts/AppLayout.tsx`: pages that need a signed-in user
- `src/pages/assessment/UnderstandPage.tsx`: the plain-language SHAP explanation
- `src/pages/performance/ModelPerformancePage.tsx`: the Model Performance page (from `src/model/generated/metrics.json`)

## Deployment

The website needs the RenalSense server: `python backend/run.py` serves both from one address.
A static host alone (such as Vercel) can show only the landing page, because signing in and
assessments need the server and its database.
