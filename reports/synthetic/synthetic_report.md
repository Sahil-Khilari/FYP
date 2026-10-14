# Synthetic data report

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
| All patients | 10000 |
| CKD by lab rule | 1832 |
| CKD by diagnosis code | 1639 |
| CKD by both | 891 |
| CKD by either (label used) | 2580 |
| End-stage / dialysis code | 252 |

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

2580 patients (516 of them held out as the test set), 112 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| mild (G1-G2) | 551 | 21% |
| moderate (G3) | 1197 | 46% |
| severe (G4-G5) | 832 | 32% |

Largest class is 2.2 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Precision, recall, F1, ROC-AUC and PR-AUC are macro averages over the three classes. For Brier, lower is better.

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.464 ± 0.001 | 0.155 ± 0.000 | 0.333 ± 0.000 | 0.211 ± 0.000 | 0.500 ± 0.000 | 0.333 ± 0.000 | 0.635 ± 0.000 | 0.000 ± 0.000 |
| naive_bayes | 0.336 ± 0.034 | 0.536 ± 0.036 | 0.449 ± 0.031 | 0.309 ± 0.037 | 0.665 ± 0.013 | 0.481 ± 0.007 | 1.325 ± 0.066 | 0.211 ± 0.060 |
| xgboost | 0.760 ± 0.023 | 0.755 ± 0.024 | 0.773 ± 0.022 | 0.761 ± 0.024 | 0.912 ± 0.010 | 0.845 ± 0.021 | 0.332 ± 0.017 | 0.770 ± 0.023 |
| relu_mlp | 0.749 ± 0.029 | 0.743 ± 0.030 | 0.768 ± 0.027 | 0.751 ± 0.030 | 0.906 ± 0.011 | 0.837 ± 0.021 | 0.348 ± 0.018 | 0.764 ± 0.026 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training f1 beats validation by more than 0.15; **underfitting** when the training f1 is within 0.15 of the dummy's; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | f1_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.464 | 0.464 | 0.211 | 0.211 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| naive_bayes | 0.347 | 0.336 | 0.326 | 0.309 | 0.671 | 0.665 | 0.017 | underfitting |
| xgboost | 0.837 | 0.760 | 0.837 | 0.761 | 0.959 | 0.912 | 0.076 | balanced |
| relu_mlp | 0.806 | 0.749 | 0.808 | 0.751 | 0.941 | 0.906 | 0.057 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/A_stage_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 48.800 |
| mean training loss, first epoch | 1.077 |
| mean training loss, last epoch | 0.277 |
| mean validation loss, first epoch | 1.031 |
| mean validation loss, best epoch | 0.530 |
| mean validation loss, last epoch | 0.634 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/A_stage_confusion.png)

majority_dummy:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 0 | 441 | 0 |
| moderate (G3) | 0 | 957 | 0 |
| severe (G4-G5) | 0 | 666 | 0 |

naive_bayes:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 430 | 6 | 5 |
| moderate (G3) | 834 | 33 | 90 |
| severe (G4-G5) | 441 | 15 | 210 |

xgboost:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 354 | 85 | 2 |
| moderate (G3) | 151 | 679 | 127 |
| severe (G4-G5) | 6 | 116 | 544 |

relu_mlp:

| true \ predicted | mild (G1-G2) | moderate (G3) | severe (G4-G5) |
|---|---|---|---|
| mild (G1-G2) | 359 | 77 | 5 |
| moderate (G3) | 157 | 654 | 146 |
| severe (G4-G5) | 4 | 110 | 552 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/A_stage_calibration.png)

### 7. Pooled f1, confidence interval and subgroups

Out-of-fold f1 over all patients, with a 95% bootstrap interval:

| model | f1 | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.211 | 0.205 | 0.219 |
| naive_bayes | 0.300 | 0.281 | 0.318 |
| xgboost | 0.765 | 0.746 | 0.783 |
| relu_mlp | 0.760 | 0.741 | 0.778 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | naive_bayes | xgboost | relu_mlp |
|---|---|---|---|---|---|
| female | 736 | 0.174 | 0.231 | 0.718 | 0.726 |
| male | 1328 | 0.229 | 0.324 | 0.773 | 0.761 |
| age < 65 | 661 | 0.196 | 0.268 | 0.760 | 0.757 |
| age >= 65 | 1403 | 0.218 | 0.307 | 0.763 | 0.758 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS
- No creatinine or eGFR column among the inputs: PASS

### 9. Generalization on unseen patients

Final models scored once on the 516 held-out synthetic test patients:

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.465 | 0.155 | 0.333 | 0.212 | 0.500 | 0.333 | 0.635 | 0.000 |
| naive_bayes | 0.337 | 0.620 | 0.447 | 0.317 | 0.667 | 0.490 | 1.312 | 0.169 |
| xgboost | 0.764 | 0.761 | 0.778 | 0.768 | 0.920 | 0.859 | 0.316 | 0.776 |
| relu_mlp | 0.756 | 0.749 | 0.775 | 0.759 | 0.902 | 0.821 | 0.350 | 0.769 |

The same final models scored on the real demo patients (mild (G1-G2): 8, moderate (G3): 13, severe (G4-G5): 10). `nan` means the metric cannot be computed for a group this small:

| model | accuracy | precision | recall | f1 | roc_auc | pr_auc | brier | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.419 | 0.140 | 0.333 | 0.197 | 0.500 | 0.333 | 0.657 | 0.000 |
| naive_bayes | 0.387 | 0.765 | 0.459 | 0.354 | 0.626 | 0.508 | 1.226 | 0.217 |
| xgboost | 0.645 | 0.650 | 0.679 | 0.653 | 0.861 | 0.787 | 0.435 | 0.648 |
| relu_mlp | 0.677 | 0.708 | 0.704 | 0.688 | 0.879 | 0.837 | 0.457 | 0.743 |

## Task B_onset

2043 patients (409 of them held out as the test set), 127 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| no CKD | 1898 | 93% |
| develops CKD | 145 | 7% |

Largest class is 13.1 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Recall is the same thing as sensitivity. For Brier, lower is better.

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.929 ± 0.001 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.000 | 0.071 ± 0.001 | 0.066 ± 0.001 |
| naive_bayes | 0.383 ± 0.040 | 0.100 ± 0.004 | 0.965 ± 0.040 | 0.338 ± 0.046 | 0.182 ± 0.007 | 0.652 ± 0.014 | 0.100 ± 0.004 | 0.617 ± 0.040 |
| xgboost | 0.930 ± 0.010 | 0.503 ± 0.048 | 0.809 ± 0.111 | 0.939 ± 0.010 | 0.619 ± 0.062 | 0.966 ± 0.012 | 0.719 ± 0.098 | 0.048 ± 0.005 |
| relu_mlp | 0.850 ± 0.040 | 0.306 ± 0.044 | 0.814 ± 0.096 | 0.853 ± 0.047 | 0.441 ± 0.049 | 0.929 ± 0.025 | 0.579 ± 0.089 | 0.101 ± 0.016 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training roc_auc beats validation by more than 0.15; **underfitting** when the training roc_auc is within 0.15 of the dummy's; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | roc_auc_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.929 | 0.929 | 0.000 | 0.000 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| naive_bayes | 0.384 | 0.383 | 0.188 | 0.182 | 0.670 | 0.652 | 0.018 | balanced |
| xgboost | 0.965 | 0.930 | 0.802 | 0.619 | 0.999 | 0.966 | 0.033 | balanced |
| relu_mlp | 0.874 | 0.850 | 0.529 | 0.441 | 0.960 | 0.929 | 0.031 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/B_onset_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 43.200 |
| mean training loss, first epoch | 1.249 |
| mean training loss, last epoch | 0.136 |
| mean validation loss, first epoch | 1.212 |
| mean validation loss, best epoch | 0.695 |
| mean validation loss, last epoch | 1.493 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/B_onset_confusion.png)

majority_dummy:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 1518 | 0 |
| develops CKD | 116 | 0 |

naive_bayes:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 479 | 1039 |
| develops CKD | 4 | 112 |

xgboost:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 1428 | 90 |
| develops CKD | 21 | 95 |

relu_mlp:

| true \ predicted | no CKD | develops CKD |
|---|---|---|
| no CKD | 1314 | 204 |
| develops CKD | 25 | 91 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/B_onset_calibration.png)

### 7. Pooled roc_auc, confidence interval and subgroups

Out-of-fold roc_auc over all patients, with a 95% bootstrap interval:

| model | roc_auc | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.494 | 0.442 | 0.543 |
| naive_bayes | 0.663 | 0.641 | 0.684 |
| xgboost | 0.968 | 0.955 | 0.977 |
| relu_mlp | 0.929 | 0.910 | 0.947 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | naive_bayes | xgboost | relu_mlp |
|---|---|---|---|---|---|
| female | 838 | 0.426 | 0.678 | 0.971 | 0.931 |
| male | 796 | 0.500 | 0.630 | 0.953 | 0.902 |
| age < 65 | 899 | 0.513 | 0.664 | 0.969 | 0.942 |
| age >= 65 | 735 | 0.468 | 0.663 | 0.966 | 0.903 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS

### 9. Generalization on unseen patients

Final models scored once on the 409 held-out synthetic test patients:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.929 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.071 | 0.066 |
| naive_bayes | 0.298 | 0.087 | 0.931 | 0.250 | 0.158 | 0.590 | 0.085 | 0.702 |
| xgboost | 0.934 | 0.521 | 0.862 | 0.939 | 0.649 | 0.966 | 0.808 | 0.042 |
| relu_mlp | 0.895 | 0.375 | 0.724 | 0.908 | 0.494 | 0.908 | 0.556 | 0.087 |

The same final models scored on the real demo patients (no CKD: 19, develops CKD: 1). `nan` means the metric cannot be computed for a group this small:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.950 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.050 | 0.048 |
| naive_bayes | 0.150 | 0.056 | 1.000 | 0.105 | 0.105 | 0.553 | 0.056 | 0.850 |
| xgboost | 0.900 | 0.333 | 1.000 | 0.895 | 0.500 | 0.947 | 0.500 | 0.084 |
| relu_mlp | 0.950 | 0.500 | 1.000 | 0.947 | 0.667 | 0.947 | 0.500 | 0.104 |

## Task C_progression

1121 patients (225 of them held out as the test set), 127 input features.

### 1. Class imbalance

| class | patients | share |
|---|---|---|
| stable | 915 | 82% |
| progressed | 206 | 18% |

Largest class is 4.4 times the smallest. Handled by: class-weighted loss in the ReLU network, class-balanced sample weights in XGBoost, and stratified folds that keep the class mix the same in every fold. Naive Bayes is not reweighted.

### 2. Metrics on validation folds

5 folds x 2 repeats, split by patient. Mean ± standard deviation across folds. Recall is the same thing as sensitivity. For Brier, lower is better.

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.816 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.500 ± 0.000 | 0.184 ± 0.000 | 0.150 ± 0.000 |
| naive_bayes | 0.348 ± 0.036 | 0.215 ± 0.007 | 0.961 ± 0.032 | 0.209 ± 0.049 | 0.352 ± 0.009 | 0.588 ± 0.015 | 0.215 ± 0.006 | 0.652 ± 0.036 |
| xgboost | 0.818 ± 0.031 | 0.512 ± 0.064 | 0.682 ± 0.070 | 0.849 ± 0.041 | 0.581 ± 0.047 | 0.849 ± 0.038 | 0.577 ± 0.071 | 0.132 ± 0.016 |
| relu_mlp | 0.727 ± 0.033 | 0.370 ± 0.042 | 0.682 ± 0.121 | 0.737 ± 0.049 | 0.477 ± 0.058 | 0.791 ± 0.030 | 0.504 ± 0.082 | 0.182 ± 0.016 |

### 3. Overfitting vs. underfitting

Each model is scored on the patients it trained on and on the held-out patients. Reading: **overfitting** when the training roc_auc beats validation by more than 0.15; **underfitting** when the training roc_auc is within 0.15 of the dummy's; otherwise **balanced**.

| model | accuracy_train | accuracy_validation | f1_train | f1_validation | roc_auc_train | roc_auc_validation | roc_auc_gap | reading |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.816 | 0.816 | 0.000 | 0.000 | 0.500 | 0.500 | 0.000 | reference (learns nothing) |
| naive_bayes | 0.349 | 0.348 | 0.361 | 0.352 | 0.601 | 0.588 | 0.014 | underfitting |
| xgboost | 0.919 | 0.818 | 0.817 | 0.581 | 0.983 | 0.849 | 0.134 | balanced |
| relu_mlp | 0.771 | 0.727 | 0.569 | 0.477 | 0.871 | 0.791 | 0.080 | balanced |

The reading is a mechanical rule. A perfect training score next to a much lower validation score means the model memorized the training patients, whatever the label says.

### 4. Training loss and validation loss (ReLU network)

Only the ReLU network has a loss curve. Its validation loss comes from a small slice of the training fold that is held out for early stopping.

![Loss curves](figures/C_progression_loss.png)

| measure | value |
|---|---|
| folds with a validation split | 10 of 10 |
| mean epochs trained | 47.700 |
| mean training loss, first epoch | 1.129 |
| mean training loss, last epoch | 0.332 |
| mean validation loss, first epoch | 1.122 |
| mean validation loss, best epoch | 0.880 |
| mean validation loss, last epoch | 1.360 |

### 5. Confusion matrices

Built from out-of-fold predictions averaged over the repeats, so every patient is counted once. Rows are the true class, columns the predicted class.

![Confusion matrices](figures/C_progression_confusion.png)

majority_dummy:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 731 | 0 |
| progressed | 165 | 0 |

naive_bayes:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 141 | 590 |
| progressed | 6 | 159 |

xgboost:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 628 | 103 |
| progressed | 55 | 110 |

relu_mlp:

| true \ predicted | stable | progressed |
|---|---|---|
| stable | 546 | 185 |
| progressed | 55 | 110 |

### 6. Model calibration

A well-calibrated model sits on the dashed line: when it says 30%, the class is true about 30% of the time. The Brier score in section 2 measures the same thing as one number.

![Calibration](figures/C_progression_calibration.png)

### 7. Pooled roc_auc, confidence interval and subgroups

Out-of-fold roc_auc over all patients, with a 95% bootstrap interval:

| model | roc_auc | ci_low | ci_high |
|---|---|---|---|
| majority_dummy | 0.493 | 0.457 | 0.535 |
| naive_bayes | 0.595 | 0.575 | 0.617 |
| xgboost | 0.852 | 0.819 | 0.880 |
| relu_mlp | 0.792 | 0.758 | 0.828 |

By subgroup (`nan` means it cannot be computed for that group):

| group | n | majority_dummy | naive_bayes | xgboost | relu_mlp |
|---|---|---|---|---|---|
| female | 498 | 0.468 | 0.598 | 0.826 | 0.716 |
| male | 398 | 0.517 | 0.592 | 0.866 | 0.855 |
| age < 65 | 399 | 0.487 | 0.577 | 0.854 | 0.812 |
| age >= 65 | 497 | 0.499 | 0.609 | 0.849 | 0.774 |

### 8. Checks

- ReLU network training loss fell in every fold: PASS
- No NaN in losses or predictions: PASS
- No patient in both train and validation: PASS
- No patient in both the training data and the test set: PASS

### 9. Generalization on unseen patients

Final models scored once on the 225 held-out synthetic test patients:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.818 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.182 | 0.149 |
| naive_bayes | 0.333 | 0.212 | 0.976 | 0.190 | 0.348 | 0.583 | 0.211 | 0.667 |
| xgboost | 0.791 | 0.446 | 0.610 | 0.832 | 0.515 | 0.804 | 0.526 | 0.152 |
| relu_mlp | 0.676 | 0.314 | 0.659 | 0.679 | 0.425 | 0.743 | 0.415 | 0.209 |

The same final models scored on the real demo patients (stable: 10, progressed: 2). `nan` means the metric cannot be computed for a group this small:

| model | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc | brier |
|---|---|---|---|---|---|---|---|---|
| majority_dummy | 0.833 | 0.000 | 0.000 | 1.000 | 0.000 | 0.500 | 0.167 | 0.139 |
| naive_bayes | 0.500 | 0.250 | 1.000 | 0.400 | 0.400 | 0.700 | 0.250 | 0.500 |
| xgboost | 0.917 | 1.000 | 0.500 | 1.000 | 0.667 | 0.950 | 0.833 | 0.077 |
| relu_mlp | 0.917 | 1.000 | 0.500 | 1.000 | 0.667 | 1.000 | 1.000 | 0.070 |
