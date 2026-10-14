# Tuning report: Synthetic data report (40,000 patients)

Each model's settings were tuned for F1 by cross-validation on the development patients (80%). The decision cutoff was chosen on those patients too. The test patients (20%, the same ones as in the main report) were used once, at the end.

## Task B_onset

6592 development patients, 1648 test patients, 7.1% positive.

Scores on the test patients:

| model | version | cutoff | f1 | precision | recall | specificity | accuracy | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned, cutoff 0.5 | 0.500 | 0.546 | 0.392 | 0.897 | 0.895 | 0.895 | 0.971 | 0.735 |
| xgboost | untuned, tuned cutoff | 0.801 | 0.688 | 0.635 | 0.750 | 0.967 | 0.952 | 0.971 | 0.735 |
| xgboost | tuned settings and cutoff | 0.608 | 0.737 | 0.695 | 0.784 | 0.974 | 0.961 | 0.979 | 0.828 |
| relu_mlp | untuned, cutoff 0.5 | 0.500 | 0.515 | 0.363 | 0.888 | 0.882 | 0.882 | 0.956 | 0.712 |
| relu_mlp | untuned, tuned cutoff | 0.847 | 0.614 | 0.565 | 0.672 | 0.961 | 0.941 | 0.956 | 0.712 |
| relu_mlp | tuned settings and cutoff | 0.330 | 0.644 | 0.626 | 0.664 | 0.970 | 0.948 | 0.962 | 0.741 |

xgboost: 60 trials, cross-validated F1 0.735, cutoff 0.608.

```
{
  "n_estimators": 460,
  "max_depth": 10,
  "learning_rate": 0.023535555003730776,
  "subsample": 0.8763690014679322,
  "colsample_bytree": 0.5679898936872338,
  "min_child_weight": 9.258479433063835,
  "reg_lambda": 1.5899168192432405,
  "reg_alpha": 0.009945964576658969,
  "class_weighting": true
}
```

relu_mlp: 30 trials, cross-validated F1 0.638, cutoff 0.330.

```
{
  "n_layers": 1,
  "first_layer": 256,
  "dropout": 0.15464571024104204,
  "lr": 0.0001596633479731553,
  "weight_decay": 0.007295847063825247,
  "batch_size": 64,
  "class_weighting": false
}
```

## Task C_progression

3477 development patients, 870 test patients, 18.4% positive.

Scores on the test patients:

| model | version | cutoff | f1 | precision | recall | specificity | accuracy | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned, cutoff 0.5 | 0.500 | 0.521 | 0.454 | 0.613 | 0.834 | 0.793 | 0.835 | 0.574 |
| xgboost | untuned, tuned cutoff | 0.572 | 0.556 | 0.528 | 0.588 | 0.882 | 0.828 | 0.835 | 0.574 |
| xgboost | tuned settings and cutoff | 0.488 | 0.570 | 0.600 | 0.544 | 0.918 | 0.849 | 0.861 | 0.614 |
| relu_mlp | untuned, cutoff 0.5 | 0.500 | 0.491 | 0.416 | 0.600 | 0.810 | 0.771 | 0.803 | 0.505 |
| relu_mlp | untuned, tuned cutoff | 0.659 | 0.528 | 0.559 | 0.500 | 0.911 | 0.836 | 0.803 | 0.505 |
| relu_mlp | tuned settings and cutoff | 0.322 | 0.548 | 0.580 | 0.519 | 0.915 | 0.843 | 0.817 | 0.548 |

xgboost: 60 trials, cross-validated F1 0.649, cutoff 0.488.

```
{
  "n_estimators": 367,
  "max_depth": 8,
  "learning_rate": 0.016122521514569357,
  "subsample": 0.9670643389228126,
  "colsample_bytree": 0.30376626522350514,
  "min_child_weight": 3.5274488469884697,
  "reg_lambda": 0.00285702692144634,
  "reg_alpha": 0.04998950255489919,
  "class_weighting": true
}
```

relu_mlp: 30 trials, cross-validated F1 0.581, cutoff 0.322.

```
{
  "n_layers": 3,
  "first_layer": 128,
  "dropout": 0.30623329951020684,
  "lr": 0.001180134496893462,
  "weight_decay": 1.3699523708406375e-06,
  "batch_size": 256,
  "class_weighting": false
}
```

