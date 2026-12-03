"""Relational database and user-isolation tests."""

from pathlib import Path

from src.analyzer import analyze_resume_against_jd
from src.database import (
    create_user,
    delete_analysis_for_user,
    delete_user_account,
    get_analysis_for_user,
    get_user_by_email,
    init_db,
    list_analyses_for_user,
    save_analysis,
    save_job_description,
    save_resume,
)
from src.security import hash_password


def test_relational_crud_and_user_isolation(tmp_path: Path):
    db_path = tmp_path / "test_resume.db"
    init_db(db_path)

    u1 = create_user(db_path, "User One", "one@example.com", hash_password("Password123"))
    u2 = create_user(db_path, "User Two", "two@example.com", hash_password("Password123"))
    assert get_user_by_email(db_path, "one@example.com")["id"] == u1

    res_id = save_resume(
        db_path, u1, "cv.pdf", "uuid_cv.pdf", "/tmp/cv.pdf", "/tmp/cv.txt", 1, 120, {}
    )
    jd_id = save_job_description(db_path, u1, "Python Dev", "Acme", "Python Flask SQL developer needed.")
    analysis = analyze_resume_against_jd(
        resume_text="Skills: Python, Flask, SQLite, Pandas. Projects: Built NLP matcher with 90% accuracy.",
        job_description="Hiring Python Flask developer with Scikit-learn, SQLite, and Docker skills.",
        resume_filename="cv.pdf",
        resume_page_count=1,
        job_title="Python Dev",
        company_name="Acme",
    )
    aid = save_analysis(db_path, u1, res_id, jd_id, analysis)

    assert get_analysis_for_user(db_path, aid, u1) is not None
    assert get_analysis_for_user(db_path, aid, u2) is None
    assert len(list_analyses_for_user(db_path, u1)) == 1
    assert len(list_analyses_for_user(db_path, u2)) == 0

    assert delete_analysis_for_user(db_path, aid, u2) is None
    assert delete_analysis_for_user(db_path, aid, u1) == []
    assert get_analysis_for_user(db_path, aid, u1) is None

    delete_user_account(db_path, u1)
    assert get_user_by_email(db_path, "one@example.com") is None
