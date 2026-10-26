# Tuning report: MIMIC-IV v3.1 results

Each model's settings were tuned for F1 by cross-validation on the development patients (80%). The decision rule (probability cutoff, or class weights for the three-class stage task) was chosen on those patients too. The test patients (20%, the same ones as in the main report) were used once, at the end. For the stage task, precision, recall, F1, ROC-AUC and PR-AUC are macro averages.

## Task A_stage

36092 development patients, 9024 test patients, class counts [16154, 19648, 9314].

Scores on the test patients:

| model | version | rule | accuracy | precision | recall | f1 | roc_auc | pr_auc | quadratic_kappa |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned | weights 1/1/1 | 0.704 | 0.703 | 0.726 | 0.711 | 0.878 | 0.795 | 0.702 |
| xgboost | untuned, tuned decision rule | weights 1/1.4/0.8 | 0.718 | 0.732 | 0.719 | 0.725 | 0.878 | 0.795 | 0.697 |
| xgboost | tuned settings and decision rule | weights 1/1/0.6 | 0.743 | 0.762 | 0.743 | 0.751 | 0.894 | 0.822 | 0.732 |
| relu_mlp | untuned | weights 1/1/1 | 0.721 | 0.722 | 0.747 | 0.731 | 0.890 | 0.815 | 0.729 |
| relu_mlp | untuned, tuned decision rule | weights 1/1.1/0.5 | 0.734 | 0.750 | 0.741 | 0.745 | 0.890 | 0.815 | 0.731 |
| relu_mlp | tuned settings and decision rule | weights 1/1/0.9 | 0.737 | 0.757 | 0.740 | 0.747 | 0.893 | 0.818 | 0.731 |

xgboost: 25 trials, cross-validated F1 0.753, decision rule [1.0, 1.0, 0.6].

```
{
  "n_estimators": 1268,
  "max_depth": 9,
  "learning_rate": 0.015172263117240849,
  "subsample": 0.6797460027921389,
  "colsample_bytree": 0.6430754568248045,
  "min_child_weight": 4.094009679657061,
  "reg_lambda": 3.163698243760011,
  "reg_alpha": 0.018997362934732528,
  "class_weighting": true
}
```

relu_mlp: 30 trials, cross-validated F1 0.752, decision rule [1.0, 1.0, 0.9].

```
{
  "n_layers": 2,
  "first_layer": 128,
  "shape": "constant",
  "dropout": 0.4702269405113119,
  "lr": 0.00011299604434595327,
  "weight_decay": 0.0022504942091745865,
  "batch_size": 256,
  "class_weighting": false
}
```

## Task B_onset

48370 development patients, 12093 test patients, class counts [55870, 4593].

Scores on the test patients:

| model | version | rule | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned | cutoff 0.500 | 0.827 | 0.282 | 0.828 | 0.826 | 0.421 | 0.905 | 0.462 |
| xgboost | untuned, tuned decision rule | cutoff 0.784 | 0.909 | 0.433 | 0.641 | 0.931 | 0.517 | 0.905 | 0.462 |
| xgboost | tuned settings and decision rule | cutoff 0.794 | 0.915 | 0.456 | 0.613 | 0.940 | 0.523 | 0.911 | 0.489 |
| relu_mlp | untuned | cutoff 0.500 | 0.803 | 0.261 | 0.872 | 0.797 | 0.402 | 0.902 | 0.443 |
| relu_mlp | untuned, tuned decision rule | cutoff 0.817 | 0.910 | 0.427 | 0.557 | 0.939 | 0.483 | 0.902 | 0.443 |
| relu_mlp | tuned settings and decision rule | cutoff 0.787 | 0.913 | 0.440 | 0.555 | 0.942 | 0.491 | 0.904 | 0.465 |

xgboost: 40 trials, cross-validated F1 0.549, decision rule 0.793582558631897.

```
{
  "n_estimators": 622,
  "max_depth": 4,
  "learning_rate": 0.012395009854351961,
  "subsample": 0.7654063616532554,
  "colsample_bytree": 0.5379716978543835,
  "min_child_weight": 3.5429856504720596,
  "reg_lambda": 0.7620558497887584,
  "reg_alpha": 0.008387482603128943,
  "class_weighting": true
}
```

relu_mlp: 30 trials, cross-validated F1 0.515, decision rule 0.7867125868797302.

```
{
  "n_layers": 3,
  "first_layer": 64,
  "shape": "taper",
  "dropout": 0.34304505839919286,
  "lr": 0.0018831546310385092,
  "weight_decay": 1.6224288671921362e-06,
  "batch_size": 128,
  "class_weighting": true
}
```

## Task C_progression

21001 development patients, 5251 test patients, class counts [22972, 3280].

Scores on the test patients:

| model | version | rule | accuracy | precision | recall | specificity | f1 | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|---|
| xgboost | untuned | cutoff 0.500 | 0.803 | 0.361 | 0.752 | 0.810 | 0.488 | 0.858 | 0.581 |
| xgboost | untuned, tuned decision rule | cutoff 0.727 | 0.886 | 0.544 | 0.524 | 0.937 | 0.534 | 0.858 | 0.581 |
| xgboost | tuned settings and decision rule | cutoff 0.684 | 0.883 | 0.531 | 0.573 | 0.928 | 0.551 | 0.864 | 0.596 |
| relu_mlp | untuned | cutoff 0.500 | 0.791 | 0.348 | 0.771 | 0.794 | 0.480 | 0.863 | 0.564 |
| relu_mlp | untuned, tuned decision rule | cutoff 0.727 | 0.878 | 0.512 | 0.573 | 0.922 | 0.541 | 0.863 | 0.564 |
| relu_mlp | tuned settings and decision rule | cutoff 0.266 | 0.882 | 0.528 | 0.562 | 0.928 | 0.545 | 0.859 | 0.568 |

xgboost: 40 trials, cross-validated F1 0.552, decision rule 0.6844912171363831.

```
{
  "n_estimators": 337,
  "max_depth": 4,
  "learning_rate": 0.0263216391041003,
  "subsample": 0.579506776432971,
  "colsample_bytree": 0.8406832080414448,
  "min_child_weight": 15.567851359230865,
  "reg_lambda": 0.05632877209218969,
  "reg_alpha": 0.8170801144809059,
  "class_weighting": true
}
```

relu_mlp: 30 trials, cross-validated F1 0.535, decision rule 0.26561275124549866.

```
{
  "n_layers": 2,
  "first_layer": 512,
  "shape": "constant",
  "dropout": 0.10485063899089567,
  "lr": 0.00011854381886769444,
  "weight_decay": 0.0031523617555111326,
  "batch_size": 64,
  "class_weighting": false
}
```

