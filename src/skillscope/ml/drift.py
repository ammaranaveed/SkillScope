"""Helpers for the drift report: skill shares, PSI and bootstrap confidence intervals."""

from __future__ import annotations

from collections import Counter
from typing import Iterable, Sequence

import numpy as np
import pandas as pd

from skillscope.config import RANDOM_STATE
from skillscope.etl.clean import SKILL_SEPARATOR

# A class needs at least this many rows before its own score is shown.
MIN_CLASS_N = 30


def skill_shares(skills: pd.Series) -> pd.Series:
    """Share of postings (0..1) that list each skill.

    `skills` holds strings like 'python|sql'. Postings without skills ('') still
    count in the total.
    """
    total = len(skills)
    if total == 0:
        return pd.Series(dtype=float)
    counts = Counter(
        skill for text in skills for skill in text.split(SKILL_SEPARATOR) if skill
    )
    return pd.Series(counts, dtype=float).div(total)


def psi_binary(p_ref: float, p_cur: float, eps: float = 1e-4) -> float:
    """Population Stability Index for a yes/no feature (skill listed or not).

    0 means no change. Common rules of thumb: below 0.1 small, 0.1-0.25 moderate,
    above 0.25 large. These cut-offs are a convention, not a law.
    """
    a = min(max(p_ref, eps), 1 - eps)
    b = min(max(p_cur, eps), 1 - eps)
    return float((b - a) * np.log(b / a) + ((1 - b) - (1 - a)) * np.log((1 - b) / (1 - a)))


def compare_skill_shares(
    ref: pd.Series, cur: pd.Series, min_share: float = 0.02
) -> pd.DataFrame:
    """One row per skill that reaches `min_share` in at least one group.

    Columns: ref_share, cur_share, change (cur - ref), psi. Sorted by change, biggest rise first.
    """
    ref_shares, cur_shares = skill_shares(ref), skill_shares(cur)
    skills = ref_shares.index.union(cur_shares.index)
    table = pd.DataFrame(
        {
            "ref_share": ref_shares.reindex(skills).fillna(0.0),
            "cur_share": cur_shares.reindex(skills).fillna(0.0),
        }
    )
    table = table[(table["ref_share"] >= min_share) | (table["cur_share"] >= min_share)].copy()
    table["change"] = table["cur_share"] - table["ref_share"]
    table["psi"] = [psi_binary(r, c) for r, c in zip(table["ref_share"], table["cur_share"])]
    table.index.name = "skill"
    return table.sort_values("change", ascending=False)


def _confusion(true_idx: np.ndarray, pred_idx: np.ndarray, k: int) -> np.ndarray:
    """k x (k+1) counts: rows = true label, columns = predicted label (last column = 'other')."""
    return np.bincount(true_idx * (k + 1) + pred_idx, minlength=k * (k + 1)).reshape(k, k + 1)


def _scores(cm: np.ndarray, k: int):
    support = cm.sum(axis=1)                 # true rows per label
    tp = np.diag(cm[:, :k]).astype(float)    # correct predictions per label
    predicted = cm[:, :k].sum(axis=0)        # how often each label was predicted
    denominator = support + predicted        # = 2*tp + fp + fn
    f1 = np.zeros(k)
    nonzero = denominator > 0
    f1[nonzero] = 2 * tp[nonzero] / denominator[nonzero]
    present = support > 0
    macro = float(f1[present].mean()) if present.any() else 0.0
    accuracy = float(tp.sum() / support.sum()) if support.sum() else 0.0
    return accuracy, macro, f1, tp, predicted, support


def evaluate_with_ci(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    labels: Iterable[str],
    n_boot: int = 1000,
    seed: int = RANDOM_STATE,
) -> dict:
    """Accuracy and macro-F1 with 95% bootstrap confidence intervals, plus per-class numbers.

    Only `labels` are evaluated. A prediction outside `labels` (for example a family we do
    not trust) counts as a wrong answer for the true class. Macro-F1 averages the labels that
    actually occur in y_true.
    """
    labels = list(labels)
    k = len(labels)
    index = {label: i for i, label in enumerate(labels)}
    true_idx = np.array([index[value] for value in y_true], dtype=np.int64)
    pred_idx = np.array([index.get(value, k) for value in y_pred], dtype=np.int64)
    n = len(true_idx)
    if n == 0:
        raise ValueError("No rows to evaluate")

    accuracy, macro, f1, tp, predicted, support = _scores(_confusion(true_idx, pred_idx, k), k)

    rng = np.random.default_rng(seed)
    accuracies, macros = [], []
    for _ in range(n_boot):
        sample = rng.integers(0, n, n)
        acc_i, macro_i, *_ = _scores(_confusion(true_idx[sample], pred_idx[sample], k), k)
        accuracies.append(acc_i)
        macros.append(macro_i)

    per_class = {
        labels[i]: {
            "support": int(support[i]),
            "precision": float(tp[i] / predicted[i]) if predicted[i] else 0.0,
            "recall": float(tp[i] / support[i]) if support[i] else 0.0,
            "f1": float(f1[i]),
            "reliable_n": bool(support[i] >= MIN_CLASS_N),
        }
        for i in range(k)
    }
    return {
        "n": int(n),
        "accuracy": accuracy,
        "accuracy_ci": [float(np.percentile(accuracies, 2.5)), float(np.percentile(accuracies, 97.5))],
        "macro_f1": macro,
        "macro_f1_ci": [float(np.percentile(macros, 2.5)), float(np.percentile(macros, 97.5))],
        "per_class": per_class,
    }