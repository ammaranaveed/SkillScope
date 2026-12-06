"""Refit the tuned pipeline on the full training period, then score the
held-out test set (Oct-Dec 2023) ONE time, and save the model with joblib.

Run from the project root (after scripts/tune.py):
    python scripts/final_evaluate.py --track skills_only
    python scripts/final_evaluate.py --track title_skills
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone

import joblib
import matplotlib

matplotlib.use("Agg")  # draw to files only
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import sklearn  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay, classification_report  # noqa: E402

from skillscope.config import FIGURES_DIR, MODELS_DIR, REPORTS_DIR  # noqa: E402
from skillscope.etl.clean import load_clean_jobs  # noqa: E402
from skillscope.ml.evaluate import compute_metrics  # noqa: E402
from skillscope.ml.pipeline import build_pipeline, make_classifier  # noqa: E402
from skillscope.ml.split import time_split  # noqa: E402
from skillscope.ml.tracks import TRACKS, make_labels  # noqa: E402


def save_confusion_matrix(y_true, y_pred, title: str, path) -> None:
    fig, ax = plt.subplots(figsize=(11, 9))
    ConfusionMatrixDisplay.from_predictions(
        y_true, y_pred, normalize="true", xticks_rotation=45,
        values_format=".2f", colorbar=False, cmap="Blues", ax=ax,
    )
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--track", required=True, choices=sorted(TRACKS))
    args = parser.parse_args()
    track = TRACKS[args.track]

    params_path = MODELS_DIR / f"best_params_{track.name}.json"
    if not params_path.exists():
        print(f"ERROR: {params_path} not found.")
        print(f"Run first: python scripts/tune.py --track {track.name}")
        return 1
    best = json.loads(params_path.read_text(encoding="utf-8"))
    print(f"Track: {track.name} | model: {best['model']} {best['params']}")

    usable = load_clean_jobs().query("has_skills")
    train, test = time_split(usable)
    y_train = make_labels(train["job_title_short"], track.label_mode)
    y_test = make_labels(test["job_title_short"], track.label_mode)
    print(f"Train: {len(train):,} rows | Test: {len(test):,} rows (used once, now)")

    pipe = build_pipeline(
        track.feature_set, make_classifier(best["model"], best["params"])
    )
    start = time.perf_counter()
    pipe.fit(train, y_train)
    fit_seconds = time.perf_counter() - start
    print(f"Refit on the full training period took {fit_seconds / 60:.1f} minutes")

    predictions = pipe.predict(test)
    metrics = {k: round(float(v), 4) for k, v in compute_metrics(y_test, predictions).items()}

    # Context: what a model that always answers the most common class would score.
    majority = y_train.value_counts().idxmax()
    baseline = {
        k: round(float(v), 4)
        for k, v in compute_metrics(y_test, [majority] * len(y_test)).items()
    }

    print("\nTEST SET RESULTS")
    print(f"  Tuned model:    {metrics}")
    print(f"  Majority class: {baseline}")
    report = classification_report(y_test, predictions, zero_division=0)
    print("\n" + report)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / f"final_{track.name}_report.txt").write_text(
        f"Track: {track.name} ({track.description})\n"
        f"Model: {best['model']} {best['params']}\n"
        f"Test metrics: {metrics}\nMajority baseline: {baseline}\n\n{report}",
        encoding="utf-8",
    )
    save_confusion_matrix(
        y_test, predictions,
        f"{track.name}: test set Oct-Dec 2023 (row-normalised)",
        FIGURES_DIR / f"confusion_final_{track.name}.png",
    )

    # Save the whole Pipeline (preprocessing + model) as ONE file.
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODELS_DIR / f"{track.name}.joblib"
    joblib.dump(pipe, model_path, compress=3)

    info = {
        "track": track.name,
        "description": track.description,
        "feature_set": track.feature_set,
        "label_mode": track.label_mode,
        "classifier": best["model"],
        "params": best["params"],
        "cv_macro_f1": best["cv_macro_f1"],
        "test_metrics": metrics,
        "majority_baseline": baseline,
        "train_rows": len(train),
        "test_rows": len(test),
        "train_period": [str(train["job_posted_date"].min().date()),
                         str(train["job_posted_date"].max().date())],
        "test_period": [str(test["job_posted_date"].min().date()),
                        str(test["job_posted_date"].max().date())],
        "trained_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sklearn_version": sklearn.__version__,
        "pandas_version": pd.__version__,
    }
    (MODELS_DIR / f"{track.name}_info.json").write_text(
        json.dumps(info, indent=2), encoding="utf-8"
    )

    # Reload from disk and compare predictions (checklist item: "saved model reloads").
    reloaded = joblib.load(model_path)
    sample = test.head(1000)
    same = bool((reloaded.predict(sample) == pipe.predict(sample)).all())
    size_mb = model_path.stat().st_size / 1_000_000
    print(f"Saved {model_path.name} ({size_mb:.1f} MB). Reload check: "
          f"{'OK' if same else 'FAILED'}")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())