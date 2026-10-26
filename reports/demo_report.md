# Demo pipeline report

**100 patients, pipeline test only. These results do not generalize and are not evidence that a model works.**

## Where to find each item

| item | where |
|---|---|
| Training loss, validation loss | each task, section 4 |
| Accuracy, precision, recall (sensitivity), F1-score, ROC-AUC, PR-AUC | each task, section 2 |
| Overfitting vs. underfitting | each task, section 3 |
| Confusion matrix | each task, section 5 |
| Class imbalance | each task, section 1 |
| Model calibration | each task, section 6 |
| Data leakage | "Data leakage" below, plus section 8 of each task |
| Generalization on unseen test data | "Generalization on unseen test data" below, and section 9 of each task when a test set exists |

## Cohort overview

| measure | patients |
|---|---|
| All patients | 100 |
| CKD by lab rule | 20 |
| CKD by diagnosis code | 26 |
| CKD by both | 15 |
| CKD by either (label used) | 31 |
| End-stage / dialysis code | 4 |

## Data leakage

Leakage means the model gets to see something that gives away the answer, so its scores look better than they really are. The pipeline guards against four kinds:

| Kind of leakage | How the code prevents it | Verified how |
|---|---|---|
| The same patient in training and validation | Each row of the feature table is one patient, and folds are split by row | Checked automatically in every fold (section 8 of each task) |
| Information from the future | `_before_cutoff` in `src/features.py` drops every lab, diagnosis, prescription and admission dated after the patient's prediction time | By design, not tested automatically |
| The label hidden inside an input | The stage label is computed from creatinine, so creatinine and eGFR columns are left out for that task | Checked automatically (section 8 of the stage task) |
| Validation data shaping the preprocessing | The imputer and scaler are fitted on the training fold only, then applied to the validation fold (`run_task` in `src/evaluate.py`) | By design, not tested automatically |

One known gap: diagnosis codes used as comorbidity flags are final only at discharge. The code treats them as known at the discharge time, which is correct for the cutoffs used here.

## Generalization on unseen test data

**There is no held-out test set in this demo.** With 31 and 12 patients, setting some aside would leave too few to train on.

The closest thing available is the validation score from cross-validation: each patient is predicted by a model that never saw that patient during training. That is an estimate of generalization, but a weak one here, because the folds are tiny and all patients come from the same 100-patient sample.

A real test needs the full dataset: set aside a group of patients before any tuning, and score the final model on them once (plan.md, section 12.3).

## Task A_stage

31 patients, 112 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| mild (G1-G2) | 8 | 26% |
| moderate (G3) | 13 | 42% |
| severe (G4-G5) | 10 | 32% |

Largest class is 1.6 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 10 repeats, split by patient. Mean ± standard deviation across folds. Precision, recall, F1, ROC-AUC and PR-AUC are macro averages over the three classes. For Brier, lower is better.

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.419 ± 0.075 | 0.140 ± 0.025 | 0.333 ± 0.000 | 0.196 ± 0.025 | 0.500 ± 0.000 | 0.333 ± 0.000 | 0.660 ± 0.024 | 0.000 ± 0.000 |
| naive_bayes | 0.420 ± 0.161 | 0.383 ± 0.192 | 0.444 ± 0.177 | 0.380 ± 0.166 | 0.589 ± 0.167 | 0.524 ± 0.138 | 1.150 ± 0.325 | 0.218 ± 0.380 |
| xgboost | 0.356 ± 0.144 | 0.315 ± 0.177 | 0.378 ± 0.172 | 0.329 ± 0.162 | 0.551 ± 0.110 | 0.564 ± 0.100 | 0.957 ± 0.202 | 0.391 ± 0.239 |
| relu_mlp | 0.375 ± 0.162 | 0.288 ± 0.188 | 0.366 ± 0.176 | 0.297 ± 0.158 | 0.592 ± 0.167 | 0.596 ± 0.153 | 0.740 ± 0.232 | 0.145 ± 0.288 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training f1 beats validation by more than 0.15; **underfitting** when the training f1 is within 0.15 of always predicting the most common class; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | f1_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.419 | 0.419 | 0.197 | 0.196 | 0.500 | 0.500 | 0.001 | reference (learns nothing) |
| naive_bayes | 0.837 | 0.420 | 0.837 | 0.380 | 0.965 | 0.589 | 0.456 | overfitting |
| xgboost | 1.000 | 0.356 | 1.000 | 0.329 | 1.000 | 0.551 | 0.671 | overfitting |
| relu_mlp | 0.754 | 0.375 | 0.719 | 0.297 | 0.898 | 0.592 | 0.423 | overfitting |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/A_stage_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 50 of 50 |
| mean epochs trained | 78.400 |
| mean training loss, first epoch | 1.116 |
| mean training loss, last epoch | 0.333 |
| mean validation loss, first epoch | 1.108 |
| mean validation loss, best epoch | 0.960 |
| mean validation loss, last epoch | 1.036 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/A_stage_confusion.png)

majority_dummy:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 0 | 8 | 0 |
| moderate (G3) | 0 | 13 | 0 |
| severe (G4-G5) | 0 | 10 | 0 |

naive_bayes:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 5 | 1 | 2 |
| moderate (G3) | 3 | 5 | 5 |
| severe (G4-G5) | 2 | 3 | 5 |

xgboost:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 5 | 3 | 0 |
| moderate (G3) | 4 | 4 | 5 |
| severe (G4-G5) | 0 | 8 | 2 |

relu_mlp:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 5 | 2 | 1 |
| moderate (G3) | 4 | 4 | 5 |
| severe (G4-G5) | 1 | 5 | 4 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/A_stage_calibration.png)

### 7. Pooled f1, confidence interval and subgroups

Out-of-fold f1 over all patients, with a 95% bootstrap interval:

| model | f1 | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.197 | 0.137 | 0.253 |
| naive_bayes | 0.488 | 0.293 | 0.666 |
| xgboost | 0.370 | 0.198 | 0.504 |
| relu_mlp | 0.430 | 0.242 | 0.585 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | naive_bayes | xgboost | relu_mlp |
|---|---|---|---|---|---|
| female | 12 | 0.133 | 0.389 | 0.200 | 0.390 |
| male | 19 | 0.230 | 0.439 | 0.442 | 0.426 |
| age < 65 | 9 | 0.167 | 0.185 | 0.407 | 0.250 |
| age >= 65 | 22 | 0.208 | 0.594 | 0.388 | 0.505 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No creatinine or eGFR column among the inputs: PASS

## Task B_onset

20 patients, 127 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| no CKD | 19 | 95% |
| develops CKD | 1 | 5% |

Largest class is 19.0 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

**No model was trained:** a class has fewer than 2 patients, so no train/validation split is possible. Sections 2 to 8 do not exist for this task.

## Task C_progression

12 patients, 127 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| stable | 10 | 83% |
| progressed | 2 | 17% |

Largest class is 5.0 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

2 folds x 10 repeats, split by patient. Mean ± standard deviation across folds. Recall is the same thing as sensitivity. For Brier, lower is better.

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.833 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.000 | 0.167 ± 0.000 | 0.139 ± 0.000 |
| naive_bayes | 0.833 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.000 | 0.167 ± 0.000 | 0.167 ± 0.000 |
| xgboost | 0.167 ± 0.000 | 0.167 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.286 ± 0.000 | 0.500 ± 0.000 | 0.167 ± 0.000 | 0.250 ± 0.000 |
| relu_mlp | 0.825 ± 0.157 | 0.418 ± 0.398 | 0.650 ± 0.489 | 0.860 ± 0.206 | 0.483 ± 0.408 | 0.880 ± 0.246 | 0.820 ± 0.293 | 0.144 ± 0.121 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training roc_auc beats validation by more than 0.15; **underfitting** when the training roc_auc is within 0.15 of always predicting the most common class; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | roc_auc_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.833 | 0.833 | 0.000 | 0.000 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| naive_bayes | 1.000 | 0.833 | 1.000 | 0.000 | 1.000 | 0.500 | 0.500 | overfitting |
| xgboost | 0.167 | 0.167 | 0.286 | 0.286 | 0.500 | 0.500 | 0.000 | underfitting |
| relu_mlp | 0.992 | 0.825 | 0.950 | 0.483 | 1.000 | 0.880 | 0.120 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/C_progression_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 0 of 20 |
| mean epochs trained | 100.000 |
| mean training loss, first epoch | 1.170 |
| mean training loss, last epoch | 0.063 |
| mean validation loss, first epoch | nan |
| mean validation loss, best epoch | nan |
| mean validation loss, last epoch | nan |

**No validation loss exists for this task.** The training folds are too small to hold patients out for early stopping, so the network trains for a fixed number of epochs.

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/C_progression_confusion.png)

majority_dummy:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 10 | 0 |
| progressed | 2 | 0 |

naive_bayes:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 10 | 0 |
| progressed | 2 | 0 |

xgboost:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 0 | 10 |
| progressed | 0 | 2 |

relu_mlp:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 9 | 1 |
| progressed | 1 | 1 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/C_progression_calibration.png)

### 7. Pooled roc_auc, confidence interval and subgroups

Out-of-fold roc_auc over all patients, with a 95% bootstrap interval:

| model | roc_auc | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.500 | 0.500 | 0.500 |
| naive_bayes | 0.500 | 0.500 | 0.500 |
| xgboost | 0.500 | 0.500 | 0.500 |
| relu_mlp | 0.900 | 0.630 | 1.000 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | naive_bayes | xgboost | relu_mlp |
|---|---|---|---|---|---|
| female | 7 | 0.500 | 0.500 | 0.500 | 0.833 |
| male | 5 | 0.500 | 0.500 | 0.500 | 1.000 |
| age < 65 | 6 | 0.500 | 0.500 | 0.500 | 0.875 |
| age >= 65 | 6 | nan | nan | nan | nan |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
