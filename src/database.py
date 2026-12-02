"""SQLite persistence layer for resume analyses."""

import json
import sqlite3
from pathlib import Path
from typing import Any


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resume_filename TEXT NOT NULL,
    job_title TEXT NOT NULL,
    company_name TEXT DEFAULT '',
    resume_word_count INTEGER NOT NULL,
    resume_page_count INTEGER NOT NULL,
    jd_word_count INTEGER NOT NULL,
    overall_score REAL NOT NULL,
    tfidf_similarity REAL NOT NULL,
    skill_match_rate REAL NOT NULL,
    matching_skills_json TEXT NOT NULL,
    missing_skills_json TEXT NOT NULL,
    resume_skills_json TEXT NOT NULL,
    jd_skills_json TEXT NOT NULL,
    category_breakdown_json TEXT NOT NULL,
    top_keywords_json TEXT NOT NULL,
    suggestions_json TEXT NOT NULL,
    resume_preview TEXT NOT NULL,
    job_description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


def get_connection(db_path: Path) -> sqlite3.Connection:
    """Create a SQLite connection with Row factory enabled."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    """Initialize the database schema if it does not exist."""
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()


def save_analysis(db_path: Path, result: dict[str, Any]) -> int:
    """Persist a completed analysis and return its row ID."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO analyses (
                resume_filename, job_title, company_name,
                resume_word_count, resume_page_count, jd_word_count,
                overall_score, tfidf_similarity, skill_match_rate,
                matching_skills_json, missing_skills_json,
                resume_skills_json, jd_skills_json,
                category_breakdown_json, top_keywords_json,
                suggestions_json, resume_preview, job_description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result["resume_filename"],
                result["job_title"],
                result.get("company_name", ""),
                result["resume_word_count"],
                result["resume_page_count"],
                result["jd_word_count"],
                result["overall_score"],
                result["tfidf_similarity"],
                result["skill_match_rate"],
                json.dumps(result["matching_skills"]),
                json.dumps(result["missing_skills"]),
                json.dumps(result["resume_skills"]),
                json.dumps(result["jd_skills"]),
                json.dumps(result["category_breakdown"]),
                json.dumps(result["top_keywords"]),
                json.dumps(result["suggestions"]),
                result["resume_preview"],
                result["job_description"],
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Deserialize a database row into an API-ready dictionary."""
    return {
        "id": row["id"],
        "resume_filename": row["resume_filename"],
        "job_title": row["job_title"],
        "company_name": row["company_name"],
        "resume_word_count": row["resume_word_count"],
        "resume_page_count": row["resume_page_count"],
        "jd_word_count": row["jd_word_count"],
        "overall_score": row["overall_score"],
        "tfidf_similarity": row["tfidf_similarity"],
        "skill_match_rate": row["skill_match_rate"],
        "matching_skills": json.loads(row["matching_skills_json"]),
        "missing_skills": json.loads(row["missing_skills_json"]),
        "resume_skills": json.loads(row["resume_skills_json"]),
        "jd_skills": json.loads(row["jd_skills_json"]),
        "category_breakdown": json.loads(row["category_breakdown_json"]),
        "top_keywords": json.loads(row["top_keywords_json"]),
        "suggestions": json.loads(row["suggestions_json"]),
        "resume_preview": row["resume_preview"],
        "job_description": row["job_description"],
        "created_at": row["created_at"],
    }


def list_analyses(db_path: Path, limit: int = 50) -> list[dict[str, Any]]:
    """Return saved analyses ordered from newest to oldest."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM analyses ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [_row_to_dict(row) for row in rows]


def get_analysis(db_path: Path, analysis_id: int) -> dict[str, Any] | None:
    """Fetch a single analysis record by ID."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM analyses WHERE id = ?",
            (analysis_id,),
        ).fetchone()
    return _row_to_dict(row) if row else None


def delete_analysis(db_path: Path, analysis_id: int) -> bool:
    """Delete an analysis record by ID. Returns True if a row was removed."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM analyses WHERE id = ?",
            (analysis_id,),
        )
        conn.commit()
        return cursor.rowcount > 0
