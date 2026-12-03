"""Relational SQLite persistence layer for users, resumes, job descriptions, analyses, and reports."""

import json
import sqlite3
from pathlib import Path
from typing import Any


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL,
    file_reference TEXT NOT NULL,
    extracted_text_reference TEXT NOT NULL,
    page_count INTEGER NOT NULL DEFAULT 1,
    word_count INTEGER NOT NULL DEFAULT 0,
    extracted_sections_json TEXT NOT NULL DEFAULT '{}',
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processing_status TEXT NOT NULL DEFAULT 'processed',
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS job_descriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    job_title TEXT NOT NULL,
    company_name TEXT DEFAULT '',
    job_description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    resume_id INTEGER NOT NULL,
    job_description_id INTEGER NOT NULL,
    overall_score REAL NOT NULL,
    text_similarity REAL NOT NULL,
    skill_coverage REAL NOT NULL,
    keyword_coverage REAL NOT NULL,
    result_data TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (resume_id) REFERENCES resumes (id) ON DELETE CASCADE,
    FOREIGN KEY (job_description_id) REFERENCES job_descriptions (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    analysis_id INTEGER NOT NULL,
    file_reference TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (analysis_id) REFERENCES analyses (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users (email);
CREATE INDEX IF NOT EXISTS idx_resumes_user ON resumes (user_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_jd_user ON job_descriptions (user_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_analyses_user ON analyses (user_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_reports_user ON reports (user_id, analysis_id);
"""


def get_connection(db_path: Path) -> sqlite3.Connection:
    """Create a SQLite connection with foreign keys and Row factory enabled."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path) -> None:
    """Initialize relational schema and safely migrate legacy single-user analyses table if present."""
    with get_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='analyses'"
        ).fetchone()
        if existing:
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(analyses)").fetchall()
            }
            if "user_id" not in cols:
                # Preserve legacy records safely before creating the multi-user schema
                conn.execute("ALTER TABLE analyses RENAME TO analyses_legacy")
        conn.executescript(SCHEMA_SQL)
        conn.commit()


# ------------------------------------------------------------------
# User Operations
# ------------------------------------------------------------------
def create_user(db_path: Path, full_name: str, email: str, password_hash: str) -> int:
    """Insert a new user record and return its ID."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
            (full_name.strip(), email.strip().lower(), password_hash),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_user_by_email(db_path: Path, email: str) -> dict[str, Any] | None:
    """Fetch a user record by normalized email."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(db_path: Path, user_id: int) -> dict[str, Any] | None:
    """Fetch public user profile fields by ID (never returns password_hash)."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, full_name, email, created_at, updated_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def get_user_auth_by_id(db_path: Path, user_id: int) -> dict[str, Any] | None:
    """Fetch user record including password_hash for internal password verification."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def update_user_name(db_path: Path, user_id: int, full_name: str) -> bool:
    """Update a user's full name."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE users SET full_name = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (full_name.strip(), user_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def update_user_password(db_path: Path, user_id: int, new_password_hash: str) -> bool:
    """Update a user's password hash."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_password_hash, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_user_account(db_path: Path, user_id: int) -> dict[str, list[str]]:
    """Delete a user account (cascading all owned records) and return file refs for cleanup."""
    with get_connection(db_path) as conn:
        resume_rows = conn.execute(
            "SELECT file_reference, extracted_text_reference FROM resumes WHERE user_id = ?",
            (user_id,),
        ).fetchall()
        report_rows = conn.execute(
            "SELECT file_reference FROM reports WHERE user_id = ?",
            (user_id,),
        ).fetchall()
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()

    return {
        "resume_files": [r["file_reference"] for r in resume_rows if r["file_reference"]],
        "text_files": [r["extracted_text_reference"] for r in resume_rows if r["extracted_text_reference"]],
        "report_files": [r["file_reference"] for r in report_rows if r["file_reference"]],
    }


# ------------------------------------------------------------------
# Resume Operations
# ------------------------------------------------------------------
def save_resume(
    db_path: Path,
    user_id: int,
    original_filename: str,
    stored_filename: str,
    file_reference: str,
    extracted_text_reference: str,
    page_count: int,
    word_count: int,
    extracted_sections: dict[str, Any],
    processing_status: str = "processed",
) -> int:
    """Save an uploaded resume record owned by user_id."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO resumes (
                user_id, original_filename, stored_filename, file_reference,
                extracted_text_reference, page_count, word_count,
                extracted_sections_json, processing_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                original_filename,
                stored_filename,
                file_reference,
                extracted_text_reference,
                page_count,
                word_count,
                json.dumps(extracted_sections),
                processing_status,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_resumes_for_user(db_path: Path, user_id: int, limit: int = 50) -> list[dict[str, Any]]:
    """Return uploaded resumes belonging exclusively to user_id."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM resumes WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    results: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["extracted_sections"] = json.loads(item["extracted_sections_json"])
        results.append(item)
    return results


def get_resume_for_user(db_path: Path, resume_id: int, user_id: int) -> dict[str, Any] | None:
    """Fetch a resume only if it belongs to user_id."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM resumes WHERE id = ? AND user_id = ?",
            (resume_id, user_id),
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    item["extracted_sections"] = json.loads(item["extracted_sections_json"])
    return item


def delete_resume_for_user(db_path: Path, resume_id: int, user_id: int) -> dict[str, Any] | None:
    """Delete a resume owned by user_id (cascading dependent analyses) and return file refs."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT file_reference, extracted_text_reference FROM resumes WHERE id = ? AND user_id = ?",
            (resume_id, user_id),
        ).fetchone()
        if not row:
            return None
        report_rows = conn.execute(
            """
            SELECT r.file_reference FROM reports r
            JOIN analyses a ON r.analysis_id = a.id
            WHERE a.resume_id = ? AND a.user_id = ?
            """,
            (resume_id, user_id),
        ).fetchall()
        conn.execute("DELETE FROM resumes WHERE id = ? AND user_id = ?", (resume_id, user_id))
        conn.commit()
    return {
        "file_reference": row["file_reference"],
        "extracted_text_reference": row["extracted_text_reference"],
        "report_files": [r["file_reference"] for r in report_rows if r["file_reference"]],
    }


# ------------------------------------------------------------------
# Job Description Operations
# ------------------------------------------------------------------
def save_job_description(
    db_path: Path,
    user_id: int,
    job_title: str,
    company_name: str,
    job_description: str,
) -> int:
    """Save a job description record owned by user_id."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO job_descriptions (user_id, job_title, company_name, job_description)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, job_title.strip(), company_name.strip(), job_description.strip()),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_jds_for_user(db_path: Path, user_id: int, limit: int = 25) -> list[dict[str, Any]]:
    """Return recent job descriptions owned by user_id."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM job_descriptions WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def get_jd_for_user(db_path: Path, jd_id: int, user_id: int) -> dict[str, Any] | None:
    """Fetch a job description only if owned by user_id."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM job_descriptions WHERE id = ? AND user_id = ?",
            (jd_id, user_id),
        ).fetchone()
    return dict(row) if row else None


# ------------------------------------------------------------------
# Analysis Operations
# ------------------------------------------------------------------
def save_analysis(
    db_path: Path,
    user_id: int,
    resume_id: int,
    job_description_id: int,
    result: dict[str, Any],
) -> int:
    """Persist a completed analysis linked to user, resume, and job description."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO analyses (
                user_id, resume_id, job_description_id,
                overall_score, text_similarity, skill_coverage, keyword_coverage,
                result_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                resume_id,
                job_description_id,
                result["overall_score"],
                result["text_similarity"],
                result["skill_coverage"],
                result["keyword_coverage"],
                json.dumps(result),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def _deserialize_analysis(row: sqlite3.Row) -> dict[str, Any]:
    data = json.loads(row["result_data"])
    data["id"] = row["id"]
    data["user_id"] = row["user_id"]
    data["resume_id"] = row["resume_id"]
    data["job_description_id"] = row["job_description_id"]
    data["overall_score"] = row["overall_score"]
    data["text_similarity"] = row["text_similarity"]
    data["skill_coverage"] = row["skill_coverage"]
    data["keyword_coverage"] = row["keyword_coverage"]
    data["created_at"] = row["created_at"]
    return data


def list_analyses_for_user(db_path: Path, user_id: int, limit: int = 100) -> list[dict[str, Any]]:
    """Return all analyses belonging exclusively to user_id."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM analyses WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [_deserialize_analysis(row) for row in rows]


def get_analysis_for_user(db_path: Path, analysis_id: int, user_id: int) -> dict[str, Any] | None:
    """Fetch a single analysis only if it belongs to user_id."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM analyses WHERE id = ? AND user_id = ?",
            (analysis_id, user_id),
        ).fetchone()
    return _deserialize_analysis(row) if row else None


def delete_analysis_for_user(db_path: Path, analysis_id: int, user_id: int) -> list[str] | None:
    """Delete an analysis owned by user_id and return any report file references."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id FROM analyses WHERE id = ? AND user_id = ?",
            (analysis_id, user_id),
        ).fetchone()
        if not row:
            return None
        rep_rows = conn.execute(
            "SELECT file_reference FROM reports WHERE analysis_id = ? AND user_id = ?",
            (analysis_id, user_id),
        ).fetchall()
        conn.execute("DELETE FROM analyses WHERE id = ? AND user_id = ?", (analysis_id, user_id))
        conn.commit()
    return [r["file_reference"] for r in rep_rows if r["file_reference"]]


def clear_analyses_for_user(db_path: Path, user_id: int) -> int:
    """Delete all analyses for a specific user."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM analyses WHERE user_id = ?", (user_id,))
        conn.commit()
        return int(cursor.rowcount)


# ------------------------------------------------------------------
# Report Operations
# ------------------------------------------------------------------
def save_report(db_path: Path, user_id: int, analysis_id: int, file_reference: str) -> int:
    """Record a generated PDF report linked to user and analysis."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO reports (user_id, analysis_id, file_reference) VALUES (?, ?, ?)",
            (user_id, analysis_id, file_reference),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_reports_for_user(db_path: Path, user_id: int, limit: int = 50) -> list[dict[str, Any]]:
    """List reports owned by user_id joined with analysis metadata."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT r.id, r.analysis_id, r.file_reference, r.created_at,
                   a.overall_score, a.result_data
            FROM reports r
            JOIN analyses a ON r.analysis_id = a.id
            WHERE r.user_id = ?
            ORDER BY r.id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    items: list[dict[str, Any]] = []
    for row in rows:
        meta = json.loads(row["result_data"])
        items.append(
            {
                "id": row["id"],
                "analysis_id": row["analysis_id"],
                "file_reference": row["file_reference"],
                "created_at": row["created_at"],
                "overall_score": row["overall_score"],
                "job_title": meta.get("job_title", "Target Role"),
                "company_name": meta.get("company_name", ""),
                "resume_filename": meta.get("resume_filename", "resume.pdf"),
            }
        )
    return items
