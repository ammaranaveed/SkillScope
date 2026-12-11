# SkillScope: Job Market & Skills Intelligence

SkillScope predicts which data/software role a job posting points to, using an end-to-end
scikit-learn Pipeline, and measures how much the skills employers ask for have shifted since
2023 by comparing the historical dataset with recently posted live listings.

## Status
- [x] Data cleaning, time-based split, EDA
- [x] One Pipeline (preprocessing + model), GridSearchCV with time-aware cross-validation
- [x] One-time evaluation on a held-out test set; models saved and reloaded with joblib
- [x] Live ingestion (Arbeitnow, Remotive), SQLite storage, sync history, duplicate handling
- [x] Weak labels from titles, validated on 2023 data; drift report with bootstrap intervals
- [ ] FastAPI backend and web frontend (in progress)

## Two models (tracks)
| Track | Input | Output | Test macro-F1 | Test accuracy | Majority baseline (macro-F1) |
|---|---|---|---|---|---|
| `title_skills` | title + skills + metadata | 10 job categories | 0.900 | 0.934 | 0.041 |
| `skills_only` | skills + metadata, no title | 7 role families | 0.399 | 0.560 | 0.068 |

The dataset's label (`job_title_short`) is derived from the job title, so `title_skills`
mostly standardises titles; part of its score comes from titles it has seen in training
(see `reports/memorization_check.txt`). `skills_only` answers the harder question: which role
do these skills point to? Skills overlap a lot between roles (for example Business Analyst
and Data Analyst), so its output is a **ranked suggestion**, not a verdict. The scores shown by
the models are margins, not probabilities, and are never presented as "percent confident".

## Method
- Data: Luke Barousse "Data Jobs" (Hugging Face, Apache-2.0), 785,741 postings from 2023.
  845 duplicate postings removed; rows without a listed skill (14.9%) are excluded
  (667,989 usable rows).
- Split by time: train Jan-Sep 2023 (512,840 rows), test Oct-Dec 2023 (155,149 rows).
  Experiments used Aug-Sep as validation; the test set was used once, at the end.
- Pipeline: `ColumnTransformer` (TF-IDF on skills and on the title, `StandardScaler` on numbers,
  `OneHotEncoder` on schedule type) followed by a linear classifier.
- GridSearchCV: 14 candidates (LinearSVC and LogisticRegression; C and class_weight),
  `TimeSeriesSplit` with 4 folds (always train on the past, validate on what follows),
  scoring macro-F1, run on a 100k stratified sample, then refit on the full training period.
- Main metric: macro-F1, because classes are imbalanced (largest/smallest = 15.9x).
- Model registry: each model has an `*_info.json` file (metrics, settings, training date,
  library versions) in `models/`; the API reads these files.

## Live data and drift
- Sources: Arbeitnow and Remotive public APIs. Skills are found by keyword matching in the job
  description (the 2023 dataset's skills were produced by a different pipeline).
- Weak labels: keyword rules on titles (`src/skillscope/ml/weak_labels.py`). They were checked against
  the 2023 training period before use; families below 90% agreement with the dataset are
  excluded as unvalidated, and the rules were frozen before any live score was computed.
- `scripts/evaluate_drift.py` reports scores with 95% bootstrap intervals on 2023 data (with dataset
  labels and with rule labels) and on live data, plus how often each skill is listed in 2023 vs live.
  Exact numbers are in `reports/drift_report.txt`.
- The 2023-to-live difference mixes time, source (worldwide scrape vs one European job board) and
  skill-extraction method; these cannot be separated, so it is called distribution shift, not
  concept drift. Postings that are listed more often now are stronger evidence than ones listed
  less often, because our extraction finds fewer skills per posting.

## Limitations
- The label comes from the dataset creator, not from manual verification.
- Senior vs non-Senior roles cannot be separated by skills, so `skills_only` uses 7 families.
- `job_country` is unreliable in the dataset (some US cities are labelled Sudan), so it is not used.
- For `title_skills`, the best LogisticRegression C (3.0) was the largest value tried.
- Training data covers 2023 only; the live data covers about one month, so no live trend is claimed.
- Only about half of live postings mention a recognised skill, and most live postings are outside
  the role families, so live evaluation uses a few hundred rows.
- Some skills (for example `c`, `go`, `word`) are skipped in live extraction because they are
  ordinary words; they are left out of drift comparisons.
- Remotive's API returned few listings; it is a secondary source. Its publication dates have no
  timezone and are assumed UTC.
- Rule-based labels are approximate (2.5-9% disagreement with the dataset on reliable families).

## Setup (Windows PowerShell)
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    pip install -e .
    python -m pytest

## Reproduce
    python scripts/download_data.py
    python scripts/inspect_data.py
    python scripts/prepare_data.py
    python scripts/make_eda_plots.py
    python scripts/run_baselines.py
    python scripts/tune.py --track skills_only
    python scripts/tune.py --track title_skills
    python scripts/final_evaluate.py --track skills_only
    python scripts/final_evaluate.py --track title_skills
    python scripts/analyze_title_memorization.py
    python scripts/sync_jobs.py
    python scripts/validate_weak_labels.py
    python scripts/evaluate_drift.py

## Try the saved models (no training)
    python scripts/predict_demo.py
    python scripts/predict_demo.py --title "Data Analyst" --skills "sql, excel, tableau"

## Project layout
    src/skillscope/   etl/ (cleaning, skills, extractor), ingestion/ (APIs, sync), db/ (SQLite), ml/
    scripts/          runnable steps (data, training, sync, evaluation)
    tests/            pytest suite (no internet needed)
    models/           saved Pipelines (.joblib) and their info files
    reports/          figures, metrics and reports (aggregate numbers only)
    data/             raw/processed data (git-ignored) and a small sample

## Data sources and attribution
- Luke Barousse, Data Jobs dataset, Apache-2.0: https://huggingface.co/datasets/lukebarousse/data_jobs
- Live listings: Arbeitnow public API (https://www.arbeitnow.com) and Remotive public API
  (https://remotive.com). Jobs are stored locally with their source and original link, and any
  display links back to the source. Remotive jobs are used only for local analysis: they are not
  republished or submitted to third-party sites, and raw listings are not committed to GitHub.