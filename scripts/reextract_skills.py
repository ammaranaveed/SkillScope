"""Re-run skill extraction on the descriptions already stored in SQLite (no internet needed).

Run from the project root:  python scripts/reextract_skills.py

Use it after the extractor or the alias list changes. Note: descriptions are stored cut at
20,000 characters, so skills mentioned only after that point (very rare) can be lost.
"""

from __future__ import annotations

import sys

from skillscope.db.database import connect
from skillscope.db.maintenance import update_job_skills
from skillscope.etl.skill_extractor import SkillExtractor
from skillscope.ml.predict import known_skills, load_model


def main() -> int:
    extractor = SkillExtractor(known_skills(load_model("skills_only")))

    with connect() as conn:
        rows = conn.execute("SELECT id, description, skills FROM jobs").fetchall()
        updates: list[tuple[str, int, int]] = []
        for row in rows:
            skills = extractor.extract(row["description"] or "")
            text = "|".join(skills)
            if text != row["skills"]:
                updates.append((text, len(skills), row["id"]))
        changed = update_job_skills(conn, updates)

    print(f"Jobs checked: {len(rows):,}")
    print(f"Jobs whose skills changed: {changed:,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())