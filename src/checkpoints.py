"""Save and load trained models.

Every trained model is saved with what is needed to use it again:
  <task>_relu_mlp.pth            ReLU network: weights (state_dict) plus its architecture
  <task>_xgboost.json            XGBoost booster
  <task>_naive_bayes.joblib      Gaussian Naive Bayes
  <task>_majority_dummy.joblib   majority-class baseline
  <task>_preprocessor.joblib     imputer + scaler, fitted on the training patients
  <task>_meta.json               feature columns and class names, in model order

The models were trained on patient data, so the models/ folder is kept out of git.
"""
import json
from pathlib import Path

import joblib
import torch

from .models import ReluNet


def save_models(models, preprocessor, columns, classes, out_dir, task):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for name, model in models.items():
        if name == "relu_mlp":
            linear = [m for m in model.net.layers if isinstance(m, torch.nn.Linear)]
            path = out_dir / f"{task}_relu_mlp.pth"
            torch.save({
                "state_dict": model.net.state_dict(),
                "n_features": linear[0].in_features,
                "n_outputs": linear[-1].out_features,
                "hidden": [m.out_features for m in linear[:-1]],
                "dropout": model.cfg["dropout"],
                "classes": list(classes),
            }, path)
        elif name == "xgboost":
            path = out_dir / f"{task}_xgboost.json"
            model.model.save_model(path)
        else:
            path = out_dir / f"{task}_{name}.joblib"
            joblib.dump(model, path)
        saved.append(path.name)
    joblib.dump(preprocessor, out_dir / f"{task}_preprocessor.joblib")
    (out_dir / f"{task}_meta.json").write_text(
        json.dumps({"task": task, "classes": list(classes), "feature_columns": list(columns)}, indent=1), encoding="utf-8")
    return saved


def load_relu(path):
    """Rebuild a saved ReLU network, ready for prediction (eval mode)."""
    ckpt = torch.load(path, map_location="cpu")
    net = ReluNet(ckpt["n_features"], ckpt["n_outputs"], ckpt["hidden"], ckpt["dropout"])
    net.load_state_dict(ckpt["state_dict"])
    net.eval()
    return net, ckpt
