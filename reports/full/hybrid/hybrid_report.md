# RenalSense hybrid score: 50% clinical + 50% ML

RenalSense hybrid score: 50% clinical assessment + 50% machine-learning prediction.

## Clinical assessment score (exploratory, rule-based)

S_clinical = 100 x criteria met / criteria assessable. Every criterion counts equally; a criterion with missing values is not assessable (never assumed normal); the current eGFR is required.

| Criterion | Rule | Rationale | Source |
|---|---|---|---|
| egfr_below_60 | eGFR below 60 mL/min/1.73m² at this visit | GFR categories G3a-G5 indicate reduced filtration. One value describes this visit only; CKD needs abnormality lasting more than 3 months. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| egfr_below_30 | eGFR below 30 mL/min/1.73m² at this visit | GFR categories G4-G5 (severely decreased): the guideline's point for nephrology referral. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| egfr_fell_20pct | eGFR at least 20% below the usual level of the previous 12 months | A monitoring criterion, not a diagnosis: KDIGO treats a fall of 25% or more with a change of GFR category as a certain drift, and recommends repeat testing to confirm changes; 20% is the project's more sensitive monitoring level. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| rapid_decline | eGFR trend falling faster than 5 mL/min/1.73m² per year | KDIGO defines rapid progression as a sustained decline in eGFR of more than 5 per year. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| proteinuria | Urine protein 30 mg/dL or more (dipstick 1+ or higher) | Albuminuria/proteinuria is a marker of kidney damage and of progression risk. Only dipstick protein is available here, a weaker proxy for the albumin-to-creatinine ratio (A2+). | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| hyperkalemia | Potassium above 5.5 mmol/L | Hyperkalemia is a recognised complication of reduced kidney function. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| acidosis | Bicarbonate below 22 mmol/L | Metabolic acidosis (serum bicarbonate < 22) is a CKD complication the guideline asks to treat. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| anemia | Hemoglobin below 13 g/dL (men) or 12 g/dL (women) | Anemia definition used in CKD; it is common when kidney function falls. | KDIGO 2012 Clinical Practice Guideline for Anemia in CKD (Kidney Int Suppl 2012;2) |
| high_phosphate | Phosphate above 4.5 mg/dL | Raised phosphate is part of CKD mineral and bone disorder. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| low_albumin | Serum albumin below 3.5 g/dL | Low serum albumin accompanies protein loss and poor outcomes in kidney disease. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)) |
| diabetes | Diabetes (diagnosis, or HbA1c 6.5% or higher) | Diabetes is the leading cause of CKD and a listed risk factor for it. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)); American Diabetes Association, Standards of Care in Diabetes, Classification and Diagnosis (HbA1c >= 6.5%) |
| hypertension | Hypertension (diagnosis, or blood pressure 140/90 or higher at this visit) | Hypertension is a listed CKD risk factor and speeds progression. | KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of CKD (Kidney Int 2024;105(4S)); KDIGO 2021 Clinical Practice Guideline for the Management of Blood Pressure in CKD (Kidney Int 2021;99(3S)) |

Alerts (reported separately, never reduced by the ML score): eGFR is 20% or more below its usual level: repeat the test to confirm (monitoring); eGFR is falling faster than 5 per year (rapid decline); eGFR below 30: nephrology review; Potassium 6.0 mmol/L or higher: urgent medical review.

Clinical score available for 100.0% of prediction points; criteria assessable per point: median 11 of 12.


## B_onset

78618 points / 19178 patients; development 62873 / 15342, test 15745 / 3836; outcome 18.7% (development), 18.5% (test).

lab / ReLU neural network: Spearman correlation of clinical and ML scores on test points 0.40. Test outcome rate by hybrid band: lower concern 8258 points (4.5%), moderate 4426 points (17.4%), high 3002 points (57.3%), very high 59 points (94.9%).

lab / XGBoost: Spearman correlation of clinical and ML scores on test points 0.41. Test outcome rate by hybrid band: lower concern 8450 points (4.3%), moderate 3960 points (16.2%), high 3252 points (56.4%), very high 83 points (92.8%).

website / ReLU neural network: Spearman correlation of clinical and ML scores on test points 0.40. Test outcome rate by hybrid band: lower concern 8367 points (4.5%), moderate 4474 points (18.6%), high 2876 points (58.4%), very high 28 points (92.9%).

website / XGBoost: Spearman correlation of clinical and ML scores on test points 0.41. Test outcome rate by hybrid band: lower concern 8119 points (4.1%), moderate 4184 points (16.3%), high 3333 points (54.0%), very high 109 points (90.8%).

Test results (thresholds chosen on development patients):

| inputs   | score                                          |   threshold |   accuracy |   precision |   recall |   specificity |    f1 |   roc_auc |   pr_auc |   brier | ROC-AUC 95% CI   | confusion (tn, fp, fn, tp)   |
|:---------|:-----------------------------------------------|------------:|-----------:|------------:|---------:|--------------:|------:|----------:|---------:|--------:|:-----------------|:-----------------------------|
| -        | Clinical assessment alone                      |      16.667 |      0.569 |       0.257 |    0.701 |         0.539 | 0.376 |     0.652 |    0.309 |         | 0.637-0.668      | 6911, 5918, 872, 2044        |
| -        | Baseline: always negative                      |             |      0.815 |       0     |    0     |         1     | 0     |     0.5   |    0.185 |         |                  |                              |
| -        | Baseline: eGFR + eGFR change (logistic)        |       0.279 |      0.788 |       0.447 |    0.595 |         0.832 | 0.51  |     0.794 |    0.528 |   0.12  | 0.777-0.813      | 10677, 2152, 1180, 1736      |
| lab      | ReLU neural network alone (calibrated %)       |      30.403 |      0.846 |       0.575 |    0.642 |         0.892 | 0.607 |     0.871 |    0.656 |   0.099 | 0.860-0.882      | 11444, 1385, 1043, 1873      |
| lab      | Hybrid: 50% clinical + 50% ReLU neural network |      27.444 |      0.846 |       0.58  |    0.609 |         0.9   | 0.594 |     0.852 |    0.624 |         | 0.840-0.864      | 11544, 1285, 1140, 1776      |
| lab      | XGBoost alone (calibrated %)                   |      32.546 |      0.853 |       0.591 |    0.67  |         0.895 | 0.628 |     0.884 |    0.684 |   0.094 | 0.874-0.894      | 11480, 1349, 963, 1953       |
| lab      | Hybrid: 50% clinical + 50% XGBoost             |      26.786 |      0.846 |       0.573 |    0.656 |         0.889 | 0.612 |     0.862 |    0.65  |         | 0.851-0.874      | 11406, 1423, 1004, 1912      |
| website  | ReLU neural network alone (calibrated %)       |      30.474 |      0.85  |       0.59  |    0.622 |         0.902 | 0.605 |     0.875 |    0.662 |   0.099 | 0.863-0.885      | 11567, 1262, 1103, 1813      |
| website  | Hybrid: 50% clinical + 50% ReLU neural network |      26.974 |      0.847 |       0.587 |    0.585 |         0.907 | 0.586 |     0.854 |    0.623 |         | 0.842-0.865      | 11630, 1199, 1211, 1705      |
| website  | XGBoost alone (calibrated %)                   |      28.384 |      0.837 |       0.548 |    0.692 |         0.87  | 0.612 |     0.879 |    0.676 |   0.096 | 0.869-0.890      | 11162, 1667, 897, 2019       |
| website  | Hybrid: 50% clinical + 50% XGBoost             |      25.699 |      0.837 |       0.552 |    0.651 |         0.88  | 0.597 |     0.858 |    0.64  |         | 0.847-0.870      | 11286, 1543, 1017, 1899      |

Weight sensitivity (S = w x clinical + (1 - w) x ML; the project uses w = 0.5, not tuned):

| inputs   | ml                  |   clinical_weight |   dev_oof_roc_auc |   test_roc_auc |
|:---------|:--------------------|------------------:|------------------:|---------------:|
| lab      | ReLU neural network |              0    |             0.872 |          0.871 |
| lab      | ReLU neural network |              0.25 |             0.87  |          0.867 |
| lab      | ReLU neural network |              0.5  |             0.856 |          0.852 |
| lab      | ReLU neural network |              0.75 |             0.806 |          0.798 |
| lab      | ReLU neural network |              1    |             0.67  |          0.652 |
| lab      | XGBoost             |              0    |             0.88  |          0.884 |
| lab      | XGBoost             |              0.25 |             0.877 |          0.88  |
| lab      | XGBoost             |              0.5  |             0.863 |          0.862 |
| lab      | XGBoost             |              0.75 |             0.815 |          0.81  |
| lab      | XGBoost             |              1    |             0.67  |          0.652 |
| website  | ReLU neural network |              0    |             0.871 |          0.875 |
| website  | ReLU neural network |              0.25 |             0.869 |          0.872 |
| website  | ReLU neural network |              0.5  |             0.856 |          0.854 |
| website  | ReLU neural network |              0.75 |             0.807 |          0.795 |
| website  | ReLU neural network |              1    |             0.67  |          0.652 |
| website  | XGBoost             |              0    |             0.876 |          0.879 |
| website  | XGBoost             |              0.25 |             0.874 |          0.875 |
| website  | XGBoost             |              0.5  |             0.859 |          0.858 |
| website  | XGBoost             |              0.75 |             0.811 |          0.805 |
| website  | XGBoost             |              1    |             0.67  |          0.652 |


## C_progression

60008 points / 11011 patients; development 47862 / 8808, test 12146 / 2203; outcome 14.3% (development), 13.4% (test).

lab / ReLU neural network: Spearman correlation of clinical and ML scores on test points 0.57. Test outcome rate by hybrid band: lower concern 5789 points (3.7%), moderate 4574 points (11.5%), high 1571 points (45.6%), very high 212 points (81.6%).

lab / XGBoost: Spearman correlation of clinical and ML scores on test points 0.60. Test outcome rate by hybrid band: lower concern 5781 points (3.6%), moderate 4558 points (11.6%), high 1517 points (44.5%), very high 290 points (75.5%).

website / ReLU neural network: Spearman correlation of clinical and ML scores on test points 0.62. Test outcome rate by hybrid band: lower concern 6262 points (4.2%), moderate 4336 points (12.9%), high 1325 points (47.6%), very high 223 points (80.7%).

website / XGBoost: Spearman correlation of clinical and ML scores on test points 0.63. Test outcome rate by hybrid band: lower concern 6019 points (3.9%), moderate 4424 points (12.0%), high 1452 points (46.1%), very high 251 points (77.7%).

Test results (thresholds chosen on development patients):

| inputs   | score                                          |   threshold |   accuracy |   precision |   recall |   specificity |    f1 |   roc_auc |   pr_auc |   brier | ROC-AUC 95% CI   | confusion (tn, fp, fn, tp)   |
|:---------|:-----------------------------------------------|------------:|-----------:|------------:|---------:|--------------:|------:|----------:|---------:|--------:|:-----------------|:-----------------------------|
| -        | Clinical assessment alone                      |      50     |      0.812 |       0.356 |    0.492 |         0.862 | 0.413 |     0.75  |    0.353 |         | 0.729-0.771      | 9060, 1454, 829, 803         |
| -        | Baseline: always negative                      |             |      0.866 |       0     |    0     |         1     | 0     |     0.5   |    0.134 |         |                  |                              |
| -        | Baseline: eGFR + eGFR change (logistic)        |       0.246 |      0.851 |       0.441 |    0.415 |         0.918 | 0.428 |     0.719 |    0.403 |   0.102 | 0.694-0.743      | 9656, 858, 955, 677          |
| lab      | ReLU neural network alone (calibrated %)       |      28.67  |      0.867 |       0.503 |    0.546 |         0.916 | 0.524 |     0.845 |    0.557 |   0.084 | 0.828-0.860      | 9635, 879, 741, 891          |
| lab      | Hybrid: 50% clinical + 50% ReLU neural network |      37.758 |      0.865 |       0.499 |    0.545 |         0.915 | 0.521 |     0.823 |    0.525 |         | 0.805-0.842      | 9620, 894, 743, 889          |
| lab      | XGBoost alone (calibrated %)                   |      29.83  |      0.874 |       0.53  |    0.532 |         0.927 | 0.531 |     0.853 |    0.563 |   0.083 | 0.836-0.868      | 9743, 771, 764, 868          |
| lab      | Hybrid: 50% clinical + 50% XGBoost             |      37.586 |      0.864 |       0.495 |    0.548 |         0.913 | 0.52  |     0.825 |    0.52  |         | 0.807-0.842      | 9601, 913, 738, 894          |
| website  | ReLU neural network alone (calibrated %)       |      25.915 |      0.863 |       0.493 |    0.548 |         0.912 | 0.519 |     0.84  |    0.548 |   0.085 | 0.824-0.856      | 9593, 921, 738, 894          |
| website  | Hybrid: 50% clinical + 50% ReLU neural network |      39.698 |      0.872 |       0.524 |    0.497 |         0.93  | 0.51  |     0.817 |    0.514 |         | 0.798-0.834      | 9777, 737, 821, 811          |
| website  | XGBoost alone (calibrated %)                   |      27.91  |      0.868 |       0.506 |    0.55  |         0.917 | 0.527 |     0.848 |    0.556 |   0.084 | 0.833-0.863      | 9640, 874, 735, 897          |
| website  | Hybrid: 50% clinical + 50% XGBoost             |      38.644 |      0.868 |       0.508 |    0.53  |         0.92  | 0.519 |     0.822 |    0.517 |         | 0.804-0.839      | 9676, 838, 767, 865          |

Weight sensitivity (S = w x clinical + (1 - w) x ML; the project uses w = 0.5, not tuned):

| inputs   | ml                  |   clinical_weight |   dev_oof_roc_auc |   test_roc_auc |
|:---------|:--------------------|------------------:|------------------:|---------------:|
| lab      | ReLU neural network |              0    |             0.845 |          0.845 |
| lab      | ReLU neural network |              0.25 |             0.841 |          0.841 |
| lab      | ReLU neural network |              0.5  |             0.826 |          0.823 |
| lab      | ReLU neural network |              0.75 |             0.798 |          0.797 |
| lab      | ReLU neural network |              1    |             0.75  |          0.75  |
| lab      | XGBoost             |              0    |             0.847 |          0.853 |
| lab      | XGBoost             |              0.25 |             0.84  |          0.844 |
| lab      | XGBoost             |              0.5  |             0.824 |          0.825 |
| lab      | XGBoost             |              0.75 |             0.798 |          0.799 |
| lab      | XGBoost             |              1    |             0.75  |          0.75  |
| website  | ReLU neural network |              0    |             0.842 |          0.84  |
| website  | ReLU neural network |              0.25 |             0.837 |          0.832 |
| website  | ReLU neural network |              0.5  |             0.823 |          0.817 |
| website  | ReLU neural network |              0.75 |             0.798 |          0.794 |
| website  | ReLU neural network |              1    |             0.75  |          0.75  |
| website  | XGBoost             |              0    |             0.844 |          0.848 |
| website  | XGBoost             |              0.25 |             0.837 |          0.839 |
| website  | XGBoost             |              0.5  |             0.823 |          0.822 |
| website  | XGBoost             |              0.75 |             0.797 |          0.797 |
| website  | XGBoost             |              1    |             0.75  |          0.75  |


## Limitations

- The clinical score is an exploratory concern measure (equal-weight count of criteria), not a validated risk score and not a probability; the 50:50 hybrid is therefore an exploratory decision score.
- Urine protein is a dipstick result; the albumin-to-creatinine ratio was not used.
- Outcomes come from hospital laboratory results and diagnosis codes (MIMIC-IV, one hospital); results are internal (held-out patients), not external validation. Patients were split at random, not by time.
- Patients in the strict cohort are those who were tested repeatedly, which is not a random sample.
