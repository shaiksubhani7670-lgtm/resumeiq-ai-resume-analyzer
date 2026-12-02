"""Flask API route tests for AI Resume Analyzer."""

import io
from pathlib import Path

import pymupdf
import pytest

from app import create_app


@pytest.fixture()
def client(tmp_path: Path):
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": tmp_path / "api_test.db",
            "UPLOAD_FOLDER": tmp_path / "uploads",
        }
    )
    with app.test_client() as test_client:
        yield test_client


def _build_pdf_stream() -> io.BytesIO:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (48, 60),
        "Summary\nPython and Flask developer with Pandas, NumPy, Scikit-learn, SQLite, and Git.\n"
        "Projects\nImplemented TF-IDF resume screening API improving review speed by 40%.",
        fontsize=11,
    )
    buf = io.BytesIO(doc.tobytes())
    doc.close()
    buf.seek(0)
    return buf


def test_health_and_taxonomy_routes(client):
    res = client.get("/")
    assert res.status_code == 200

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    tax = client.get("/api/taxonomy")
    assert tax.status_code == 200
    assert "Programming Languages" in tax.get_json()["categories"]


def test_upload_analyze_history_and_reports(client):
    # Reject invalid file extension
    bad = client.post(
        "/api/analyze",
        data={
            "resume": (io.BytesIO(b"hello"), "resume.txt"),
            "job_description": "Seeking Python Flask developer with SQLite and Docker skills for backend APIs.",
        },
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400

    # Valid upload + analysis
    res = client.post(
        "/api/analyze",
        data={
            "resume": (_build_pdf_stream(), "my_resume.pdf"),
            "job_title": "Backend Engineer",
            "company_name": "CloudBase",
            "job_description": "Seeking Python Flask developer with Scikit-learn, SQLite, Docker, and Git.",
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 201
    analysis = res.get_json()["analysis"]
    analysis_id = analysis["id"]
    assert analysis["resume_filename"] == "my_resume.pdf"
    assert analysis["overall_score"] > 0

    # History contains saved analysis
    hist = client.get("/api/history")
    assert hist.status_code == 200
    assert len(hist.get_json()["analyses"]) == 1

    # PDF and Markdown report downloads
    pdf_rep = client.get(f"/api/analyses/{analysis_id}/report?format=pdf")
    assert pdf_rep.status_code == 200
    assert pdf_rep.data.startswith(b"%PDF")

    md_rep = client.get(f"/api/analyses/{analysis_id}/report?format=md")
    assert md_rep.status_code == 200
    assert b"Backend Engineer" in md_rep.data

    # Delete analysis
    deleted = client.delete(f"/api/analyses/{analysis_id}")
    assert deleted.status_code == 200
    assert len(client.get("/api/history").get_json()["analyses"]) == 0


def test_sample_analysis_flow(client):
    sample_meta = client.get("/api/sample-data")
    assert sample_meta.status_code == 200
    jd = sample_meta.get_json()["job_description"]

    res = client.post(
        "/api/analyze",
        data={
            "use_sample": "true",
            "job_title": "AI / ML Engineer",
            "company_name": "NovaTech Labs",
            "job_description": jd,
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 201
    data = res.get_json()["analysis"]
    assert data["resume_filename"] == "sample_resume.pdf"
    assert len(data["matching_skills"]) >= 5
