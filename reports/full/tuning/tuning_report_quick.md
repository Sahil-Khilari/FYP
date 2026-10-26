# Tuning report: MIMIC-IV v3.1 results

Each model's settings were tuned for F1 by cross-validation on the development patients (80%). The decision rule (probability cutoff, or class weights for the three-class stage task) was chosen on those patients too. The test patients (20%, the same ones as in the main report) were used once, at the end. For the stage task, precision, recall, F1, ROC-AUC and PR-AUC are macro averages.

## Task A_stage

36092 development patients, 9024 test patients, class counts [16154, 19648, 9314].

Scores on the test patients:

| model | version | rule | accuracy | precision | recall | f1 | roc_auc | pr_auc | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned | weights 1/1/1 | 0.704 | 0.703 | 0.726 | 0.711 | 0.878 | 0.795 | 0.702 |
| xgboost | untuned, tuned decision rule | weights 1/1.4/0.8 | 0.718 | 0.732 | 0.719 | 0.725 | 0.878 | 0.795 | 0.697 |
| xgboost | tuned settings and decision rule | weights 1/1.1/1.3 | 0.735 | 0.752 | 0.739 | 0.745 | 0.890 | 0.817 | 0.724 |
| relu_mlp | untuned | weights 1/1/1 | 0.723 | 0.726 | 0.749 | 0.733 | 0.890 | 0.815 | 0.730 |
| relu_mlp | untuned, tuned decision rule | weights 1/1.4/0.6 | 0.737 | 0.759 | 0.737 | 0.746 | 0.890 | 0.815 | 0.725 |
| relu_mlp | tuned settings and decision rule | weights 1/0.9/1 | 0.734 | 0.749 | 0.740 | 0.744 | 0.890 | 0.813 | 0.728 |

xgboost: 2 trials, cross-validated F1 0.745, decision rule [1.0, 1.1, 1.3].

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

relu_mlp: 2 trials, cross-validated F1 0.745, decision rule [1.0, 0.9, 1.0].

```
{
  "n_layers": 2,
  "first_layer": 64,
  "shape": "taper",
  "dropout": 0.4330880728874676,
  "lr": 0.0015930522616241021,
  "weight_decay": 0.0006796578090758161,
  "batch_size": 128,
  "class_weighting": false
}
```

## Task B_onset

48370 development patients, 12093 test patients, class counts [55870, 4593].

Scores on the test patients:

| model | version | rule | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned | cutoff 0.500 | 0.827 | 0.282 | 0.828 | 0.826 | 0.421 | 0.905 | 0.462 |
| xgboost | untuned, tuned decision rule | cutoff 0.818 | 0.916 | 0.458 | 0.597 | 0.942 | 0.519 | 0.905 | 0.462 |
| xgboost | tuned settings and decision rule | cutoff 0.168 | 0.916 | 0.458 | 0.581 | 0.943 | 0.512 | 0.906 | 0.477 |
| relu_mlp | untuned | cutoff 0.500 | 0.797 | 0.257 | 0.880 | 0.790 | 0.397 | 0.904 | 0.456 |
| relu_mlp | untuned, tuned decision rule | cutoff 0.787 | 0.901 | 0.402 | 0.610 | 0.925 | 0.485 | 0.904 | 0.456 |
| relu_mlp | tuned settings and decision rule | cutoff 0.772 | 0.901 | 0.402 | 0.618 | 0.924 | 0.487 | 0.904 | 0.451 |

xgboost: 2 trials, cross-validated F1 0.528, decision rule 0.16822069883346558.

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

relu_mlp: 2 trials, cross-validated F1 0.503, decision rule 0.7724810242652893.

```
{
  "n_layers": 2,
  "first_layer": 512,
  "shape": "constant",
  "dropout": 0.18318092164684585,
  "lr": 0.000816845589476017,
  "weight_decay": 0.0013826232179369874,
  "batch_size": 256,
  "class_weighting": true
}
```

## Task C_progression

21001 development patients, 5251 test patients, class counts [22972, 3280].

Scores on the test patients:

| model | version | rule | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned | cutoff 0.500 | 0.803 | 0.361 | 0.752 | 0.810 | 0.488 | 0.858 | 0.581 |
| xgboost | untuned, tuned decision rule | cutoff 0.690 | 0.878 | 0.509 | 0.562 | 0.923 | 0.534 | 0.858 | 0.581 |
| xgboost | tuned settings and decision rule | cutoff 0.136 | 0.876 | 0.503 | 0.601 | 0.915 | 0.547 | 0.851 | 0.572 |
| relu_mlp | untuned | cutoff 0.500 | 0.786 | 0.341 | 0.765 | 0.789 | 0.472 | 0.859 | 0.557 |
| relu_mlp | untuned, tuned decision rule | cutoff 0.716 | 0.882 | 0.527 | 0.558 | 0.929 | 0.542 | 0.859 | 0.557 |
| relu_mlp | tuned settings and decision rule | cutoff 0.758 | 0.894 | 0.595 | 0.476 | 0.954 | 0.529 | 0.858 | 0.563 |

xgboost: 2 trials, cross-validated F1 0.531, decision rule 0.1359075903892517.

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

relu_mlp: 2 trials, cross-validated F1 0.524, decision rule 0.7579720616340637.

```
{
  "n_layers": 2,
  "first_layer": 512,
  "shape": "constant",
  "dropout": 0.18318092164684585,
  "lr": 0.000816845589476017,
  "weight_decay": 0.0013826232179369874,
  "batch_size": 256,
  "class_weighting": true
}
```

