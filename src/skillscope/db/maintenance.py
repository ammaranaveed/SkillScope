"""Database maintenance helpers for stored job skills.

Supports batch updates of skill text and skill counts
for existing job records without inserting new listings.
"""
from __future__ import annotations

import sqlite3


def update_job_skills(conn: sqlite3.Connection, updates: list[tuple[str, int, int]]) -> int:
    """Rewrite the skills of stored jobs.

    Each update is (skills_text, n_skills, job_id). Returns how many rows were updated.
    """
    with conn:
        conn.executemany("UPDATE jobs SET skills = ?, n_skills = ? WHERE id = ?", updates)
    return len(updates)
