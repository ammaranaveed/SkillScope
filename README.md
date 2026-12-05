# SkillScope: Dynamic Job Market & Skills Intelligence

Predicts data-job role categories from required skills using an end-to-end
scikit-learn Pipeline, and compares a 2023 historical dataset with live job listings.

## Status
Phase 1: project setup (in progress)

## Setup (Windows PowerShell)
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    pip install -e .
    python scripts/download_data.py

## Data sources
- Luke Barousse, Data Jobs dataset (Hugging Face, Apache-2.0)
- Arbeitnow and Remotive public job APIs (attribution required, added in later phases)