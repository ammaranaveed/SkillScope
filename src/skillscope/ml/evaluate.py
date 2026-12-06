"""Evaluation metrics."""

from __future__ import annotations

from sklearn.metrics import accuracy_score, f1_score


def compute_metrics(y_true, y_pred) -> dict[str, float]:
    """Accuracy plus macro and weighted F1.

    macro F1: every class counts equally. This is our MAIN metric, because the
    classes are very imbalanced (largest/smallest = 15.9x).
    weighted F1: big classes count more.
    """
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "macro_f1": f1_score(y_true, y_pred, average="macro", zero_division=0),
        "weighted_f1": f1_score(y_true, y_pred, average="weighted", zero_division=0),
    }