# Follow-up (longitudinal) models

Strict cohort: 48614 patients with at least 3 follow-ups (kidney tests 30+ days apart) and no gap longer than 365 days; 474067 follow-ups; 280616 prediction points (from the 2nd follow-up, at most 12 per patient). Patients are split 80/20; every point of a test patient is in the test set. Optuna tuning, cutoffs and calibration use development patients only (patient-grouped cross-validation).

Share of prediction points with each lab-model input missing:

|                    |   missing |
|:-------------------|----------:|
| hba1c_last         |     0.612 |
| height_cm_last     |     0.332 |
| bmi_last           |     0.322 |
| urine_protein_last |     0.319 |
| albumin_last       |     0.276 |
| phosphate_last     |     0.257 |
| weight_kg_last     |     0.256 |
| calcium_last       |     0.172 |
| dbp_mean           |     0.17  |
| sbp_mean           |     0.17  |
| glucose_last       |     0.093 |
| anion_gap_last     |     0.044 |
| bicarbonate_last   |     0.043 |
| chloride_last      |     0.031 |
| sodium_last        |     0.027 |
| potassium_last     |     0.026 |
| hemoglobin_last    |     0.019 |
| hematocrit_last    |     0.018 |
| bun_last           |     0.007 |
| creatinine_last    |     0     |
| age                |     0     |
| female             |     0     |
| egfr_last          |     0     |
| dx_cardiovascular  |     0     |
| dx_hypertension    |     0     |
| dx_diabetes        |     0     |

Points with every lab-model input present: 32695 (11.7%).


## B_onset

175886 eligible visits; 97268 left out because the 1-year outcome is unknown. 78618 prediction points from 19178 patients: development 62873 points / 15342 patients, test 15745 points / 3836 patients. Outcome: 14694 positive (18.7%), development 18.7%, test 18.5%.

Website ReLU, average estimated 1-year risk at test visits by change from the usual eGFR of the last 12 months: fell 10%+ 20.2%, about the same 12.6%, rose 10%+ 26.6%.

| inputs   | model    | version   |   accuracy |   precision |   recall |   specificity |    f1 |   roc_auc |   pr_auc |   brier_calibrated | f1_95ci     | roc_auc_95ci   |
|:---------|:---------|:----------|-----------:|------------:|---------:|--------------:|------:|----------:|---------:|-------------------:|:------------|:---------------|
| lab      | relu_mlp | untuned   |      0.852 |       0.594 |    0.63  |         0.902 | 0.611 |     0.876 |    0.665 |              0.098 | nan         | nan            |
| lab      | relu_mlp | tuned     |      0.846 |       0.575 |    0.642 |         0.892 | 0.607 |     0.871 |    0.656 |              0.099 | 0.585-0.629 | 0.860-0.882    |
| lab      | xgboost  | untuned   |      0.842 |       0.563 |    0.662 |         0.883 | 0.608 |     0.876 |    0.664 |              0.097 | nan         | nan            |
| lab      | xgboost  | tuned     |      0.853 |       0.591 |    0.67  |         0.895 | 0.628 |     0.884 |    0.684 |              0.094 | 0.608-0.650 | 0.874-0.894    |
| website  | relu_mlp | untuned   |      0.841 |       0.558 |    0.672 |         0.879 | 0.61  |     0.873 |    0.66  |              0.098 | nan         | nan            |
| website  | relu_mlp | tuned     |      0.85  |       0.59  |    0.622 |         0.902 | 0.605 |     0.875 |    0.662 |              0.099 | 0.584-0.625 | 0.863-0.885    |
| website  | xgboost  | untuned   |      0.845 |       0.574 |    0.634 |         0.893 | 0.602 |     0.871 |    0.659 |              0.099 | nan         | nan            |
| website  | xgboost  | tuned     |      0.837 |       0.548 |    0.692 |         0.87  | 0.612 |     0.879 |    0.676 |              0.096 | 0.590-0.633 | 0.869-0.890    |


## C_progression

86170 eligible visits; 26162 left out because the 1-year outcome is unknown. 60008 prediction points from 11011 patients: development 47862 points / 8808 patients, test 12146 points / 2203 patients. Outcome: 8464 positive (14.1%), development 14.3%, test 13.4%.

Website ReLU, average estimated 1-year risk at test visits by change from the usual eGFR of the last 12 months: fell 10%+ 22.6%, about the same 9.2%, rose 10%+ 8.9%.

| inputs   | model    | version   |   accuracy |   precision |   recall |   specificity |    f1 |   roc_auc |   pr_auc |   brier_calibrated | f1_95ci     | roc_auc_95ci   |
|:---------|:---------|:----------|-----------:|------------:|---------:|--------------:|------:|----------:|---------:|-------------------:|:------------|:---------------|
| lab      | relu_mlp | untuned   |      0.866 |       0.502 |    0.544 |         0.916 | 0.522 |     0.844 |    0.55  |              0.085 | nan         | nan            |
| lab      | relu_mlp | tuned     |      0.867 |       0.503 |    0.546 |         0.916 | 0.524 |     0.845 |    0.557 |              0.084 | 0.487-0.553 | 0.828-0.860    |
| lab      | xgboost  | untuned   |      0.867 |       0.505 |    0.534 |         0.919 | 0.519 |     0.846 |    0.544 |              0.085 | nan         | nan            |
| lab      | xgboost  | tuned     |      0.874 |       0.53  |    0.532 |         0.927 | 0.531 |     0.853 |    0.563 |              0.083 | 0.496-0.562 | 0.836-0.868    |
| website  | relu_mlp | untuned   |      0.864 |       0.496 |    0.54  |         0.915 | 0.517 |     0.834 |    0.543 |              0.085 | nan         | nan            |
| website  | relu_mlp | tuned     |      0.863 |       0.493 |    0.548 |         0.912 | 0.519 |     0.84  |    0.548 |              0.085 | 0.485-0.551 | 0.824-0.856    |
| website  | xgboost  | untuned   |      0.863 |       0.492 |    0.55  |         0.912 | 0.519 |     0.844 |    0.541 |              0.085 | nan         | nan            |
| website  | xgboost  | tuned     |      0.868 |       0.506 |    0.55  |         0.917 | 0.527 |     0.848 |    0.556 |              0.084 | 0.495-0.557 | 0.833-0.863    |
