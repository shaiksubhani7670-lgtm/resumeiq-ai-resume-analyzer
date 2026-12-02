"""Downloadable PDF and Markdown report generators."""

import textwrap
from typing import Any

import pymupdf


def generate_markdown_report(analysis: dict[str, Any]) -> str:
    """Format an analysis record into a clean Markdown report."""
    matching = ", ".join(s["name"] for s in analysis["matching_skills"]) or "None detected"
    missing = ", ".join(s["name"] for s in analysis["missing_skills"]) or "None"
    extracted = ", ".join(s["name"] for s in analysis["resume_skills"]) or "None detected"

    lines = [
        f"# Resume Analysis Report — {analysis['job_title']}",
        "",
        f"- **Resume File:** {analysis['resume_filename']} ({analysis['resume_page_count']} page(s), {analysis['resume_word_count']} words)",
        f"- **Target Company:** {analysis.get('company_name') or 'Not specified'}",
        f"- **Analyzed At:** {analysis.get('created_at', 'N/A')}",
        "",
        "## Match Summary",
        f"- **Overall Match Score:** {analysis['overall_score']}%",
        f"- **Skill Match Rate:** {analysis['skill_match_rate']}%",
        f"- **TF-IDF Cosine Similarity:** {analysis['tfidf_similarity']}%",
        "",
        "## Skills Breakdown",
        f"- **Matching Skills ({len(analysis['matching_skills'])}):** {matching}",
        f"- **Missing Required Skills ({len(analysis['missing_skills'])}):** {missing}",
        f"- **All Extracted Resume Skills ({len(analysis['resume_skills'])}):** {extracted}",
        "",
        "## Actionable Suggestions",
    ]

    for idx, item in enumerate(analysis["suggestions"], start=1):
        lines.append(f"{idx}. **[{item['priority']}] {item['title']}** — {item['detail']}")

    return "\n".join(lines) + "\n"


def generate_pdf_report(analysis: dict[str, Any]) -> bytes:
    """Render an analysis record into a clean multi-section PDF report using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)  # A4 portrait
    y = 48.0
    margin_x = 46.0
    max_width = 503.0

    def ensure_space(needed: float = 40.0) -> None:
        nonlocal page, y
        if y + needed > 790:
            page = doc.new_page(width=595, height=842)
            y = 48.0

    def draw_heading(text: str, size: float = 14.0, color: tuple[float, float, float] = (0.12, 0.16, 0.25)) -> None:
        nonlocal y
        ensure_space(size + 16)
        page.insert_text((margin_x, y), text, fontsize=size, fontname="helv", color=color)
        y += size + 8

    def draw_wrapped(text: str, size: float = 10.0, color: tuple[float, float, float] = (0.2, 0.24, 0.32), indent: float = 0.0) -> None:
        nonlocal y
        chars_per_line = max(40, int((max_width - indent) / (size * 0.52)))
        for paragraph in text.split("\n"):
            wrapped = textwrap.wrap(paragraph, width=chars_per_line) or [""]
            for line in wrapped:
                ensure_space(size + 6)
                page.insert_text((margin_x + indent, y), line, fontsize=size, fontname="helv", color=color)
                y += size + 4

    # Header banner
    page.draw_rect(pymupdf.Rect(0, 0, 595, 84), color=None, fill=(0.09, 0.13, 0.24))
    page.insert_text((margin_x, 36), "AI Resume Analyzer — Match Report", fontsize=18, fontname="helv", color=(1, 1, 1))
    subtitle = f"Role: {analysis['job_title']}"
    if analysis.get("company_name"):
        subtitle += f" | Company: {analysis['company_name']}"
    page.insert_text((margin_x, 58), subtitle, fontsize=10.5, fontname="helv", color=(0.78, 0.84, 0.96))
    y = 110.0

    draw_heading("1. Overview & Match Scores", size=13)
    draw_wrapped(
        f"Resume File: {analysis['resume_filename']} ({analysis['resume_page_count']} pages, {analysis['resume_word_count']} words)\n"
        f"Overall Match Score: {analysis['overall_score']}%\n"
        f"Skill Match Rate: {analysis['skill_match_rate']}%\n"
        f"TF-IDF Cosine Similarity: {analysis['tfidf_similarity']}%"
    )
    y += 10

    draw_heading("2. Skills Comparison", size=13)
    matching = ", ".join(s["name"] for s in analysis["matching_skills"]) or "None detected"
    missing = ", ".join(s["name"] for s in analysis["missing_skills"]) or "None"
    extracted = ", ".join(s["name"] for s in analysis["resume_skills"]) or "None detected"
    draw_wrapped(f"Matching Skills ({len(analysis['matching_skills'])}): {matching}", indent=6)
    y += 4
    draw_wrapped(f"Missing Skills ({len(analysis['missing_skills'])}): {missing}", indent=6)
    y += 4
    draw_wrapped(f"Extracted Resume Skills ({len(analysis['resume_skills'])}): {extracted}", indent=6)
    y += 10

    draw_heading("3. Category Coverage", size=13)
    for row in analysis.get("category_breakdown", []):
        draw_wrapped(
            f"- {row['category']}: {row['matched_count']}/{row['jd_count']} JD skills matched "
            f"({row['coverage_pct']}%), {row['resume_count']} in resume",
            indent=6,
        )
    y += 10

    draw_heading("4. Actionable Improvement Suggestions", size=13)
    for idx, item in enumerate(analysis.get("suggestions", []), start=1):
        draw_wrapped(f"{idx}. [{item['priority']}] {item['title']}", size=10.5, color=(0.09, 0.13, 0.24), indent=4)
        draw_wrapped(item["detail"], size=9.5, indent=14)
        y += 4

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
