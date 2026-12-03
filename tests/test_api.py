"""Integration tests for authentication, CSRF, user isolation, upload, and reports."""

import io
import re
from pathlib import Path

import pymupdf
import pytest

from app import create_app


@pytest.fixture()
def app_instance(tmp_path: Path):
    return create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": tmp_path / "api_test.db",
            "UPLOAD_FOLDER": tmp_path / "private_uploads",
            "REPORT_FOLDER": tmp_path / "private_reports",
        }
    )


def _extract_csrf(html: str) -> str:
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert m, "CSRF token not found in HTML"
    return m.group(1)


def _signup_and_login(client, name: str, email: str, password: str = "StrongPass123"):
    page = client.get("/signup")
    token = _extract_csrf(page.get_data(as_text=True))
    res = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "full_name": name,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "/workspace" in res.headers["Location"]
    ws = client.get("/workspace")
    return _extract_csrf(ws.get_data(as_text=True))


def _build_pdf_stream() -> io.BytesIO:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (48, 60),
        "Aarav Kumar\naarav@example.com\nSummary\nPython and Flask developer with Pandas, NumPy, Scikit-learn, SQLite, and Git.\n"
        "Projects\nImplemented document screening API improving review speed by 40%.\n"
        "Education\nB.Tech Computer Science 2027",
        fontsize=11,
    )
    buf = io.BytesIO(doc.tobytes())
    doc.close()
    buf.seek(0)
    return buf


def test_public_landing_has_no_tech_stack_and_protects_routes(app_instance):
    client = app_instance.test_client()
    landing = client.get("/")
    assert landing.status_code == 200
    body = landing.get_data(as_text=True)
    assert "Everything you need to" in body
    for tech_word in ("Flask", "PyMuPDF", "Scikit-learn", "SQLite", "Pandas"):
        assert tech_word not in body

    for protected in ("/workspace", "/analyze", "/results", "/history", "/skills", "/reports", "/profile", "/settings"):
        resp = client.get(protected, follow_redirects=False)
        assert resp.status_code == 302
        assert "/signin" in resp.headers["Location"]

    assert client.get("/api/history").status_code == 401


def test_auth_validation_signin_logout(app_instance):
    client = app_instance.test_client()
    csrf = _extract_csrf(client.get("/signup").get_data(as_text=True))

    # Reject invalid email & short password
    bad_email = client.post(
        "/signup",
        data={"csrf_token": csrf, "full_name": "Test User", "email": "not-an-email", "password": "Password123", "confirm_password": "Password123"},
    )
    assert bad_email.status_code == 400

    short_pw = client.post(
        "/signup",
        data={"csrf_token": csrf, "full_name": "Test User", "email": "user@example.com", "password": "123", "confirm_password": "123"},
    )
    assert short_pw.status_code == 400

    # Valid signup
    csrf = _signup_and_login(client, "Alice Verma", "alice@example.com")

    # Logout and verify protected route blocked
    out = client.post("/logout", data={"csrf_token": csrf}, follow_redirects=False)
    assert out.status_code == 302
    assert client.get("/workspace", follow_redirects=False).status_code == 302

    # Duplicate email rejected
    csrf2 = _extract_csrf(client.get("/signup").get_data(as_text=True))
    dup = client.post(
        "/signup",
        data={"csrf_token": csrf2, "full_name": "Alice 2", "email": "alice@example.com", "password": "Password123", "confirm_password": "Password123"},
    )
    assert dup.status_code == 400

    # Wrong password rejected
    signin_csrf = _extract_csrf(client.get("/signin").get_data(as_text=True))
    wrong = client.post(
        "/signin",
        data={"csrf_token": signin_csrf, "email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert wrong.status_code == 401

    # Valid signin succeeds
    ok = client.post(
        "/signin",
        data={"csrf_token": signin_csrf, "email": "alice@example.com", "password": "StrongPass123"},
        follow_redirects=False,
    )
    assert ok.status_code == 302


def test_end_to_end_analysis_reports_and_cross_user_isolation(app_instance):
    c1 = app_instance.test_client()
    c2 = app_instance.test_client()

    csrf1 = _signup_and_login(c1, "User One", "u1@example.com")
    csrf2 = _signup_and_login(c2, "User Two", "u2@example.com")

    # Reject non-PDF upload
    bad = c1.post(
        "/api/analyze",
        headers={"X-CSRF-Token": csrf1},
        data={
            "resume": (io.BytesIO(b"hello"), "resume.txt"),
            "job_description": "Seeking Python Flask developer with SQLite and Docker skills for backend APIs.",
        },
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400

    # Valid upload & analysis for User 1
    res = c1.post(
        "/api/analyze",
        headers={"X-CSRF-Token": csrf1},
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
    aid = analysis["id"]

    # User 1 can view results & download PDF report
    assert c1.get(f"/results/{aid}").status_code == 200
    pdf_rep = c1.get(f"/api/analyses/{aid}/report?format=pdf")
    assert pdf_rep.status_code == 200
    assert pdf_rep.data.startswith(b"%PDF")

    # User 2 CANNOT access User 1's analysis, results page, report, or delete it
    assert c2.get(f"/api/analyses/{aid}").status_code == 404
    assert c2.get(f"/results/{aid}").status_code == 404
    assert c2.get(f"/api/analyses/{aid}/report?format=pdf").status_code == 404
    assert c2.delete(f"/api/analyses/{aid}", headers={"X-CSRF-Token": csrf2}).status_code == 404

    # User 1 can delete their own analysis
    assert c1.delete(f"/api/analyses/{aid}", headers={"X-CSRF-Token": csrf1}).status_code == 200
    assert len(c1.get("/api/history").get_json()["analyses"]) == 0
