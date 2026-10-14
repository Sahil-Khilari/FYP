# Tuning report: Synthetic data report (40,000 patients)

Each model's settings were tuned for F1 by cross-validation on the development patients (80%). The decision cutoff was chosen on those patients too. The test patients (20%, the same ones as in the main report) were used once, at the end.

## Task B_onset

6592 development patients, 1648 test patients, 7.1% positive.

Scores on the test patients:

| model | version | cutoff | f1 | precision | recall | specificity | accuracy | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned, cutoff 0.5 | 0.500 | 0.546 | 0.392 | 0.897 | 0.895 | 0.895 | 0.971 | 0.735 |
| xgboost | untuned, tuned cutoff | 0.760 | 0.699 | 0.620 | 0.802 | 0.963 | 0.951 | 0.971 | 0.735 |
| xgboost | tuned settings and cutoff | 0.277 | 0.739 | 0.721 | 0.759 | 0.978 | 0.962 | 0.976 | 0.826 |
| relu_mlp | untuned, cutoff 0.5 | 0.500 | 0.515 | 0.363 | 0.888 | 0.882 | 0.882 | 0.956 | 0.712 |
| relu_mlp | untuned, tuned cutoff | 0.795 | 0.607 | 0.506 | 0.759 | 0.944 | 0.931 | 0.956 | 0.712 |
| relu_mlp | tuned settings and cutoff | 0.216 | 0.597 | 0.492 | 0.759 | 0.941 | 0.928 | 0.958 | 0.731 |

xgboost: 2 trials, cross-validated F1 0.690, cutoff 0.277.

```
{
  "n_estimators": 275,
  "max_depth": 10,
  "learning_rate": 0.1205712628744377,
  "subsample": 0.7993292420985183,
  "colsample_bytree": 0.40921304830970556,
  "min_child_weight": 1.5957084694148351,
  "reg_lambda": 0.0017073967431528124,
  "reg_alpha": 2.9154431891537547,
  "class_weighting": false
}
```

relu_mlp: 2 trials, cross-validated F1 0.609, cutoff 0.216.

```
{
  "n_layers": 1,
  "first_layer": 256,
  "dropout": 0.21597250932105788,
  "lr": 0.0003823475224675188,
  "weight_decay": 0.0002801635158716264,
  "batch_size": 256,
  "class_weighting": false
}
```

## Task C_progression

3477 development patients, 870 test patients, 18.4% positive.

Scores on the test patients:

| model | version | cutoff | f1 | precision | recall | specificity | accuracy | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned, cutoff 0.5 | 0.500 | 0.521 | 0.454 | 0.613 | 0.834 | 0.793 | 0.835 | 0.574 |
| xgboost | untuned, tuned cutoff | 0.596 | 0.565 | 0.550 | 0.581 | 0.893 | 0.836 | 0.835 | 0.574 |
| xgboost | tuned settings and cutoff | 0.190 | 0.590 | 0.605 | 0.575 | 0.915 | 0.853 | 0.848 | 0.609 |
| relu_mlp | untuned, cutoff 0.5 | 0.500 | 0.491 | 0.416 | 0.600 | 0.810 | 0.771 | 0.803 | 0.505 |
| relu_mlp | untuned, tuned cutoff | 0.655 | 0.533 | 0.562 | 0.506 | 0.911 | 0.837 | 0.803 | 0.505 |
| relu_mlp | tuned settings and cutoff | 0.622 | 0.545 | 0.540 | 0.550 | 0.894 | 0.831 | 0.815 | 0.537 |

xgboost: 2 trials, cross-validated F1 0.604, cutoff 0.190.

```
{
  "n_estimators": 275,
  "max_depth": 10,
  "learning_rate": 0.1205712628744377,
  "subsample": 0.7993292420985183,
  "colsample_bytree": 0.40921304830970556,
  "min_child_weight": 1.5957084694148351,
  "reg_lambda": 0.0017073967431528124,
  "reg_alpha": 2.9154431891537547,
  "class_weighting": false
}
```

relu_mlp: 2 trials, cross-validated F1 0.579, cutoff 0.622.

```
{
  "n_layers": 2,
  "first_layer": 32,
  "dropout": 0.07799726016810132,
  "lr": 0.00013066739238053285,
  "weight_decay": 0.0029154431891537554,
  "batch_size": 128,
  "class_weighting": true
}
```

