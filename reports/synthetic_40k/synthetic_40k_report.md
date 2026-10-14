# Synthetic data report (40,000 patients)

**Trained on simulated patients generated from the 100-patient demo. The data holds no more real medical information than those 100 patients, so these scores do not show that a model works on real patients.**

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
| All patients | 40000 |
| CKD by lab rule | 7293 |
| CKD by diagnosis code | 6285 |
| CKD by both | 3410 |
| CKD by either (label used) | 10168 |
| End-stage / dialysis code | 982 |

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

Section 9 also scores the same final models on the real demo patients. This is the closest thing to a real-world check that the available data allows, but it is not independent: the generator was calibrated on those same patients, and the real groups are tiny.

## Task A_stage

10168 patients (2034 of them held out as the test set), 112 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| mild (G1-G2) | 2233 | 22% |
| moderate (G3) | 4751 | 47% |
| severe (G4-G5) | 3184 | 31% |

Largest class is 2.1 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Precision, recall, F1, ROC-AUC and PR-AUC are macro averages over the three classes. For Brier, lower is better.

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.467 ± 0.000 | 0.156 ± 0.000 | 0.333 ± 0.000 | 0.212 ± 0.000 | 0.500 ± 0.000 | 0.333 ± 0.000 | 0.635 ± 0.000 | 0.000 ± 0.000 |
| naive_bayes | 0.510 ± 0.063 | 0.603 ± 0.022 | 0.576 ± 0.042 | 0.514 ± 0.071 | 0.765 ± 0.043 | 0.613 ± 0.063 | 0.957 ± 0.134 | 0.436 ± 0.076 |
| xgboost | 0.778 ± 0.010 | 0.774 ± 0.010 | 0.793 ± 0.011 | 0.781 ± 0.010 | 0.919 ± 0.006 | 0.859 ± 0.010 | 0.322 ± 0.009 | 0.789 ± 0.011 |
| relu_mlp | 0.773 ± 0.009 | 0.767 ± 0.010 | 0.792 ± 0.009 | 0.776 ± 0.009 | 0.922 ± 0.006 | 0.860 ± 0.013 | 0.316 ± 0.013 | 0.790 ± 0.008 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training f1 beats validation by more than 0.15; **underfitting** when the training f1 is within 0.15 of the dummy's; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | f1_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.467 | 0.467 | 0.212 | 0.212 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| naive_bayes | 0.508 | 0.510 | 0.513 | 0.514 | 0.767 | 0.765 | -0.001 | balanced |
| xgboost | 0.799 | 0.778 | 0.801 | 0.781 | 0.934 | 0.919 | 0.020 | balanced |
| relu_mlp | 0.811 | 0.773 | 0.814 | 0.776 | 0.943 | 0.922 | 0.038 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/A_stage_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 45.600 |
| mean training loss, first epoch | 0.970 |
| mean training loss, last epoch | 0.336 |
| mean validation loss, first epoch | 0.805 |
| mean validation loss, best epoch | 0.481 |
| mean validation loss, last epoch | 0.542 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/A_stage_confusion.png)

majority_dummy:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 0 | 1786 | 0 |
| moderate (G3) | 0 | 3801 | 0 |
| severe (G4-G5) | 0 | 2547 | 0 |

naive_bayes:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 1638 | 130 | 18 |
| moderate (G3) | 2346 | 1154 | 301 |
| severe (G4-G5) | 838 | 513 | 1196 |

xgboost:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 1510 | 270 | 6 |
| moderate (G3) | 544 | 2768 | 489 |
| severe (G4-G5) | 15 | 469 | 2063 |

relu_mlp:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 1511 | 271 | 4 |
| moderate (G3) | 583 | 2693 | 525 |
| severe (G4-G5) | 10 | 406 | 2131 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/A_stage_calibration.png)

### 7. Pooled f1, confidence interval and subgroups

Out-of-fold f1 over all patients, with a 95% bootstrap interval:

| model | f1 | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.212 | 0.209 | 0.216 |
| naive_bayes | 0.499 | 0.489 | 0.510 |
| xgboost | 0.783 | 0.774 | 0.792 |
| relu_mlp | 0.782 | 0.774 | 0.791 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | naive_bayes | xgboost | relu_mlp |
|---|---|---|---|---|---|
| female | 2847 | 0.176 | 0.427 | 0.744 | 0.747 |
| male | 5287 | 0.230 | 0.518 | 0.790 | 0.787 |
| age < 65 | 2544 | 0.199 | 0.435 | 0.796 | 0.813 |
| age >= 65 | 5590 | 0.218 | 0.516 | 0.775 | 0.768 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS
- No creatinine or eGFR column among the inputs: PASS

### 9. Generalization on unseen patients

Final models scored once on the 2034 held-out synthetic test patients:

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.467 | 0.156 | 0.333 | 0.212 | 0.500 | 0.333 | 0.635 | 0.000 |
| naive_bayes | 0.517 | 0.587 | 0.572 | 0.523 | 0.779 | 0.639 | 0.934 | 0.424 |
| xgboost | 0.775 | 0.771 | 0.786 | 0.777 | 0.921 | 0.863 | 0.316 | 0.785 |
| relu_mlp | 0.775 | 0.769 | 0.796 | 0.778 | 0.924 | 0.865 | 0.311 | 0.791 |

The same final models scored on the real demo patients (mild (G1-G2): 8, moderate (G3): 13, severe (G4-G5): 10). `nan` means the metric cannot be computed for a group this small:

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.419 | 0.140 | 0.333 | 0.197 | 0.500 | 0.333 | 0.657 | 0.000 |
| naive_bayes | 0.548 | 0.571 | 0.562 | 0.556 | 0.690 | 0.527 | 0.871 | 0.481 |
| xgboost | 0.645 | 0.657 | 0.663 | 0.657 | 0.855 | 0.774 | 0.444 | 0.627 |
| relu_mlp | 0.742 | 0.756 | 0.763 | 0.756 | 0.880 | 0.802 | 0.402 | 0.787 |

## Task B_onset

8240 patients (1648 of them held out as the test set), 127 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| no CKD | 7659 | 93% |
| develops CKD | 581 | 7% |

Largest class is 13.2 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Recall is the same thing as sensitivity. For Brier, lower is better.

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.929 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.000 | 0.071 ± 0.000 | 0.066 ± 0.000 |
| naive_bayes | 0.295 ± 0.020 | 0.090 ± 0.002 | 0.985 ± 0.014 | 0.243 ± 0.023 | 0.165 ± 0.003 | 0.617 ± 0.008 | 0.090 ± 0.002 | 0.705 ± 0.020 |
| xgboost | 0.903 ± 0.010 | 0.415 ± 0.028 | 0.906 ± 0.033 | 0.903 ± 0.010 | 0.569 ± 0.030 | 0.970 ± 0.006 | 0.704 ± 0.051 | 0.063 ± 0.007 |
| relu_mlp | 0.885 ± 0.018 | 0.373 ± 0.037 | 0.890 ± 0.043 | 0.885 ± 0.019 | 0.524 ± 0.039 | 0.955 ± 0.009 | 0.625 ± 0.042 | 0.082 ± 0.012 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training roc_auc beats validation by more than 0.15; **underfitting** when the training roc_auc is within 0.15 of the dummy's; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | roc_auc_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.929 | 0.929 | 0.000 | 0.000 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| naive_bayes | 0.294 | 0.295 | 0.165 | 0.165 | 0.620 | 0.617 | 0.003 | underfitting |
| xgboost | 0.915 | 0.903 | 0.623 | 0.569 | 0.986 | 0.970 | 0.016 | balanced |
| relu_mlp | 0.895 | 0.885 | 0.570 | 0.524 | 0.973 | 0.955 | 0.018 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/B_onset_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 39.300 |
| mean training loss, first epoch | 1.155 |
| mean training loss, last epoch | 0.163 |
| mean validation loss, first epoch | 0.993 |
| mean validation loss, best epoch | 0.465 |
| mean validation loss, last epoch | 1.178 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/B_onset_confusion.png)

majority_dummy:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 6127 | 0 |
| develops CKD | 465 | 0 |

naive_bayes:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 1426 | 4701 |
| develops CKD | 6 | 459 |

xgboost:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 5531 | 596 |
| develops CKD | 44 | 421 |

relu_mlp:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 5459 | 668 |
| develops CKD | 52 | 413 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/B_onset_calibration.png)

### 7. Pooled roc_auc, confidence interval and subgroups

Out-of-fold roc_auc over all patients, with a 95% bootstrap interval:

| model | roc_auc | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.499 | 0.474 | 0.523 |
| naive_bayes | 0.624 | 0.616 | 0.632 |
| xgboost | 0.970 | 0.965 | 0.975 |
| relu_mlp | 0.956 | 0.949 | 0.963 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | naive_bayes | xgboost | relu_mlp |
|---|---|---|---|---|---|
| female | 3454 | 0.548 | 0.635 | 0.981 | 0.960 |
| male | 3138 | 0.484 | 0.614 | 0.954 | 0.943 |
| age < 65 | 3599 | 0.482 | 0.629 | 0.964 | 0.956 |
| age >= 65 | 2993 | 0.523 | 0.619 | 0.977 | 0.957 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS

### 9. Generalization on unseen patients

Final models scored once on the 1648 held-out synthetic test patients:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.930 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.070 | 0.065 |
| naive_bayes | 0.301 | 0.091 | 1.000 | 0.248 | 0.168 | 0.627 | 0.092 | 0.699 |
| xgboost | 0.895 | 0.392 | 0.897 | 0.895 | 0.546 | 0.971 | 0.735 | 0.066 |
| relu_mlp | 0.882 | 0.363 | 0.888 | 0.882 | 0.515 | 0.956 | 0.712 | 0.079 |

The same final models scored on the real demo patients (no CKD: 19, develops CKD: 1). `nan` means the metric cannot be computed for a group this small:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.950 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.050 | 0.048 |
| naive_bayes | 0.100 | 0.053 | 1.000 | 0.053 | 0.100 | 0.526 | 0.053 | 0.900 |
| xgboost | 0.850 | 0.250 | 1.000 | 0.842 | 0.400 | 1.000 | 1.000 | 0.111 |
| relu_mlp | 0.900 | 0.333 | 1.000 | 0.895 | 0.500 | 0.895 | 0.333 | 0.091 |

## Task C_progression

4347 patients (870 of them held out as the test set), 127 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| stable | 3547 | 82% |
| progressed | 800 | 18% |

Largest class is 4.4 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Recall is the same thing as sensitivity. For Brier, lower is better.

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.816 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.000 | 0.184 ± 0.000 | 0.150 ± 0.000 |
| naive_bayes | 0.273 ± 0.010 | 0.200 ± 0.003 | 0.985 ± 0.016 | 0.113 ± 0.013 | 0.333 ± 0.005 | 0.550 ± 0.008 | 0.200 ± 0.003 | 0.727 ± 0.010 |
| xgboost | 0.803 ± 0.017 | 0.478 ± 0.028 | 0.738 ± 0.048 | 0.818 ± 0.018 | 0.580 ± 0.031 | 0.867 ± 0.020 | 0.635 ± 0.055 | 0.141 ± 0.007 |
| relu_mlp | 0.763 ± 0.024 | 0.418 ± 0.035 | 0.713 ± 0.038 | 0.775 ± 0.026 | 0.527 ± 0.036 | 0.820 ± 0.025 | 0.562 ± 0.064 | 0.165 ± 0.014 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training roc_auc beats validation by more than 0.15; **underfitting** when the training roc_auc is within 0.15 of the dummy's; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | roc_auc_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.816 | 0.816 | 0.000 | 0.000 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| naive_bayes | 0.277 | 0.273 | 0.337 | 0.333 | 0.556 | 0.550 | 0.006 | underfitting |
| xgboost | 0.841 | 0.803 | 0.662 | 0.580 | 0.925 | 0.867 | 0.059 | balanced |
| relu_mlp | 0.793 | 0.763 | 0.586 | 0.527 | 0.872 | 0.820 | 0.052 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/C_progression_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 39.800 |
| mean training loss, first epoch | 1.105 |
| mean training loss, last epoch | 0.386 |
| mean validation loss, first epoch | 1.057 |
| mean validation loss, best epoch | 0.846 |
| mean validation loss, last epoch | 1.342 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/C_progression_confusion.png)

majority_dummy:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 2837 | 0 |
| progressed | 640 | 0 |

naive_bayes:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 304 | 2533 |
| progressed | 8 | 632 |

xgboost:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 2337 | 500 |
| progressed | 168 | 472 |

relu_mlp:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 2226 | 611 |
| progressed | 186 | 454 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/C_progression_calibration.png)

### 7. Pooled roc_auc, confidence interval and subgroups

Out-of-fold roc_auc over all patients, with a 95% bootstrap interval:

| model | roc_auc | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.497 | 0.473 | 0.521 |
| naive_bayes | 0.552 | 0.543 | 0.560 |
| xgboost | 0.868 | 0.854 | 0.884 |
| relu_mlp | 0.826 | 0.809 | 0.844 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | naive_bayes | xgboost | relu_mlp |
|---|---|---|---|---|---|
| female | 1940 | 0.506 | 0.537 | 0.822 | 0.754 |
| male | 1537 | 0.490 | 0.568 | 0.901 | 0.878 |
| age < 65 | 1556 | 0.494 | 0.578 | 0.882 | 0.850 |
| age >= 65 | 1921 | 0.501 | 0.530 | 0.849 | 0.800 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS

### 9. Generalization on unseen patients

Final models scored once on the 870 held-out synthetic test patients:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.816 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.184 | 0.150 |
| naive_bayes | 0.284 | 0.204 | 0.994 | 0.124 | 0.338 | 0.559 | 0.203 | 0.716 |
| xgboost | 0.793 | 0.454 | 0.613 | 0.834 | 0.521 | 0.835 | 0.574 | 0.144 |
| relu_mlp | 0.771 | 0.416 | 0.600 | 0.810 | 0.491 | 0.803 | 0.505 | 0.154 |

The same final models scored on the real demo patients (stable: 10, progressed: 2). `nan` means the metric cannot be computed for a group this small:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.833 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.167 | 0.139 |
| naive_bayes | 0.333 | 0.200 | 1.000 | 0.200 | 0.333 | 0.600 | 0.200 | 0.667 |
| xgboost | 0.917 | 0.667 | 1.000 | 0.900 | 0.800 | 1.000 | 1.000 | 0.073 |
| relu_mlp | 0.833 | 0.500 | 0.500 | 0.900 | 0.500 | 0.950 | 0.833 | 0.093 |
