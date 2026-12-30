
"""Evaluation metrics for classification models."""

from __future__ import annotations

from sklearn.metrics import accuracy_score, f1_score


def compute_metrics(y_true, y_pred) -> dict[str, float]:
    """Calculate accuracy, macro F1, and weighted F1 scores.

    Macro F1 gives equal importance to every class, making it the main
    evaluation metric for this imbalanced dataset (largest/smallest
    class ratio = 15.9x).

    Weighted F1 accounts for class support, giving larger classes
    more influence on the final score.

    Args:
        y_true: Actual class labels.
        y_pred: Predicted class labels.

    Returns:
        A dictionary containing accuracy, macro F1, and weighted F1 scores.
    """
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "macro_f1": f1_score(y_true, y_pred, average="macro", zero_division=0),
        "weighted_f1": f1_score(y_true, y_pred, average="weighted", zero_division=0),
    }
