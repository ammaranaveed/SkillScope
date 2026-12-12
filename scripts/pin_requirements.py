"""Append the installed versions of the API packages to requirements.txt as pinned lines.

Run after `pip install fastapi uvicorn httpx`:  python scripts/pin_requirements.py
"""

from __future__ import annotations

import sys
from importlib.metadata import PackageNotFoundError, version

from skillscope.config import PROJECT_ROOT

PACKAGES = ["fastapi", "uvicorn", "httpx", "pydantic"]


def main() -> int:
    path = PROJECT_ROOT / "requirements.txt"
    lines = path.read_text(encoding="utf-8").splitlines()
    present = {
        line.split("==")[0].strip().lower()
        for line in lines
        if line.strip() and not line.startswith("#")
    }

    added: list[str] = []
    for name in PACKAGES:
        if name in present:
            continue
        try:
            added.append(f"{name}=={version(name)}")
        except PackageNotFoundError:
            print(f"{name} is not installed, skipped")

    if added:
        path.write_text("\n".join(lines + added) + "\n", encoding="utf-8")
    print("Added to requirements.txt:", added or "nothing (already pinned)")
    return 0


if __name__ == "__main__":
    sys.exit(main())