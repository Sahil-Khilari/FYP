"""The ReLU network (smoke test) and the baselines it is compared with.

Every model has fit(X, y) and predict_proba(X), where X is an already
preprocessed numpy array and y holds class numbers 0..n_classes-1.
"""
import copy

import numpy as np
import torch
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.utils.class_weight import compute_class_weight, compute_sample_weight
from torch import nn
from xgboost import XGBClassifier


class ReluNet(nn.Module):
    """input -> [Linear -> ReLU -> Dropout] per hidden layer -> output head.

    Dropout follows every hidden layer except the last. With hidden=[32, 16] this is
    input -> Linear(32) -> ReLU -> Dropout -> Linear(16) -> ReLU -> output.
    """

    def __init__(self, n_features, n_outputs, hidden, dropout):
        super().__init__()
        layers, width = [], n_features
        for i, size in enumerate(hidden):
            layers += [nn.Linear(width, size), nn.ReLU()]
            if i < len(hidden) - 1:
                layers.append(nn.Dropout(dropout))
            width = size
        layers.append(nn.Linear(width, n_outputs))
        self.layers = nn.Sequential(*layers)

    def forward(self, x):
        return self.layers(x)


def torch_device(name):
    """'cuda' when asked for and available, otherwise 'cpu'."""
    return torch.device("cuda" if name == "cuda" and torch.cuda.is_available() else "cpu")


class ReluMLPClassifier:
    """Trains ReluNet with Adam, a class-weighted loss and early stopping.

    cfg["device"] = "cuda" trains on the GPU (when available); the default is the CPU.
    """

    def __init__(self, n_classes, cfg, seed):
        self.n_classes = n_classes
        self.cfg = cfg
        self.seed = seed
        self.device = torch_device(cfg.get("device", "cpu"))
        self.train_losses = []
        self.val_losses = []  # stays empty when the fold is too small for a validation split

    def _loss_fn(self, y):
        if not self.cfg.get("class_weighting", True):
            if self.n_classes == 2:
                bce = nn.BCEWithLogitsLoss()
                return lambda logits, target: bce(logits.squeeze(1), target.float())
            return nn.CrossEntropyLoss()
        if self.n_classes == 2:
            n_pos = max(int((y == 1).sum()), 1)
            pos_weight = torch.tensor([(y == 0).sum() / n_pos], dtype=torch.float32, device=self.device)
            bce = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
            return lambda logits, target: bce(logits.squeeze(1), target.float())
        weights = np.ones(self.n_classes, dtype=np.float32)
        present = np.unique(y)
        weights[present] = compute_class_weight("balanced", classes=present, y=y)
        return nn.CrossEntropyLoss(weight=torch.tensor(weights, device=self.device))

    def fit(self, X, y):
        cfg = self.cfg
        torch.manual_seed(self.seed)

        # Early stopping needs validation data taken from the training fold, never from the test fold.
        try:
            X_tr, X_val, y_tr, y_val = train_test_split(
                X, y, test_size=cfg["val_fraction"], stratify=y, random_state=self.seed
            )
        except ValueError:  # too few patients per class to hold any out
            X_tr, y_tr, X_val, y_val = X, y, None, None

        self.net = ReluNet(X.shape[1], 1 if self.n_classes == 2 else self.n_classes, cfg["hidden"], cfg["dropout"]).to(self.device)
        optimizer = torch.optim.Adam(self.net.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
        loss_fn = self._loss_fn(y_tr)

        # The whole training fold is moved to the device once; batches are taken from it there.
        X_tr_t = torch.tensor(X_tr, dtype=torch.float32, device=self.device)
        y_tr_t = torch.tensor(y_tr, dtype=torch.long, device=self.device)
        if X_val is not None:
            X_val_t = torch.tensor(X_val, dtype=torch.float32, device=self.device)
            y_val_t = torch.tensor(y_val, dtype=torch.long, device=self.device)

        max_epochs = cfg["max_epochs"] if X_val is not None else cfg["fixed_epochs"]
        best_val, best_state, waited = np.inf, None, 0
        self.train_losses, self.val_losses = [], []
        n = len(X_tr_t)
        batch_size = cfg.get("batch_size", 128)
        shuffler = torch.Generator().manual_seed(self.seed)
        for _ in range(max_epochs):
            self.net.train()
            # Small data fits in one batch; larger data is shuffled and fed in mini-batches.
            order = (torch.randperm(n, generator=shuffler) if n > batch_size else torch.arange(n)).to(self.device)
            epoch_loss = 0.0
            for start in range(0, n, batch_size):
                batch = order[start:start + batch_size]
                optimizer.zero_grad()
                loss = loss_fn(self.net(X_tr_t[batch]), y_tr_t[batch])
                loss.backward()
                optimizer.step()
                epoch_loss += loss.item() * len(batch)
            self.train_losses.append(epoch_loss / n)

            if X_val is None:
                continue
            self.net.eval()
            with torch.no_grad():
                val_loss = loss_fn(self.net(X_val_t), y_val_t).item()
            self.val_losses.append(val_loss)
            if val_loss < best_val:
                best_val, best_state, waited = val_loss, copy.deepcopy(self.net.state_dict()), 0
            else:
                waited += 1
                if waited >= cfg["patience"]:
                    break
        if best_state is not None:
            self.net.load_state_dict(best_state)
        return self

    def predict_proba(self, X):
        self.net.eval()
        with torch.no_grad():
            logits = self.net(torch.tensor(X, dtype=torch.float32, device=self.device))
            if self.n_classes == 2:
                p = torch.sigmoid(logits.squeeze(1)).cpu().numpy()
                return np.column_stack([1 - p, p])
            return torch.softmax(logits, dim=1).cpu().numpy()


class XGBoostBaseline:
    """Small gradient-boosted trees, weighted so that rare classes count as much as common ones."""

    def __init__(self, n_classes, cfg, seed):
        self.model = XGBClassifier(
            n_estimators=cfg["n_estimators"],
            max_depth=cfg["max_depth"],
            learning_rate=cfg["learning_rate"],
            random_state=seed,
            n_jobs=1,
            tree_method="hist",
            device=cfg.get("device", "cpu"),
        )

    def fit(self, X, y):
        self.model.fit(X, y, sample_weight=compute_sample_weight("balanced", y))
        return self

    def predict_proba(self, X):
        return self.model.predict_proba(X)


ALL_MODELS = ["majority_dummy", "naive_bayes", "xgboost", "relu_mlp"]


def make_models(n_classes, cfg, seed):
    """The models listed in cfg["models"] (all four by default), in report order."""
    builders = {
        "majority_dummy": lambda: DummyClassifier(strategy="prior"),
        "naive_bayes": lambda: GaussianNB(),
        "xgboost": lambda: XGBoostBaseline(n_classes, cfg["xgboost"], seed),
        "relu_mlp": lambda: ReluMLPClassifier(n_classes, cfg["mlp"], seed),
    }
    wanted = cfg.get("models", ALL_MODELS)
    unknown = set(wanted) - set(builders)
    if unknown:
        raise ValueError(f"Unknown models in config: {sorted(unknown)}")
    return {name: builders[name]() for name in ALL_MODELS if name in wanted}
