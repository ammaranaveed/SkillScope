"""Download the historical dataset from Hugging Face and create a small sample.

Run from the project root:  python scripts/download_data.py

An existing raw CSV is reused to avoid unnecessary downloads.
The default sample contains 2000 randomly selected rows.
A fixed random state ensures reproducible sample selection
when the same source dataset is used.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd
from huggingface_hub import snapshot_download

from skillscope.config import (
    DATA_RAW,
    DATA_SAMPLES,
    HF_DATASET_ID,
    RANDOM_STATE,
    RAW_CSV,
    SAMPLE_CSV,
)


def download_raw_csv() -> bool:
    """Download the dataset repo and copy its CSV to data/raw/. Returns success."""
    DATA_RAW.mkdir(parents=True, exist_ok=True)

    if RAW_CSV.exists():
        print(f"Already downloaded: {RAW_CSV}")
        return True

    print(f"Downloading {HF_DATASET_ID} (about 231 MB, please wait)...")
    local_dir = Path(snapshot_download(repo_id=HF_DATASET_ID, repo_type="dataset"))

    csv_files = sorted(local_dir.rglob("*.csv"))
    if not csv_files:
        print("ERROR: no CSV file found in the downloaded dataset.")
        return False

    # If there are several CSVs, the biggest one is the main data file.
    source = max(csv_files, key=lambda p: p.stat().st_size)
    print(f"Using file: {source.name}")
    shutil.copy(source, RAW_CSV)
    return True


def create_sample(n_rows: int = 2000) -> None:
    """Save a small random sample that is safe to commit and use in tests."""
    DATA_SAMPLES.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(RAW_CSV)

    print(f"Full dataset: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print("Columns:", list(df.columns))

    sample = df.sample(n=n_rows, random_state=RANDOM_STATE)
    sample.to_csv(SAMPLE_CSV, index=False)
    print(f"Sample saved: {SAMPLE_CSV} ({n_rows} rows)")


def main() -> int:
    if not download_raw_csv():
        return 1
    create_sample()
    return 0


if __name__ == "__main__":
    sys.exit(main())
