# SkillScope: Job Market & Skills Intelligence

Predicts data-job role categories from job postings with an end-to-end scikit-learn
Pipeline, and (planned) compares the 2023 historical data with live job listings.

## Status
- [x] Data cleaning, time-based split, EDA
- [x] Pipeline (preprocessing + model), GridSearchCV with time-aware CV
- [x] One-time evaluation on a held-out test set, model saved with joblib
- [ ] Live job APIs (Arbeitnow, Remotive), SQLite, drift test (planned)
- [ ] FastAPI backend and React frontend (planned)

## Two models (tracks)
| Track | Input | Output | Test macro-F1 | Majority baseline |
|---|---|---|---|---|
| `title_skills` | title + skills + metadata | 10 job categories | 0.900 (accuracy 0.934) | 0.041 |
| `skills_only` | skills + metadata, no title | 7 role families | 0.399 (accuracy 0.560) | 0.068 |

**Important:** the dataset's label (`job_title_short`) is derived from the job title,
so `title_skills` mostly standardises titles. `skills_only` answers the harder question:
"which role do these skills point to?" Skills overlap a lot between roles (for example
Business Analyst vs Data Analyst), so this model is a ranked suggestion, not a verdict.

## Method
- Data: Luke Barousse "Data Jobs" (Hugging Face, Apache-2.0), 785,741 postings from 2023.
- Rows without any listed skill (14.9%) are excluded; 845 duplicate postings removed.
- Split by time: train Jan-Sep 2023, test Oct-Dec 2023. Experiments used Aug-Sep as validation;
  the test set was used once, at the end.
- Pipeline: ColumnTransformer (TF-IDF on skills and title, StandardScaler on numbers,
  OneHotEncoder on schedule type) followed by a linear classifier.
- GridSearchCV: 14 candidates (LinearSVC and LogisticRegression, C and class_weight),
  TimeSeriesSplit with 4 folds, scoring macro-F1, run on a 100k stratified sample.
- Main metric: macro-F1, because the classes are imbalanced (largest/smallest = 15.9x).

## Limitations
- The label comes from the dataset creator, not from manual verification.
- Senior vs non-Senior roles cannot be separated by skills, so `skills_only` uses 7 families.
- `job_country` is unreliable (some US cities are labelled Sudan), so it is not used.
- LogisticRegression's best C (3.0) was the largest value tried for `title_skills`.
- Training data covers 2023 only.
- Live-job skills are found by keyword matching in descriptions, which differs from how the 2023
  dataset's skills were produced. Remotive publication dates have no timezone and are assumed UTC.

## Setup (Windows PowerShell)
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    pip install -e .
    python -m pytest

## Reproduce the results
    python scripts/download_data.py
    python scripts/inspect_data.py
    python scripts/prepare_data.py
    python scripts/run_baselines.py
    python scripts/tune.py --track skills_only
    python scripts/tune.py --track title_skills
    python scripts/final_evaluate.py --track skills_only
    python scripts/final_evaluate.py --track title_skills

## Try the saved models (no training)
    python scripts/predict_demo.py
    python scripts/predict_demo.py --title "Data Analyst" --skills "sql, excel, tableau"

## Data sources
- Luke Barousse, Data Jobs dataset, Apache-2.0: https://huggingface.co/datasets/lukebarousse/data_jobs
- Live listings: Arbeitnow public API (https://www.arbeitnow.com) and Remotive public API
  (https://remotive.com). Jobs are stored locally with their source and original link, and any
  display links back to the source. Remotive jobs are used only for local analysis: they are not
  republished or submitted to third-party sites, and raw listings are not committed to GitHub.