"""Read JSON report files written by the scripts."""

from __future__ import annotations

import json
from pathlib import Path


class ReportMissing(FileNotFoundError):
    """A report file the dashboard needs has not been created yet."""


def read_json_report(reports_dir: Path, name: str, hint: str) -> dict:
    path = Path(reports_dir) / name
    if not path.exists():
        raise ReportMissing(f"{name} not found. {hint}")
    return json.loads(path.read_text(encoding="utf-8"))