"""Unit tests for PDF extraction, section recognition, skill matching, and NLP scoring."""

from pathlib import Path

import pymupdf
import pytest

from src.analyzer import analyze_job_description, analyze_resume_against_jd
from src.pdf_extractor import extract_text_from_pdf_bytes
from src.skill_extractor import extract_skills


def _make_pdf_bytes(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for page_text in pages:
        page = doc.new_page()
        page.insert_text((48, 60), page_text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def test_skill_extraction_boundary_and_aliases():
    text = "Built REST APIs in Python, Flask, and sklearn. Used postgres, k8s, and C++."
    skills = {item["name"] for item in extract_skills(text)}
    assert {"Python", "Flask", "Scikit-learn", "PostgreSQL", "Kubernetes", "C++", "REST APIs"}.issubset(skills)
    assert "R" not in skills
    assert "C" not in skills


def test_pdf_extraction_rejects_invalid_corrupted_and_empty_pdfs():
    with pytest.raises(ValueError, match="not a valid PDF"):
        extract_text_from_pdf_bytes(b"not-a-pdf-file")

    with pytest.raises(ValueError, match="corrupted"):
        extract_text_from_pdf_bytes(b"%PDF-1.7\ncorrupted-binary-payload")

    blank_doc = pymupdf.open()
    blank_doc.new_page()
    blank_bytes = blank_doc.tobytes()
    blank_doc.close()
    with pytest.raises(ValueError, match="scanned image-only"):
        extract_text_from_pdf_bytes(blank_bytes)


def test_multipage_pdf_and_section_extraction():
    pdf_bytes = _make_pdf_bytes(
        [
            "Riya Sharma\nriya.sharma@example.com | +91 98765 43210\n"
            "Summary\nBackend engineer building scalable Python services.\n"
            "Skills\nPython, Flask, SQL, Docker",
            "Projects\nResume Matcher — Built TF-IDF search engine across 500 documents.\n"
            "Education\nB.Tech Computer Science, 2027\n"
            "Certifications\nAWS Cloud Practitioner",
        ]
    )
    extracted = extract_text_from_pdf_bytes(pdf_bytes)
    assert extracted.page_count == 2
    assert extracted.sections["candidate_name"] == "Riya Sharma"
    assert extracted.sections["email"] == "riya.sharma@example.com"
    assert "Flask" in extracted.sections["skills_section"]
    assert "Resume Matcher" in extracted.sections["projects"]
    assert "B.Tech" in extracted.sections["education"]
    assert "AWS Cloud Practitioner" in extracted.sections["certifications"]


def test_jd_analysis_and_matching_calculations():
    jd_text = (
        "Required: B.Tech in Computer Science with 1+ years experience in Python, Flask, SQL, and Scikit-learn.\n"
        "Preferred Skills: Docker and AWS."
    )
    jd_info = analyze_job_description(jd_text)
    assert any(s["name"] == "Python" for s in jd_info["required_skills"])
    assert any(s["name"] == "Docker" for s in jd_info["preferred_skills"])
    assert jd_info["experience_requirements"]

    resume_text = (
        "Summary: Python developer skilled in Flask, Pandas, Git, and Scikit-learn.\n"
        "Projects: Built an NLP classifier achieving 88% accuracy."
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
    additional = {s["name"] for s in result["additional_skills"]}
    assert {"Python", "Flask", "Scikit-learn"}.issubset(matching)
    assert {"SQL", "Docker", "AWS"}.issubset(missing)
    assert {"Pandas", "Git"}.issubset(additional)
    assert 0 < result["text_similarity"] < 100
    assert 0 < result["skill_coverage"] < 100
    assert 0 < result["overall_score"] < 100
    assert any("only if you have relevant knowledge" in s["detail"] for s in result["suggestions"])


def test_sample_resume_exists_and_parses():
    sample_pdf = Path(__file__).resolve().parent.parent / "samples" / "sample_resume.pdf"
    assert sample_pdf.exists()
    extracted = extract_text_from_pdf_bytes(sample_pdf.read_bytes())
    assert extracted.page_count >= 1
    assert "ARJUN MEHTA" in extracted.text
