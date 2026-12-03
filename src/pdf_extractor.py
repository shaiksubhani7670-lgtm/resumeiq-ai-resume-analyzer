"""PDF validation, text cleaning, and resume section extraction using PyMuPDF."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, BinaryIO

import pymupdf

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4}")

SECTION_HEADINGS: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "professional summary", "profile", "objective", "career objective", "about me"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tech stack"),
    "experience": ("experience", "work experience", "employment", "work history", "internships", "internship"),
    "projects": ("projects", "academic projects", "personal projects", "key projects"),
    "education": ("education", "academic background", "qualifications", "degrees"),
    "certifications": ("certifications", "certificates", "licenses", "achievements & certifications"),
}


@dataclass
class ExtractedPDF:
    """Container for extracted PDF text, metadata, and recognized resume sections."""

    text: str
    page_count: int
    word_count: int
    sections: dict[str, Any] = field(default_factory=dict)


def _clean_extracted_text(pages_text: list[str]) -> str:
    """Normalize whitespace, strip null bytes, and remove repeated page headers/footers."""
    # Detect lines repeated across >= 2 pages (common headers/footers)
    line_page_counts: dict[str, int] = {}
    if len(pages_text) > 1:
        for page_raw in pages_text:
            unique_lines = {
                re.sub(r"\s+", " ", ln).strip()
                for ln in page_raw.splitlines()
                if ln.strip()
            }
            for ln in unique_lines:
                if len(ln) <= 80:
                    line_page_counts[ln] = line_page_counts.get(ln, 0) + 1
    repeated_lines = {ln for ln, count in line_page_counts.items() if count >= max(2, len(pages_text))}

    cleaned_lines: list[str] = []
    previous_blank = False
    for page_raw in pages_text:
        norm = page_raw.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
        for raw_line in norm.split("\n"):
            line = re.sub(r"[ \t]+", " ", raw_line).strip()
            if line in repeated_lines:
                continue
            if not line:
                if not previous_blank and cleaned_lines:
                    cleaned_lines.append("")
                previous_blank = True
            else:
                cleaned_lines.append(line)
                previous_blank = False
    return "\n".join(cleaned_lines).strip()


def _match_heading(line: str) -> str | None:
    """Identify if a line is a standard resume section heading."""
    cleaned = re.sub(r"[:|\-–—•]+$", "", line.strip()).strip().lower()
    if len(cleaned) > 42 or len(cleaned.split()) > 5:
        return None
    for key, aliases in SECTION_HEADINGS.items():
        if cleaned in aliases:
            return key
    return None


def extract_resume_sections(text: str) -> dict[str, Any]:
    """Extract identifiable contact metadata and structured sections without fabricating fields."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)

    # Identify candidate name from first few lines if not a heading/contact/URL
    candidate_name = None
    for line in lines[:4]:
        if _match_heading(line):
            continue
        if "@" in line or "http" in line.lower() or "github" in line.lower() or "linkedin" in line.lower():
            continue
        if sum(ch.isdigit() for ch in line) > 3:
            continue
        words = line.replace("|", " ").split()
        if 1 <= len(words) <= 5 and all(len(w) >= 2 for w in words[:2]):
            candidate_name = line.split("|")[0].strip()
            break

    section_buckets: dict[str, list[str]] = {k: [] for k in SECTION_HEADINGS}
    current_section: str | None = None

    for line in lines:
        heading = _match_heading(line)
        if heading:
            current_section = heading
            continue
        if current_section:
            section_buckets[current_section].append(line)

    formatted_sections = {
        key: "\n".join(val).strip() if val else ""
        for key, val in section_buckets.items()
    }

    return {
        "candidate_name": candidate_name,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "summary": formatted_sections["summary"],
        "skills_section": formatted_sections["skills"],
        "experience": formatted_sections["experience"],
        "projects": formatted_sections["projects"],
        "education": formatted_sections["education"],
        "certifications": formatted_sections["certifications"],
    }


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> ExtractedPDF:
    """Validate and extract text + sections from raw PDF bytes using PyMuPDF."""
    if not pdf_bytes or not pdf_bytes.lstrip().startswith(b"%PDF"):
        raise ValueError("Uploaded file is not a valid PDF document.")

    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Unable to read corrupted or malformed PDF: {exc}") from exc

    try:
        if doc.needs_pass:
            raise ValueError(
                "This PDF is password-protected. Please upload an unlocked PDF document."
            )

        page_count = doc.page_count
        if page_count == 0:
            raise ValueError("The uploaded PDF contains zero pages.")

        pages_text = [page.get_text("text") for page in doc]
    finally:
        doc.close()

    cleaned_text = _clean_extracted_text(pages_text)
    if not cleaned_text or len(cleaned_text.split()) < 10:
        raise ValueError(
            "Text could not be extracted from this PDF. It appears to be empty or a scanned "
            "image-only PDF (OCR is not performed). Please upload a text-based PDF."
        )

    sections = extract_resume_sections(cleaned_text)
    return ExtractedPDF(
        text=cleaned_text,
        page_count=page_count,
        word_count=len(cleaned_text.split()),
        sections=sections,
    )


def extract_text_from_pdf_path(file_path: Path) -> ExtractedPDF:
    """Read a PDF file from disk and extract its text and sections."""
    return extract_text_from_pdf_bytes(file_path.read_bytes())


def extract_text_from_stream(stream: BinaryIO) -> ExtractedPDF:
    """Read a binary stream and extract its PDF text and sections."""
    return extract_text_from_pdf_bytes(stream.read())
