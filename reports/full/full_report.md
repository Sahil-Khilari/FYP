# MIMIC-IV v3.1 results

**Results on the full MIMIC-IV v3.1 database.**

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
| All patients | 364627 |
| CKD by lab rule | 34229 |
| CKD by diagnosis code | 29340 |
| CKD by both | 18420 |
| CKD by either (label used) | 45149 |
| End-stage / dialysis code | 4783 |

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

A test set was set aside before any training: 20% of each task's patients, chosen at random with the class mix kept the same. Cross-validation, early stopping and preprocessing only ever saw the other 80%. The final models were then trained once on that 80% and scored once on the test patients. Those scores are in section 9 of each task.

**What these test scores do and do not show.** The test patients are synthetic, made by the same generator as the training patients, and both sets draw on the same 100 real templates. So the test scores show that a model learned the generator's rules and did not just memorize its training patients. They do not show that it works on real patients.

## Task A_stage

45116 patients (9024 of them held out as the test set), 108 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| mild (G1-G2) | 16154 | 36% |
| moderate (G3) | 19648 | 44% |
| severe (G4-G5) | 9314 | 21% |

Largest class is 2.1 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Precision, recall, F1, ROC-AUC and PR-AUC are macro averages over the three classes. For Brier, lower is better.

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.435 ± 0.000 | 0.145 ± 0.000 | 0.333 ± 0.000 | 0.202 ± 0.000 | 0.500 ± 0.000 | 0.333 ± 0.000 | 0.640 ± 0.000 | 0.000 ± 0.000 |
| xgboost | 0.705 ± 0.006 | 0.704 ± 0.006 | 0.730 ± 0.006 | 0.713 ± 0.006 | 0.878 ± 0.003 | 0.795 ± 0.004 | 0.393 ± 0.004 | 0.703 ± 0.007 |
| relu_mlp | 0.728 ± 0.004 | 0.729 ± 0.004 | 0.751 ± 0.003 | 0.737 ± 0.004 | 0.890 ± 0.001 | 0.813 ± 0.002 | 0.369 ± 0.002 | 0.733 ± 0.004 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training f1 beats validation by more than 0.15; **underfitting** when the training f1 is within 0.15 of always predicting the most common class; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | f1_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.435 | 0.435 | 0.202 | 0.202 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| xgboost | 0.714 | 0.705 | 0.721 | 0.713 | 0.884 | 0.878 | 0.008 | balanced |
| relu_mlp | 0.752 | 0.728 | 0.761 | 0.737 | 0.905 | 0.890 | 0.024 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/A_stage_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 56.700 |
| mean training loss, first epoch | 0.794 |
| mean training loss, last epoch | 0.517 |
| mean validation loss, first epoch | 0.646 |
| mean validation loss, best epoch | 0.556 |
| mean validation loss, last epoch | 0.566 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/A_stage_confusion.png)

majority_dummy:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 0 | 12923 | 0 |
| moderate (G3) | 0 | 15718 | 0 |
| severe (G4-G5) | 0 | 7451 | 0 |

xgboost:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 9960 | 2658 | 305 |
| moderate (G3) | 3903 | 9376 | 2439 |
| severe (G4-G5) | 292 | 1008 | 6151 |

relu_mlp:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 10080 | 2631 | 212 |
| moderate (G3) | 3717 | 9951 | 2050 |
| severe (G4-G5) | 185 | 945 | 6321 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/A_stage_calibration.png)

### 7. Pooled f1, confidence interval and subgroups

Out-of-fold f1 over all patients, with a 95% bootstrap interval:

| model | f1 | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.202 | 0.201 | 0.204 |
| xgboost | 0.713 | 0.708 | 0.717 |
| relu_mlp | 0.739 | 0.735 | 0.744 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | xgboost | relu_mlp |
|---|---|---|---|---|
| female | 17440 | 0.206 | 0.714 | 0.740 |
| male | 18652 | 0.198 | 0.712 | 0.738 |
| age < 65 | 8020 | 0.147 | 0.692 | 0.720 |
| age >= 65 | 28072 | 0.216 | 0.706 | 0.733 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS
- No creatinine or eGFR column among the inputs: PASS

### 9. Generalization on unseen patients

Final models scored once on the 9024 held-out synthetic test patients:

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.436 | 0.145 | 0.333 | 0.202 | 0.500 | 0.333 | 0.640 | 0.000 |
| xgboost | 0.704 | 0.703 | 0.726 | 0.711 | 0.878 | 0.795 | 0.394 | 0.702 |
| relu_mlp | 0.725 | 0.728 | 0.749 | 0.734 | 0.890 | 0.814 | 0.369 | 0.732 |

## Task B_onset

60463 patients (12093 of them held out as the test set), 123 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| no CKD | 55870 | 92% |
| develops CKD | 4593 | 8% |

Largest class is 12.2 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Recall is the same thing as sensitivity. For Brier, lower is better.

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.924 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.000 | 0.076 ± 0.000 | 0.070 ± 0.000 |
| xgboost | 0.836 ± 0.005 | 0.296 ± 0.008 | 0.839 ± 0.010 | 0.836 ± 0.006 | 0.438 ± 0.010 | 0.914 ± 0.004 | 0.490 ± 0.023 | 0.118 ± 0.003 |
| relu_mlp | 0.813 ± 0.005 | 0.271 ± 0.005 | 0.859 ± 0.021 | 0.810 ± 0.007 | 0.412 ± 0.007 | 0.911 ± 0.006 | 0.481 ± 0.026 | 0.127 ± 0.004 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training roc_auc beats validation by more than 0.15; **underfitting** when the training roc_auc is within 0.15 of always predicting the most common class; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | roc_auc_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.924 | 0.924 | 0.000 | 0.000 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| xgboost | 0.839 | 0.836 | 0.448 | 0.438 | 0.923 | 0.914 | 0.009 | balanced |
| relu_mlp | 0.820 | 0.813 | 0.430 | 0.412 | 0.926 | 0.911 | 0.014 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/B_onset_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 41.500 |
| mean training loss, first epoch | 0.852 |
| mean training loss, last epoch | 0.562 |
| mean validation loss, first epoch | 0.720 |
| mean validation loss, best epoch | 0.696 |
| mean validation loss, last epoch | 0.794 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/B_onset_confusion.png)

majority_dummy:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 44696 | 0 |
| develops CKD | 3674 | 0 |

xgboost:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 37368 | 7328 |
| develops CKD | 592 | 3082 |

relu_mlp:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 36320 | 8376 |
| develops CKD | 519 | 3155 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/B_onset_calibration.png)

### 7. Pooled roc_auc, confidence interval and subgroups

Out-of-fold roc_auc over all patients, with a 95% bootstrap interval:

| model | roc_auc | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.500 | 0.492 | 0.508 |
| xgboost | 0.914 | 0.910 | 0.919 |
| relu_mlp | 0.913 | 0.909 | 0.918 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | xgboost | relu_mlp |
|---|---|---|---|---|
| female | 27368 | 0.496 | 0.931 | 0.927 |
| male | 21002 | 0.504 | 0.893 | 0.896 |
| age < 65 | 33133 | 0.499 | 0.928 | 0.928 |
| age >= 65 | 15237 | 0.496 | 0.858 | 0.854 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS

### 9. Generalization on unseen patients

Final models scored once on the 12093 held-out synthetic test patients:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.924 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.076 | 0.070 |
| xgboost | 0.827 | 0.282 | 0.828 | 0.826 | 0.421 | 0.905 | 0.462 | 0.124 |
| relu_mlp | 0.797 | 0.257 | 0.880 | 0.790 | 0.397 | 0.904 | 0.456 | 0.137 |

## Task C_progression

26252 patients (5251 of them held out as the test set), 123 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| stable | 22972 | 88% |
| progressed | 3280 | 12% |

Largest class is 7.0 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Recall is the same thing as sensitivity. For Brier, lower is better.

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.875 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.000 | 0.125 ± 0.000 | 0.109 ± 0.000 |
| xgboost | 0.797 ± 0.009 | 0.352 ± 0.015 | 0.742 ± 0.029 | 0.805 ± 0.009 | 0.477 ± 0.019 | 0.853 ± 0.012 | 0.565 ± 0.025 | 0.145 ± 0.004 |
| relu_mlp | 0.781 ± 0.012 | 0.335 ± 0.014 | 0.756 ± 0.027 | 0.785 ± 0.016 | 0.463 ± 0.014 | 0.851 ± 0.013 | 0.550 ± 0.024 | 0.150 ± 0.006 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training roc_auc beats validation by more than 0.15; **underfitting** when the training roc_auc is within 0.15 of always predicting the most common class; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | roc_auc_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.875 | 0.875 | 0.000 | 0.000 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| xgboost | 0.805 | 0.797 | 0.497 | 0.477 | 0.876 | 0.853 | 0.023 | balanced |
| relu_mlp | 0.793 | 0.781 | 0.492 | 0.463 | 0.875 | 0.851 | 0.024 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/C_progression_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 38.300 |
| mean training loss, first epoch | 0.997 |
| mean training loss, last epoch | 0.678 |
| mean validation loss, first epoch | 0.885 |
| mean validation loss, best epoch | 0.833 |
| mean validation loss, last epoch | 0.921 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/C_progression_confusion.png)

majority_dummy:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 18377 | 0 |
| progressed | 2624 | 0 |

xgboost:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 14816 | 3561 |
| progressed | 677 | 1947 |

relu_mlp:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 14470 | 3907 |
| progressed | 631 | 1993 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/C_progression_calibration.png)

### 7. Pooled roc_auc, confidence interval and subgroups

Out-of-fold roc_auc over all patients, with a 95% bootstrap interval:

| model | roc_auc | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.500 | 0.489 | 0.511 |
| xgboost | 0.854 | 0.846 | 0.862 |
| relu_mlp | 0.853 | 0.845 | 0.861 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | xgboost | relu_mlp |
|---|---|---|---|---|
| female | 10604 | 0.494 | 0.854 | 0.853 |
| male | 10397 | 0.505 | 0.852 | 0.851 |
| age < 65 | 6418 | 0.493 | 0.854 | 0.858 |
| age >= 65 | 14583 | 0.507 | 0.837 | 0.832 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS

### 9. Generalization on unseen patients

Final models scored once on the 5251 held-out synthetic test patients:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.875 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.125 | 0.109 |
| xgboost | 0.803 | 0.361 | 0.752 | 0.810 | 0.488 | 0.858 | 0.581 | 0.142 |
| relu_mlp | 0.786 | 0.341 | 0.765 | 0.789 | 0.472 | 0.859 | 0.557 | 0.144 |
