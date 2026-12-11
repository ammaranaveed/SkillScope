"""Tests for the drift helpers (tiny hand-made data)."""

import pandas as pd
import pytest
from sklearn.metrics import f1_score

from skillscope.ml.drift import compare_skill_shares, evaluate_with_ci, psi_binary, skill_shares


def test_psi_is_zero_without_change_positive_otherwise_and_symmetric():
    assert psi_binary(0.3, 0.3) == pytest.approx(0.0)
    assert psi_binary(0.2, 0.4) > 0
    assert psi_binary(0.2, 0.4) == pytest.approx(psi_binary(0.4, 0.2))


def test_skill_shares_count_rows_without_skills_in_the_total():
    shares = skill_shares(pd.Series(["python|sql", "python", ""]))
    assert shares["python"] == pytest.approx(2 / 3)
    assert shares["sql"] == pytest.approx(1 / 3)


def test_compare_skill_shares_orders_by_change():
    ref = pd.Series(["python|sql", "sql"])
    cur = pd.Series(["python|kubernetes", "python|kubernetes"])
    table = compare_skill_shares(ref, cur)
    assert table.index.tolist() == ["kubernetes", "python", "sql"]
    assert table.loc["kubernetes", "change"] == pytest.approx(1.0)
    assert table.loc["python", "change"] == pytest.approx(0.5)
    assert table.loc["sql", "change"] == pytest.approx(-1.0)


def test_perfect_predictions_give_perfect_scores():
    y = ["a", "b"] * 50
    result = evaluate_with_ci(y, y, ["a", "b"], n_boot=100)
    assert result["accuracy"] == 1.0
    assert result["macro_f1"] == 1.0
    assert result["macro_f1_ci"] == [1.0, 1.0]


def test_scores_match_scikit_learn_including_unknown_predictions():
    y_true = ["a", "a", "a", "b", "b", "c"]
    y_pred = ["a", "b", "zzz", "b", "b", "a"]  # "zzz" is not one of the evaluated labels
    labels = ["a", "b", "c"]
    result = evaluate_with_ci(y_true, y_pred, labels, n_boot=50)
    expected = f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    assert result["macro_f1"] == pytest.approx(expected)
    assert result["accuracy"] == pytest.approx(3 / 6)


def test_small_classes_are_flagged_as_too_few():
    y = ["a"] * 40 + ["b"] * 5
    result = evaluate_with_ci(y, y, ["a", "b"], n_boot=50)
    assert result["per_class"]["a"]["reliable_n"] is True
    assert result["per_class"]["b"]["reliable_n"] is False


def test_bootstrap_is_reproducible():
    y_true = ["a", "b"] * 30
    y_pred = ["a", "a", "b", "b"] * 15
    first = evaluate_with_ci(y_true, y_pred, ["a", "b"], n_boot=100, seed=1)
    second = evaluate_with_ci(y_true, y_pred, ["a", "b"], n_boot=100, seed=1)
    assert first["macro_f1_ci"] == second["macro_f1_ci"]