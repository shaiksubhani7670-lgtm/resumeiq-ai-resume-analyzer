"""Downloadable PDF and Markdown report generators."""

import textwrap
from typing import Any

import pymupdf


def generate_markdown_report(analysis: dict[str, Any]) -> str:
    """Format an analysis record into a clean Markdown report."""
    matching = ", ".join(s["name"] for s in analysis.get("matching_skills", [])) or "None detected"
    missing = ", ".join(s["name"] for s in analysis.get("missing_skills", [])) or "None"
    additional = ", ".join(s["name"] for s in analysis.get("additional_skills", [])) or "None detected"

    lines = [
        f"# RESUMEIQ Analysis Report — {analysis['job_title']}",
        "",
        f"- **Resume File:** {analysis['resume_filename']} ({analysis['resume_page_count']} page(s), {analysis['resume_word_count']} words)",
        f"- **Target Company:** {analysis.get('company_name') or 'Not specified'}",
        f"- **Analyzed At:** {analysis.get('created_at', 'N/A')}",
        "",
        "## Match Summary",
        f"- **Overall Match Score:** {analysis['overall_score']}%",
        f"- **Formula:** {analysis.get('score_formula', '45% Skill Coverage + 30% Keyword Coverage + 25% Text Similarity')}",
        f"- **Skill Coverage:** {analysis.get('skill_coverage', analysis.get('skill_match_rate', 0))}%",
        f"- **Keyword Coverage:** {analysis.get('keyword_coverage', 0)}%",
        f"- **Text Similarity:** {analysis.get('text_similarity', analysis.get('tfidf_similarity', 0))}%",
        "",
        "## Skills Breakdown",
        f"- **Matching Skills ({len(analysis.get('matching_skills', []))}):** {matching}",
        f"- **Missing Skills ({len(analysis.get('missing_skills', []))}):** {missing}",
        f"- **Additional Skills ({len(analysis.get('additional_skills', []))}):** {additional}",
        "",
        "## Improvement Recommendations",
    ]

    for idx, item in enumerate(analysis.get("suggestions", []), start=1):
        lines.append(f"{idx}. **[{item['priority']}] {item['title']}** — {item['detail']}")

    lines.extend(
        [
            "",
            "---",
            "*Note: This score reflects automated text, skill, and keyword alignment. It is not an official ATS score and does not guarantee interview selection.*",
        ]
    )
    return "\n".join(lines) + "\n"


def generate_pdf_report(analysis: dict[str, Any]) -> bytes:
    """Render an analysis record into a formatted PDF report using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    y = 48.0
    margin_x = 46.0
    max_width = 503.0

    def ensure_space(needed: float = 40.0) -> None:
        nonlocal page, y
        if y + needed > 790:
            page = doc.new_page(width=595, height=842)
            y = 48.0

    def draw_heading(text: str, size: float = 13.0, color: tuple[float, float, float] = (0.07, 0.07, 0.07)) -> None:
        nonlocal y
        ensure_space(size + 16)
        page.insert_text((margin_x, y), text, fontsize=size, fontname="helv", color=color)
        y += size + 8

    def draw_wrapped(text: str, size: float = 10.0, color: tuple[float, float, float] = (0.2, 0.22, 0.26), indent: float = 0.0) -> None:
        nonlocal y
        chars_per_line = max(40, int((max_width - indent) / (size * 0.52)))
        for paragraph in text.split("\n"):
            wrapped = textwrap.wrap(paragraph, width=chars_per_line) or [""]
            for line in wrapped:
                ensure_space(size + 6)
                page.insert_text((margin_x + indent, y), line, fontsize=size, fontname="helv", color=color)
                y += size + 4

    # Header banner in Void & Ember tones
    page.draw_rect(pymupdf.Rect(0, 0, 595, 86), color=None, fill=(0.02, 0.02, 0.02))
    page.insert_text((margin_x, 36), "RESUMEIQ — Resume Match Report", fontsize=17, fontname="helv", color=(1.0, 0.88, 0.88))
    subtitle = f"Role: {analysis['job_title']}"
    if analysis.get("company_name"):
        subtitle += f" | Company: {analysis['company_name']}"
    page.insert_text((margin_x, 58), subtitle, fontsize=10.5, fontname="helv", color=(1.0, 0.27, 0.0))
    y = 112.0

    draw_heading("1. Overview & Match Breakdown")
    draw_wrapped(
        f"Resume File: {analysis['resume_filename']} ({analysis['resume_page_count']} pages, {analysis['resume_word_count']} words)\n"
        f"Overall Match Score: {analysis['overall_score']}%\n"
        f"Skill Coverage: {analysis.get('skill_coverage', analysis.get('skill_match_rate', 0))}%\n"
        f"Keyword Coverage: {analysis.get('keyword_coverage', 0)}%\n"
        f"Text Similarity: {analysis.get('text_similarity', analysis.get('tfidf_similarity', 0))}%\n"
        f"Calculation: {analysis.get('score_formula', '45% Skill Coverage + 30% Keyword Coverage + 25% Text Similarity')}"
    )
    y += 10

    draw_heading("2. Skills Comparison")
    matching = ", ".join(s["name"] for s in analysis.get("matching_skills", [])) or "None detected"
    missing = ", ".join(s["name"] for s in analysis.get("missing_skills", [])) or "None"
    additional = ", ".join(s["name"] for s in analysis.get("additional_skills", [])) or "None detected"
    draw_wrapped(f"Matching Skills ({len(analysis.get('matching_skills', []))}): {matching}", indent=6)
    y += 4
    draw_wrapped(f"Missing Skills ({len(analysis.get('missing_skills', []))}): {missing}", indent=6)
    y += 4
    draw_wrapped(f"Additional Resume Skills ({len(analysis.get('additional_skills', []))}): {additional}", indent=6)
    y += 10

    draw_heading("3. Keyword Analysis")
    matched_kw = ", ".join(analysis.get("matched_keywords", [])) or "None"
    missing_kw = ", ".join(analysis.get("missing_keywords", [])) or "None"
    draw_wrapped(f"Matched Keywords: {matched_kw}", indent=6)
    y += 4
    draw_wrapped(f"Missing Keywords: {missing_kw}", indent=6)
    y += 10

    draw_heading("4. Prioritized Improvement Recommendations")
    for idx, item in enumerate(analysis.get("suggestions", []), start=1):
        draw_wrapped(f"{idx}. [{item['priority']}] {item['title']}", size=10.5, color=(0.07, 0.07, 0.07), indent=4)
        draw_wrapped(item["detail"], size=9.5, indent=14)
        y += 4

    y += 8
    draw_wrapped(
        "Disclaimer: This report reflects automated text, skill, and keyword alignment. "
        "It is not an official ATS score and does not guarantee recruitment selection.",
        size=8.5,
        color=(0.45, 0.45, 0.5),
    )

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
