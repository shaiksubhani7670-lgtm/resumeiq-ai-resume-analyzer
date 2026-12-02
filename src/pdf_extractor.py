"""PDF validation and text extraction using PyMuPDF."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pymupdf


@dataclass
class ExtractedPDF:
    """Container for extracted PDF text and document metadata."""

    text: str
    page_count: int
    word_count: int


def _clean_extracted_text(raw_text: str) -> str:
    """Normalize whitespace and non-printing characters while preserving structure."""
    text = raw_text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned_lines: list[str] = []
    previous_blank = False
    for line in lines:
        if not line:
            if not previous_blank:
                cleaned_lines.append("")
            previous_blank = True
        else:
            cleaned_lines.append(line)
            previous_blank = False
    return "\n".join(cleaned_lines).strip()


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> ExtractedPDF:
    """Extract and clean text from raw PDF bytes using PyMuPDF."""
    if not pdf_bytes or not pdf_bytes.lstrip().startswith(b"%PDF"):
        raise ValueError("Uploaded file is not a valid PDF document.")

    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Unable to open PDF document: {exc}") from exc

    try:
        if doc.needs_pass:
            raise ValueError("Password-protected PDFs are not supported. Please upload an unlocked PDF.")

        page_count = doc.page_count
        if page_count == 0:
            raise ValueError("The uploaded PDF contains zero pages.")

        pages_text = [page.get_text("text") for page in doc]
    finally:
        doc.close()

    cleaned_text = _clean_extracted_text("\n\n".join(pages_text))
    if not cleaned_text or len(cleaned_text.split()) < 10:
        raise ValueError(
            "Could not extract readable text from this PDF. "
            "It may be a scanned image-only PDF without selectable text."
        )

    return ExtractedPDF(
        text=cleaned_text,
        page_count=page_count,
        word_count=len(cleaned_text.split()),
    )


def extract_text_from_pdf_path(file_path: Path) -> ExtractedPDF:
    """Read a PDF file from disk and extract its text."""
    return extract_text_from_pdf_bytes(file_path.read_bytes())


def extract_text_from_stream(stream: BinaryIO) -> ExtractedPDF:
    """Read a binary stream and extract its PDF text."""
    return extract_text_from_pdf_bytes(stream.read())
