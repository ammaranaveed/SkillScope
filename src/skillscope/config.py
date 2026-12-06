"""Central configuration: all project paths and constants live here."""

from pathlib import Path

# config.py is at <root>/src/skillscope/config.py, so root is two levels up.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
DATA_RAW = DATA_DIR / "raw"
DATA_PROCESSED = DATA_DIR / "processed"
DATA_SAMPLES = DATA_DIR / "samples"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

# Historical dataset
HF_DATASET_ID = "lukebarousse/data_jobs"
RAW_CSV = DATA_RAW / "data_jobs.csv"
SAMPLE_CSV = DATA_SAMPLES / "data_jobs_sample.csv"

# Cleaned dataset produced by scripts/prepare_data.py
CLEAN_CSV = DATA_PROCESSED / "jobs_clean.csv"

# Time-based split: postings from this date onwards form the held-out test set.
# The data covers 2023, so this gives Jan-Sep for training and Oct-Dec for testing.
TEST_START_DATE = "2023-10-01"
# Inside the training period, postings from this date onwards are used as a
# validation set for experiments. The test set (Oct-Dec) is never touched until the end.
VALIDATION_START_DATE = "2023-08-01"

# One seed everywhere so results are reproducible.
RANDOM_STATE = 42

# Local SQLite database: live job listings and sync history (ignored by Git, see *.db)
DB_PATH = DATA_DIR / "skillscope.db"

# Live job APIs
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"
REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
HTTP_TIMEOUT_SECONDS = 20
HTTP_USER_AGENT = "SkillScope-student-project/0.1 (+https://github.com/ammaranaveed/SkillScope)"