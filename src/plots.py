"""Figures for the report. Saved as PNG files next to it."""
import matplotlib

matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
GRID = "#e4e3df"
# One fixed color per model, so a model looks the same in every figure.
MODEL_COLORS = {"naive_bayes": "#2a78d6", "xgboost": "#eb6834", "relu_mlp": "#1baf7a"}
TRAIN_COLOR, VALIDATION_COLOR = "#2a78d6", "#eb6834"
SEQUENTIAL = LinearSegmentedColormap.from_list("blue", ["#eef4fc", "#2a78d6", "#103a6e"])

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "text.color": TEXT, "axes.labelcolor": TEXT_SECONDARY, "axes.titlecolor": TEXT,
    "xtick.color": TEXT_SECONDARY, "ytick.color": TEXT_SECONDARY,
    "axes.edgecolor": GRID, "grid.color": GRID, "axes.grid": True, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False,
    "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "legend.frameon": False,
})


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_loss_curves(loss_curves, title, path):
    """Training and validation loss of the ReLU network: one thin line per fold."""
    fig, ax = plt.subplots(figsize=(7, 4))
    for i, (train, val) in enumerate(loss_curves):
        ax.plot(train, color=TRAIN_COLOR, lw=1, alpha=0.35, label="training loss" if i == 0 else None)
    first_val = True
    for _, val in loss_curves:
        if val:
            ax.plot(val, color=VALIDATION_COLOR, lw=1, alpha=0.35, label="validation loss" if first_val else None)
            first_val = False
    ax.set_xlabel("epoch")
    ax.set_ylabel("loss")
    ax.set_title(title)
    legend = ax.legend()
    for line in legend.get_lines():
        line.set_alpha(1)
        line.set_linewidth(2)
    _save(fig, path)


def plot_confusion_matrices(confusion, title, path):
    """One small matrix per model. Rows are the true class, columns the predicted class."""
    fig, axes = plt.subplots(1, len(confusion), figsize=(3.4 * len(confusion), 3.8), squeeze=False)
    short = [name.split(" (")[0] for name in next(iter(confusion.values())).columns]
    for ax, (model, table) in zip(axes[0], confusion.items()):
        counts = table.to_numpy()
        ax.imshow(counts, cmap=SEQUENTIAL, vmin=0, vmax=max(counts.sum(axis=1).max(), 1))
        ax.grid(False)
        for r in range(counts.shape[0]):
            for c in range(counts.shape[1]):
                dark = counts[r, c] > 0.6 * counts.sum(axis=1).max()
                ax.text(c, r, counts[r, c], ha="center", va="center", color="white" if dark else TEXT, fontsize=11)
        ax.set_xticks(range(len(short)), short, rotation=30, ha="right")
        ax.set_yticks(range(len(short)), short)
        ax.set_xlabel("predicted")
        ax.set_title(model)
    axes[0][0].set_ylabel("true")
    fig.suptitle(title, fontweight="bold")
    _save(fig, path)


def plot_calibration(pooled_proba, y, title, path, n_bins=5):
    """Reliability plot: predicted probability against how often the class was really true.

    With more than two classes, every (patient, class) pair is one point.
    """
    n_classes = next(iter(pooled_proba.values())).shape[1]
    fig, ax = plt.subplots(figsize=(5.2, 5))
    ax.plot([0, 1], [0, 1], color=TEXT_SECONDARY, lw=1, ls="--", label="perfect calibration")
    edges = np.linspace(0, 1, n_bins + 1)
    for model, color in MODEL_COLORS.items():
        if model not in pooled_proba:
            continue
        proba = pooled_proba[model]
        if n_classes == 2:
            predicted, actual = proba[:, 1], (y == 1).astype(float)
        else:
            predicted, actual = proba.ravel(), np.eye(n_classes)[y].ravel()
        bins = np.clip(np.digitize(predicted, edges[1:-1]), 0, n_bins - 1)
        xs = [predicted[bins == b].mean() for b in range(n_bins) if (bins == b).any()]
        ys = [actual[bins == b].mean() for b in range(n_bins) if (bins == b).any()]
        ax.plot(xs, ys, color=color, lw=2, marker="o", ms=7, mec=SURFACE, mew=2, label=model)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.set_xlabel("predicted probability")
    ax.set_ylabel("observed fraction")
    ax.set_title(title)
    ax.legend(loc="upper left")
    _save(fig, path)
