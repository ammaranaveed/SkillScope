"""How much of the test score comes from titles and postings the model has seen before?

Run from the project root:  python scripts/analyze_title_memorization.py

Two kinds of 'seen before' are checked on the Oct-Dec 2023 test period:
- the same (normalised) job title also appears in the training period;
- the same title + company + skills combination appears in training (likely a re-posted job).
The skills_only model ignores the title; its title-based rows are shown only for comparison.
"""

from __future__ import annotations

import re
import sys

import numpy as np
import pandas as pd

from skillscope.config import REPORTS_DIR
from skillscope.etl.clean import load_clean_jobs
from skillscope.ml.evaluate import compute_metrics
from skillscope.ml.predict import load_model
from skillscope.ml.split import time_split
from skillscope.ml.tracks import TRACKS, make_labels

REPORT_PATH = REPORTS_DIR / "memorization_check.txt"


def title_key(title) -> str:
    """Lower-case the title and collapse repeated spaces."""
    return re.sub(r"\s+", " ", str(title).lower()).strip()


def main() -> int:
    train, test = time_split(load_clean_jobs().query("has_skills"))

    train_titles = set(train["job_title"].map(title_key))
    test = test.assign(title_key=test["job_title"].map(title_key))
    seen_title = test["title_key"].isin(train_titles).to_numpy()

    train_keys = set(
        zip(train["job_title"].map(title_key), train["company_name"].fillna(""), train["skills"])
    )
    test_keys = zip(test["title_key"], test["company_name"].fillna(""), test["skills"])
    repost = np.array([key in train_keys for key in test_keys])

    lines = [
        f"Test rows: {len(test):,}",
        f"Test rows whose title also appears in training:                {seen_title.mean() * 100:.1f}%",
        f"Test rows whose (title, company, skills) also appear in training: {repost.mean() * 100:.1f}%",
        "",
    ]

    subsets = {
        "all test rows": np.ones(len(test), dtype=bool),
        "title seen in training": seen_title,
        "title NOT seen in training": ~seen_title,
        "no repeat of (title, company, skills)": ~repost,
        "no repeat AND title unseen": ~repost & ~seen_title,
    }

    rows = []
    for track_name, track in TRACKS.items():
        y_true = make_labels(test["job_title_short"], track.label_mode).to_numpy()
        y_pred = np.asarray(load_model(track_name).predict(test))
        for subset_name, mask in subsets.items():
            if mask.sum() == 0:
                continue
            metrics = compute_metrics(y_true[mask], y_pred[mask])
            rows.append(
                {
                    "model": track_name,
                    "subset": subset_name,
                    "rows": f"{int(mask.sum()):,}",
                    "accuracy": f"{metrics['accuracy']:.3f}",
                    "macro_f1": f"{metrics['macro_f1']:.3f}",
                }
            )
    lines.append(pd.DataFrame(rows).to_string(index=False))
    lines.append("")
    lines.append("Reading it: a big drop for 'title NOT seen' means the title_skills model leans on")
    lines.append("titles it has memorised. The skills_only model should barely change.")

    text = "\n".join(lines)
    print(text)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(text, encoding="utf-8")
    print(f"\nSaved: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())