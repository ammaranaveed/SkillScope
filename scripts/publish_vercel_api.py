"""Prepare the SkillScope API as a Vercel project (a Python function) and print the deploy commands.

Run from the project root:
    python scripts/publish_vercel_api.py
    python scripts/publish_vercel_api.py --cors "http://localhost:5173,https://YOUR-APP.vercel.app"

It writes a clean folder build/skillscope-api (API code, models, reports, demo database, an entry file
and the dependency list). That folder is deployed with the Vercel CLI; the commands are printed at the end.
"""

from __future__ import annotations

import argparse
import shutil
import sys

from skillscope.config import PROJECT_ROOT

STAGING = PROJECT_ROOT / "build" / "skillscope-api"

COPY_DIRS = {"backend": "backend", "src/skillscope": "src/skillscope"}
COPY_FILES = [
    "deploy/skillscope_deploy.db",
    "reports/historical_summary.json",
    "reports/drift_results.json",
    "reports/weak_label_validation.json",
    "models/skills_only.joblib",
    "models/title_skills.joblib",
    "models/skills_only_info.json",
    "models/title_skills_info.json",
]


def dependencies() -> list[str]:
    """The API libraries, read from requirements-api.txt (uvicorn is not needed on Vercel)."""
    lines = (PROJECT_ROOT / "requirements-api.txt").read_text(encoding="utf-8").splitlines()
    return [
        line.strip()
        for line in lines
        if line.strip() and not line.startswith("#") and not line.lower().startswith("uvicorn")
    ]


def pyproject() -> str:
    items = ",\n".join(f'    "{item}"' for item in dependencies())
    return f'''[project]
name = "skillscope-api"
version = "0.1.0"
requires-python = ">=3.12,<3.14"
dependencies = [
{items},
]

[tool.vercel]
entrypoint = "index:app"
'''


def entry_file(cors: str | None) -> str:
    cors_line = f'os.environ.setdefault("SKILLSCOPE_CORS_ORIGINS", "{cors}")\n' if cors else ""
    return f'''"""Vercel entry point: makes src/ importable, prepares the database and exposes the FastAPI app."""

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

# Deployed files are read-only (only the temp folder is writable): work on a copy of the demo database.
WORK_DB = Path(tempfile.gettempdir()) / "skillscope_deploy.db"
if not WORK_DB.exists():
    shutil.copyfile(ROOT / "deploy" / "skillscope_deploy.db", WORK_DB)
os.environ.setdefault("SKILLSCOPE_DB_PATH", str(WORK_DB))
{cors_line}
from backend.main import app  # noqa: E402  (must come after the paths and settings above)

__all__ = ["app"]
'''


def build(cors: str | None) -> None:
    if STAGING.exists():
        shutil.rmtree(STAGING)
    STAGING.mkdir(parents=True)

    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info")
    for source, target in COPY_DIRS.items():
        shutil.copytree(PROJECT_ROOT / source, STAGING / target, ignore=ignore)

    for relative in COPY_FILES:
        source = PROJECT_ROOT / relative
        if not source.exists():
            raise FileNotFoundError(f"{relative} is missing. Create it first (see the README).")
        destination = STAGING / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

    (STAGING / "pyproject.toml").write_text(pyproject(), encoding="utf-8")
    (STAGING / "index.py").write_text(entry_file(cors), encoding="utf-8")

    files = [path for path in STAGING.rglob("*") if path.is_file()]
    size = sum(path.stat().st_size for path in files) / 1_000_000
    print(f"Prepared {len(files)} files ({size:.1f} MB) in {STAGING}")
    print("Libraries:", ", ".join(dependencies()))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cors", help="website addresses allowed to call the API, separated by commas")
    args = parser.parse_args()

    if args.cors and any(character in args.cors for character in '"\r\n\\'):
        print("ERROR: --cors must not contain quotes, backslashes or line breaks.")
        return 1

    build(args.cors)
    print("\nNext, deploy that folder (run these in a terminal):")
    print(f"  cd {STAGING}")
    print("  npx vercel@latest login")
    print("  npx vercel@latest deploy --prod --yes")
    return 0


if __name__ == "__main__":
    sys.exit(main())