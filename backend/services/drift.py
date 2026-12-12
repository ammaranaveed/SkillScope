"""The drift report and the weak-label validation, read from the saved JSON files."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from backend.services.reports import ReportMissing, read_json_report
from backend.settings import Settings

DRIFT_FILE = "drift_results.json"
VALIDATION_FILE = "weak_label_validation.json"

DRIFT_NOTES = [
    "The difference between 2023 and live data mixes time, source (worldwide scrape vs one "
    "European job board) and skill-extraction method. It is called distribution shift, not "
    "concept drift.",
    "Live labels come from title rules (not manual checking). Only families whose rules met the "
    "precision threshold on 2023 data are evaluated.",
    "Skills listed MORE often now are stronger evidence than skills listed LESS often, because "
    "the live extraction finds fewer skills per posting.",
]


def drift_overview(settings: Settings) -> dict:
    drift = read_json_report(settings.reports_dir, DRIFT_FILE, "Run: python scripts/evaluate_drift.py")
    try:
        validation = read_json_report(
            settings.reports_dir, VALIDATION_FILE, "Run: python scripts/validate_weak_labels.py"
        )
    except ReportMissing:
        validation = None

    path = Path(settings.reports_dir) / DRIFT_FILE
    generated = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return {
        "generated_at": generated.isoformat(timespec="seconds"),
        "drift": drift,
        "weak_label_validation": validation,
        "notes": DRIFT_NOTES,
    }