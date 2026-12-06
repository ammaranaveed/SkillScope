"""Load the SAVED models in a fresh Python process and predict. No training happens here.

Run:     python scripts/predict_demo.py
Custom:  python scripts/predict_demo.py --title "Data Analyst" --skills "sql, excel, tableau"
"""

from __future__ import annotations

import argparse
import sys

import sklearn

from skillscope.ml.predict import load_info, predict_job
from skillscope.ml.tracks import TRACKS

EXAMPLES = [
    ("Data Analyst", "sql, excel, tableau, power bi"),
    ("Machine Learning Engineer", "python, pytorch, tensorflow, aws, docker"),
    ("Data Engineer", "python, sql, spark, airflow, kafka, aws"),
]


def describe_models() -> None:
    print(f"scikit-learn in this process: {sklearn.__version__}")
    for track in TRACKS:
        info = load_info(track)
        if not info:
            print(f"  {track}: no info file found")
            continue
        macro_f1 = info["test_metrics"]["macro_f1"]
        print(
            f"  {track}: {info['classifier']} | trained {info['trained_at_utc']} | "
            f"test macro-F1 {macro_f1} | saved with scikit-learn {info['sklearn_version']}"
        )


def show(track: str, title: str, skills: str, schedule: str | None, remote: bool) -> None:
    try:
        result = predict_job(track, title, skills, schedule, remote)
    except (ValueError, FileNotFoundError) as error:
        print(f"  [{track}] could not predict: {error}")
        return
    ranking = ", ".join(f"{p['label']} ({p['score']:+.2f})" for p in result["predictions"])
    print(f"  [{track}] top-3: {ranking}")
    if result["unrecognised_skills"]:
        print(f"      ignored unknown skills: {result['unrecognised_skills']}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", default=None)
    parser.add_argument("--skills", default=None)
    parser.add_argument("--schedule", default=None, help='e.g. "Full-time"')
    parser.add_argument("--remote", action="store_true")
    args = parser.parse_args()

    describe_models()
    print("\n(Scores are rankings between labels, not probabilities.)")

    cases = [(args.title or "", args.skills or "")] if (args.title or args.skills) else EXAMPLES
    for title, skills in cases:
        print(f"\nTitle: {title or '-'} | Skills: {skills or '-'}")
        for track in TRACKS:
            show(track, title, skills, args.schedule, args.remote)
    return 0


if __name__ == "__main__":
    sys.exit(main())