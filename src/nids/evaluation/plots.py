"""Figures saved to results/ (matplotlib, Agg backend)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402


def plot_confusion(matrix: np.ndarray, labels: Sequence[str], title: str, path: Path,
                   normalize: bool = False) -> None:
    matrix = np.asarray(matrix)
    shown = matrix.astype(float)
    if normalize:
        sums = shown.sum(axis=1, keepdims=True)
        shown = np.divide(shown, sums, out=np.zeros_like(shown), where=sums != 0)
    size = (5.8, 4.8) if len(labels) == 2 else (8.2, 7.0)
    fig, ax = plt.subplots(figsize=size, layout="constrained")
    image = ax.imshow(shown, cmap="Blues", vmin=0, vmax=1 if normalize else None)
    ax.set_xticks(range(len(labels)), labels, rotation=35 if len(labels) > 2 else 0, ha="right"
                  if len(labels) > 2 else "center")
    ax.set_yticks(range(len(labels)), labels)
    for i in range(len(labels)):
        for j in range(len(labels)):
            value = f"{shown[i, j]:.2f}" if normalize else f"{int(matrix[i, j]):,}"
            dark = shown[i, j] > (0.5 if normalize else shown.max() / 2)
            ax.text(j, i, value, ha="center", va="center", fontsize=8 if len(labels) > 2 else 11,
                    color="white" if dark else "black")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title(title)
    fig.colorbar(image, ax=ax, shrink=0.8)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_model_comparison(table: pd.DataFrame, metrics: Sequence[str], title: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.6), layout="constrained")
    width = 0.8 / len(table)
    x = np.arange(len(metrics))
    for i, (_, row) in enumerate(table.iterrows()):
        ax.bar(x - 0.4 + width / 2 + i * width, [row.get(m, np.nan) for m in metrics], width,
               label=row["model"])
    ax.set_xticks(x, [m.replace("_", " ") for m in metrics])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title(title)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, ncol=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_family_recall(default: pd.DataFrame, budget: pd.DataFrame, title: str, path: Path) -> None:
    families = default["family"].tolist()
    y = np.arange(len(families))
    fig, ax = plt.subplots(figsize=(7.5, 4.6), layout="constrained")
    ax.barh(y + 0.2, default["recall"], height=0.38, label="Default threshold 0.5")
    ax.barh(y - 0.2, budget.set_index("family").loc[families, "recall"], height=0.38,
            label="Validation FPR budget")
    ax.set_yticks(y, families)
    ax.set_xlim(0, 1.02)
    ax.set_xlabel("Binary attack recall (detected / support)")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False,
               fontsize=9)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
