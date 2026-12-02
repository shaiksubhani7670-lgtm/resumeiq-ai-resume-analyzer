"""Database persistence tests for AI Resume Analyzer."""

from pathlib import Path

from src.analyzer import analyze_resume_against_jd
from src.database import delete_analysis, get_analysis, init_db, list_analyses, save_analysis


def test_sqlite_crud_roundtrip(tmp_path: Path):
    db_path = tmp_path / "test_resume.db"
    init_db(db_path)

    analysis = analyze_resume_against_jd(
        resume_text="Skills: Python, Flask, SQLite, Pandas, Scikit-learn. Projects: Built NLP matcher with 90% accuracy.",
        job_description="Hiring Python Flask developer with Scikit-learn, SQLite, and Docker skills.",
        resume_filename="candidate.pdf",
        resume_page_count=1,
        job_title="Python Developer",
        company_name="TestCorp",
    )

    record_id = save_analysis(db_path, analysis)
    assert record_id > 0

    fetched = get_analysis(db_path, record_id)
    assert fetched is not None
    assert fetched["job_title"] == "Python Developer"
    assert fetched["company_name"] == "TestCorp"
    assert fetched["overall_score"] == analysis["overall_score"]

    rows = list_analyses(db_path)
    assert len(rows) == 1
    assert rows[0]["id"] == record_id

    assert delete_analysis(db_path, record_id) is True
    assert get_analysis(db_path, record_id) is None
    assert delete_analysis(db_path, record_id) is False
