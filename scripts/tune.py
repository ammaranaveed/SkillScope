"""Cross-validated hyperparameter search (GridSearchCV) on the TRAINING period only.

The held-out test set (Oct-Dec 2023) is thrown away at the start of this script.

Run from the project root:
    python scripts/tune.py --track skills_only
    python scripts/tune.py --track title_skills
Slower laptop? Add:  --jobs 2 --sample 50000
"""

from __future__ import annotations

import argparse
import json
import sys
import time

import pandas as pd
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit, train_test_split

from skillscope.config import MODELS_DIR, RANDOM_STATE, REPORTS_DIR
from skillscope.etl.clean import load_clean_jobs
from skillscope.ml.pipeline import build_pipeline, make_classifier
from skillscope.ml.split import time_split
from skillscope.ml.tracks import TRACKS, make_labels


def build_param_grid() -> list[dict]:
    """Two model families, each with its own settings.

    GridSearchCV tries every combination inside each dictionary:
    LinearSVC: 4 values of C x 2 class_weight = 8 candidates
    LogisticRegression: 3 values of C x 2 class_weight = 6 candidates
    C is the regularisation strength (smaller = simpler model).
    """
    return [
        {
            "model": [make_classifier("LinearSVC")],
            "model__C": [0.03, 0.1, 0.3, 1.0],
            "model__class_weight": [None, "balanced"],
        },
        {
            "model": [make_classifier("LogisticRegression")],
            "model__C": [0.3, 1.0, 3.0],
            "model__class_weight": [None, "balanced"],
        },
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--track", required=True, choices=sorted(TRACKS))
    parser.add_argument("--sample", type=int, default=100_000,
                        help="rows used for the search (0 = all training rows)")
    parser.add_argument("--jobs", type=int, default=4,
                        help="parallel workers (lower it if the laptop struggles)")
    args = parser.parse_args()
    track = TRACKS[args.track]
    print(f"Track: {track.name}: {track.description}")

    usable = load_clean_jobs().query("has_skills")
    train_full, _discarded_test = time_split(usable)  # test set is NOT used here
    print(f"Training period rows: {len(train_full):,} (test set discarded)")

    if 0 < args.sample < len(train_full):
        search_data, _ = train_test_split(
            train_full,
            train_size=args.sample,
            stratify=train_full["job_title_short"],
            random_state=RANDOM_STATE,
        )
    else:
        search_data = train_full
    # TimeSeriesSplit needs rows in time order (oldest first).
    search_data = search_data.sort_values("job_posted_date")
    y = make_labels(search_data["job_title_short"], track.label_mode).to_numpy()
    print(f"Search rows: {len(search_data):,}")

    grid = GridSearchCV(
        estimator=build_pipeline(track.feature_set),
        param_grid=build_param_grid(),
        scoring="f1_macro",             # our main metric
        cv=TimeSeriesSplit(n_splits=4),  # always train on the past, validate on what follows
        n_jobs=args.jobs,
        refit=False,                     # the final refit happens in final_evaluate.py
        verbose=1,
        error_score="raise",             # stop loudly instead of hiding failures
    )

    start = time.perf_counter()
    grid.fit(search_data, y)
    minutes = (time.perf_counter() - start) / 60
    print(f"\nSearch finished in {minutes:.1f} minutes")

    raw = pd.DataFrame(grid.cv_results_)
    table = (
        pd.DataFrame(
            {
                "rank": raw["rank_test_score"],
                "model": raw["param_model"].map(lambda m: type(m).__name__),
                "C": raw["param_model__C"],
                "class_weight": raw["param_model__class_weight"].astype(str),
                "cv_macro_f1": raw["mean_test_score"],
                "cv_std": raw["std_test_score"],
                "fit_seconds": raw["mean_fit_time"],
            }
        )
        .sort_values("rank")
        .round(4)
    )
    print("\nTop candidates (cross-validated macro-F1, higher is better):")
    print(table.head(8).to_string(index=False))

    best_idx = int(raw["rank_test_score"].idxmin())
    best = grid.cv_results_["params"][best_idx]
    best_info = {
        "track": track.name,
        "feature_set": track.feature_set,
        "label_mode": track.label_mode,
        "model": type(best["model"]).__name__,
        "params": {
            key.removeprefix("model__"): value
            for key, value in best.items()
            if key.startswith("model__")
        },
        "cv_macro_f1": round(float(raw.loc[best_idx, "mean_test_score"]), 4),
        "cv": "TimeSeriesSplit(n_splits=4)",
        "search_rows": len(search_data),
        "n_candidates": len(raw),
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (MODELS_DIR / f"best_params_{track.name}.json").write_text(
        json.dumps(best_info, indent=2), encoding="utf-8"
    )
    table.to_csv(REPORTS_DIR / f"tuning_{track.name}.csv", index=False)
    print(f"\nBest: {best_info['model']} {best_info['params']}")
    print(f"Saved: models/best_params_{track.name}.json and reports/tuning_{track.name}.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())