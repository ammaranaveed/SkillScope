"""Tests for skill aliases, the extractor's alias handling and the skills-update helper."""

from skillscope.db.database import connect, save_jobs
from skillscope.db.maintenance import update_job_skills
from skillscope.etl.skill_extractor import SkillExtractor
from skillscope.etl.skills import canonical_skill, canonicalize_skill_text
from skillscope.ml.predict import normalize_skills


def test_canonical_skill_and_text():
    assert canonical_skill("powerbi") == "power bi"
    assert canonical_skill("python") == "python"
    assert canonicalize_skill_text("powerbi|sql|power bi") == "power bi|sql"
    assert canonicalize_skill_text("") == ""


def test_alias_spellings_become_one_skill_in_the_extractor():
    extractor = SkillExtractor({"power bi", "powerbi", "sql"})
    assert extractor.extract("PowerBI, Power BI and SQL") == ["power bi", "sql"]


def test_alias_is_found_even_if_only_the_main_spelling_is_known():
    # Alias recognition must work even when the vocabulary
    # contains only the canonical skill spelling.
    extractor = SkillExtractor({"power bi", "sql"})
    assert extractor.extract("We use PowerBI daily") == ["power bi"]

def test_typed_input_uses_the_main_spelling():
    assert normalize_skills("PowerBI, power bi, SQL") == "power bi|sql"


def test_update_job_skills(tmp_path):
    job = {
        "source": "arbeitnow", "source_job_id": "a", "title": "Data Analyst", "company": "Acme",
        "location": "Berlin", "remote": False, "job_types": "", "tags": "", "posted_at": None,
        "url": "https://example.com/a", "description": "text", "skills": "powerbi", "n_skills": 1,
    }
    with connect(tmp_path / "t.db") as conn:
        save_jobs(conn, [job], "2026-12-06T10:00:00+00:00")
        job_id = conn.execute("SELECT id FROM jobs").fetchone()["id"]
        assert update_job_skills(conn, [("power bi|sql", 2, job_id)]) == 1
        row = conn.execute("SELECT skills, n_skills FROM jobs").fetchone()
        assert (row["skills"], row["n_skills"]) == ("power bi|sql", 2)
