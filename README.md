# SkillScope: Job Market & Skills Intelligence
**Live demo:** https://skill-scope-one.vercel.app

SkillScope predicts which data or software role a job posting points to, using an end-to-end
scikit-learn Pipeline. It also compares 2023 job postings with recently posted live listings to
show which skills are rising, and presents everything in a web app.

![Overview](docs/screenshots/overview.png)

## What it does
- **Role predictor:** two models (skills only, and title + skills) suggest the closest roles.
- **Skills intelligence:** most asked-for skills, skills that appear together, skills by role, and a
  "then vs now" comparison between 2023 and live listings.
- **Explore jobs:** search live postings and open the original ad.
- **Model lab:** model scores with confidence intervals, rule checks and data pipeline status.

| | |
|---|---|
| ![Jobs](docs/screenshots/jobs.png) | ![Skills](docs/screenshots/skills.png) |
| ![Predictor](docs/screenshots/predict.png) | ![Model lab](docs/screenshots/lab.png) |

## Machine learning (course requirements)
| Requirement | Where |
|---|---|
| Runs on the student's own laptop | See "Run it" below |
| Own commits on GitHub | Commit history of this repository |
| One Pipeline (preprocessing + model) | `src/skillscope/ml/pipeline.py` |
| Cross-validated hyperparameter search | `scripts/tune.py` (GridSearchCV, time-ordered folds) |
| Score on a held-out test set | `scripts/final_evaluate.py` (Oct-Dec 2023, used once) |
| Saved model reloads (joblib) | `scripts/predict_demo.py` loads the saved models in a fresh process |

## Results
| Model | Input | Output | Test macro-F1 | Test accuracy | Majority baseline (macro-F1) |
|---|---|---|---|---|---|
| `title_skills` | title + skills + metadata | 10 job categories | 0.900 | 0.934 | 0.041 |
| `skills_only` | skills + metadata, no title | 7 role families | 0.399 | 0.560 | 0.068 |

The dataset's label (`job_title_short`) is derived from the job title, so `title_skills` mostly
standardises titles; its macro-F1 is 0.959 on titles seen in training and 0.789 on unseen titles
(`reports/memorization_check.txt`). `skills_only` answers the harder question (which role do these
skills point to?) and is presented as a **ranked suggestion**: scores are margins, not probabilities,
and no "percent confident" is shown.

## How it works
```mermaid
flowchart LR
  A[2023 dataset<br/>785k postings] --> C[Clean + time split]
  B[Arbeitnow + Remotive APIs] --> D[Sync + skill extraction] --> E[(SQLite)]
  C --> F[Pipeline + GridSearchCV] --> G[joblib models]
  G --> H[FastAPI]
  E --> H
  H --> I[React web app]
```

- **Data:** Luke Barousse "Data Jobs" (Hugging Face, Apache-2.0), 785,741 postings from 2023;
  845 duplicates removed; rows without a listed skill excluded (667,989 usable rows).
- **Split by time:** train Jan-Sep 2023, test Oct-Dec 2023. The test set was scored once, at the end.
- **Pipeline:** `ColumnTransformer` (TF-IDF on skills and title, `StandardScaler` on numbers,
  `OneHotEncoder` on schedule type) followed by a linear classifier.
- **Search:** GridSearchCV, 14 candidates, `TimeSeriesSplit` (4 folds), scoring macro-F1.
- **Live data:** Arbeitnow and Remotive public APIs, stored in SQLite with source links; skills are
  found by keyword matching in descriptions.
- **Drift check:** roles of live jobs are guessed from titles with rules that were validated on 2023
  data before use (`reports/weak_label_validation.txt`). Scores come with 95% bootstrap intervals
  (`reports/drift_report.txt`).
- **API:** FastAPI, read-only. Syncing and training run from the command line on purpose.

## Run it (Windows PowerShell)
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
python -m pytest

cd frontend
npm install
cd ..
.\scripts\dev.ps1
```
`dev.ps1` starts the API (http://127.0.0.1:8000, docs at `/docs`) and the web app
(http://localhost:5173) in two windows. To refresh live jobs: `python scripts/sync_jobs.py`.

Reproduce the models: `scripts/download_data.py`, `prepare_data.py`, `tune.py --track ...`,
`final_evaluate.py --track ...` (see the `scripts` folder).

## Testing
- 138 automated backend tests (`python -m pytest`), including API tests with mocked data and no internet.
- `python scripts/check_deploy.py --url <api address>` smoke-tests a running API (local or online).
- The frontend is checked by the TypeScript compiler (`npm run build`) and by hand; it has no automated tests.
- GitHub Actions runs the backend tests and the frontend build on every push.

## Online demo
Both parts run on Vercel's free plan: the web app as a static site and the API as a Python (FastAPI) function. Things to know:
- The API is serverless: the first request after a quiet period can take a few seconds while it starts; the web app waits and retries by itself.
- The online API reads a **frozen snapshot** of the live jobs (`deploy/skillscope_deploy.db`: Arbeitnow postings without their descriptions, created by `scripts/export_deploy_db.py`). Remotive jobs are not included. The deployed files are read-only, so the API works on a temporary copy of that snapshot. To refresh it: sync locally, export again, then run `scripts/publish_vercel_api.py` and deploy again.
- `scripts/publish_vercel_api.py` prepares the API project (entry file, dependency list, code, models, reports, snapshot); the libraries are listed in `requirements-api.txt`.

## API
| Endpoint | Purpose |
|---|---|
| `GET /api/health` | API, database and model status |
| `POST /api/predict` | Role suggestions from a title and/or skills |
| `GET /api/jobs`, `/api/jobs/filters` | Search live listings |
| `GET /api/analytics/overview`, `/skills`, `/trends` | Dashboard numbers |
| `GET /api/models` | Saved models and their metrics |
| `GET /api/sync/status` | Data pipeline status |
| `GET /api/drift` | Scores on 2023 vs live data, skill shifts |

## Limitations
- The label comes from the dataset creator, not from manual checking.
- Senior and non-Senior roles cannot be told apart by skills, so `skills_only` uses 7 families.
- 2023 data comes from a worldwide scrape; live data comes from two job boards (mostly European).
  The difference between them mixes time, source and skill-extraction method, so it is called
  distribution shift, not concept drift.
- Live roles are guessed from titles (rules, not manual checking); only roles whose rules agree
  with the dataset in at least 90% of cases are evaluated.
- Live skill extraction finds fewer skills per posting than the 2023 pipeline, so "rising" skills are
  stronger evidence than "falling" ones. Words such as `go` or `word` are skipped as too ambiguous.
- `job_country` is unreliable in the dataset (some US cities are labelled Sudan), so it is not used.
- Live data is a short snapshot (the posting dates are shown on the Overview page), so no live trend is claimed.
- Remotive's API returned few listings; it is a secondary source.
- Model versioning, rollback and automatic retraining were not built: verified labels for new
  postings are not available, so automatic retraining would learn from guesses.

## Data sources and attribution
- Luke Barousse, Data Jobs dataset, Apache-2.0: https://huggingface.co/datasets/lukebarousse/data_jobs
- Live listings: [Arbeitnow](https://www.arbeitnow.com) and [Remotive](https://remotive.com) public APIs.
  Jobs link back to their source. Remotive jobs are used only for local analysis and are not
  republished, committed to this repository or included in the online snapshot.