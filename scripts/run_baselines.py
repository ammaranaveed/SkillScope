"""Baseline experiments: majority class vs title-only vs skills-only vs both.

Scored on a VALIDATION set (Aug-Sep 2023). The test set (Oct-Dec) is not used.

Run from the project root:  python scripts/run_baselines.py
Faster try-out:             python scripts/run_baselines.py --sample 50000
All training rows:          python scripts/run_baselines.py --sample 0
"""

from __future__ import annotations

import argparse
import sys
import time

import matplotlib

matplotlib.use("Agg")  # draw to files only
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.dummy import DummyClassifier  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay, classification_report  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

from skillscope.config import (  # noqa: E402
    FIGURES_DIR,
    RANDOM_STATE,
    REPORTS_DIR,
    VALIDATION_START_DATE,
)
from skillscope.etl.clean import load_clean_jobs  # noqa: E402
from skillscope.ml.evaluate import compute_metrics  # noqa: E402
from skillscope.ml.labels import to_family  # noqa: E402
from skillscope.ml.pipeline import FEATURE_SETS, build_pipeline  # noqa: E402
from skillscope.ml.split import time_split  # noqa: E402

LABEL_MODES = {
    "10 classes": lambda labels: labels,
    "7 families": to_family,
}


def save_confusion_matrix(y_true, y_pred, title: str, path) -> None:
    """Row-normalised confusion matrix: each row shows where that class's postings went."""
    fig, ax = plt.subplots(figsize=(11, 9))
    ConfusionMatrixDisplay.from_predictions(
        y_true,
        y_pred,
        normalize="true",
        xticks_rotation=45,
        values_format=".2f",
        colorbar=False,
        cmap="Blues",
        ax=ax,
    )
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--sample",
        type=int,
        default=150_000,
        help="training rows to use (0 = all). Default 150000 for speed.",
    )
    args = parser.parse_args()

    usable = load_clean_jobs().query("has_skills")

    # The held-out test set is split off first and thrown away here on purpose.
    train_full, _untouched_test = time_split(usable)
    fit_part, val_part = time_split(train_full, test_start=VALIDATION_START_DATE)
    print(f"Fit part (Jan-Jul): {len(fit_part):,} rows")
    print(f"Validation (Aug-Sep): {len(val_part):,} rows")
    print("Test set (Oct-Dec): NOT used in this script.")

    if 0 < args.sample < len(fit_part):
        fit_part, _ = train_test_split(
            fit_part,
            train_size=args.sample,
            stratify=fit_part["job_title_short"],
            random_state=RANDOM_STATE,
        )
        print(f"Using a stratified sample of {len(fit_part):,} rows for training.")

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    report_lines: list[str] = []

    for mode_name, label_fn in LABEL_MODES.items():
        y_fit = label_fn(fit_part["job_title_short"])
        y_val = label_fn(val_part["job_title_short"])
        print(f"\n=== Labels: {mode_name} ({y_fit.nunique()} classes) ===")

        # Baseline 1: always predict the most common class. Any real model must beat this.
        dummy = DummyClassifier(strategy="most_frequent")
        dummy.fit(np.zeros((len(fit_part), 1)), y_fit)
        dummy_pred = dummy.predict(np.zeros((len(val_part), 1)))
        rows.append(
            {"labels": mode_name, "features": "majority class", "fit_seconds": 0.0,
             **compute_metrics(y_val, dummy_pred)}
        )

        for feature_set in FEATURE_SETS:
            pipe = build_pipeline(feature_set)
            start = time.perf_counter()
            pipe.fit(fit_part, y_fit)
            seconds = time.perf_counter() - start
            pred = pipe.predict(val_part)

            metrics = compute_metrics(y_val, pred)
            rows.append(
                {"labels": mode_name, "features": feature_set,
                 "fit_seconds": round(seconds, 1), **metrics}
            )
            print(f"  {feature_set:<7} macro-F1={metrics['macro_f1']:.3f}  ({seconds:.1f}s)")

            if feature_set == "skills":
                slug = mode_name.replace(" ", "_")
                report_lines.append(f"##### Skills-only, {mode_name} #####")
                report_lines.append(classification_report(y_val, pred, zero_division=0))
                save_confusion_matrix(
                    y_val, pred,
                    f"Skills-only model, {mode_name} (validation Aug-Sep, row-normalised)",
                    FIGURES_DIR / f"confusion_skills_only_{slug}.png",
                )

    results = pd.DataFrame(rows).round(3)
    print("\n" + "=" * 70)
    print("RESULTS (validation set, Aug-Sep 2023)")
    print("=" * 70)
    print(results.to_string(index=False))

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results.to_csv(REPORTS_DIR / "baseline_results.csv", index=False)
    (REPORTS_DIR / "baseline_skills_only_report.txt").write_text(
        "\n".join(report_lines), encoding="utf-8"
    )
    print(f"\nSaved results and reports in: {REPORTS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())