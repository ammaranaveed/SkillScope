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

# Historical dataset
HF_DATASET_ID = "lukebarousse/data_jobs"
RAW_CSV = DATA_RAW / "data_jobs.csv"
SAMPLE_CSV = DATA_SAMPLES / "data_jobs_sample.csv"

# One seed everywhere so results are reproducible.
RANDOM_STATE = 42