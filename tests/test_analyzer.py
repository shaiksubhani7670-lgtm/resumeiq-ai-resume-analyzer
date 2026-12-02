"""Unit tests for NLP similarity, skill extraction, and PDF parsing."""

from pathlib import Path

import pymupdf
import pytest

from src.analyzer import analyze_resume_against_jd
from src.pdf_extractor import extract_text_from_pdf_bytes
from src.skill_extractor import extract_skills


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((48, 60), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def test_skill_extraction_boundary_and_aliases():
    text = "Built REST APIs in Python, Flask, and sklearn. Used postgres, k8s, and C++."
    skills = {item["name"] for item in extract_skills(text)}
    assert {"Python", "Flask", "Scikit-learn", "PostgreSQL", "Kubernetes", "C++", "REST APIs"}.issubset(skills)
    # Ensure 'R' or 'C' do not false-match inside unrelated words
    assert "R" not in skills
    assert "C" not in skills


def test_pdf_extraction_rejects_invalid_and_empty_pdfs():
    with pytest.raises(ValueError, match="not a valid PDF"):
        extract_text_from_pdf_bytes(b"not-a-pdf-file")

    blank_doc = pymupdf.open()
    blank_doc.new_page()
    blank_bytes = blank_doc.tobytes()
    blank_doc.close()
    with pytest.raises(ValueError, match="scanned image-only"):
        extract_text_from_pdf_bytes(blank_bytes)


def test_pdf_extraction_reads_valid_pdf():
    sample_bytes = _make_pdf_bytes(
        "Summary\nPython developer skilled in Flask, SQLite, Pandas, and Scikit-learn machine learning projects."
    )
    extracted = extract_text_from_pdf_bytes(sample_bytes)
    assert extracted.page_count == 1
    assert extracted.word_count >= 10
    assert "Flask" in extracted.text


def test_analyzer_computes_real_similarity_and_missing_skills():
    resume_text = (
        "Summary: B.Tech CSE student skilled in Python, Flask, SQLite, Pandas, NumPy, and Git.\n"
        "Projects: Built a machine learning app with Scikit-learn achieving 88% accuracy."
    )
    jd_text = (
        "Looking for a Backend & ML Engineer with Python, Flask, Scikit-learn, Docker, "
        "AWS, and PostgreSQL experience for building REST APIs."
    )
    result = analyze_resume_against_jd(
        resume_text=resume_text,
        job_description=jd_text,
        resume_filename="test.pdf",
        resume_page_count=1,
        job_title="ML Engineer",
        company_name="Acme",
    )

    matching = {s["name"] for s in result["matching_skills"]}
    missing = {s["name"] for s in result["missing_skills"]}
    assert {"Python", "Flask", "Scikit-learn"}.issubset(matching)
    assert {"Docker", "AWS", "PostgreSQL"}.issubset(missing)
    assert 0 < result["tfidf_similarity"] < 100
    assert 0 < result["overall_score"] < 100
    assert len(result["suggestions"]) >= 1


def test_sample_resume_exists_and_parses():
    sample_pdf = Path(__file__).resolve().parent.parent / "samples" / "sample_resume.pdf"
    assert sample_pdf.exists()
    extracted = extract_text_from_pdf_bytes(sample_pdf.read_bytes())
    assert extracted.page_count >= 1
    assert "ARJUN MEHTA" in extracted.text
