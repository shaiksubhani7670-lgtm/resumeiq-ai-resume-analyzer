"""Job description analysis, TF-IDF matching, and evidence-based recommendation engine."""

import re
from typing import Any

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import Config
from src.pdf_extractor import extract_resume_sections
from src.skill_extractor import extract_skills

PREFERRED_MARKERS = re.compile(
    r"(?:preferred\s+skills|preferred\s+qualifications|nice\s+to\s+have|bonus\s+skills|good\s+to\s+have)",
    re.IGNORECASE,
)
EXP_REQ_RE = re.compile(
    r"\b(?:\d+\+?\s*(?:to\s*\d+\s*)?years?(?:\s+of)?\s+experience|entry[- ]level|fresher|intern(?:ship)?|0[-–]\d+\s*years?)\b",
    re.IGNORECASE,
)
QUAL_RE = re.compile(
    r"\b(?:b\.?tech|b\.?e\.?|bachelor'?s|master'?s|m\.?tech|computer science|engineering|degree)\b",
    re.IGNORECASE,
)

ACTION_VERBS: tuple[str, ...] = (
    "developed", "built", "designed", "implemented", "engineered", "deployed",
    "optimized", "automated", "improved", "reduced", "increased", "analyzed",
    "trained", "evaluated", "architected", "collaborated", "led", "created",
)


def _preprocess_for_tfidf(text: str) -> str:
    """Normalize text for TF-IDF while retaining technical tokens."""
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", text)
    cleaned = re.sub(r"\S+@\S+", " ", cleaned)
    cleaned = re.sub(r"[^a-zA-Z0-9+#.\s-]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip().lower()


def analyze_job_description(jd_text: str) -> dict[str, Any]:
    """Extract required vs preferred skills, experience requirements, and qualifications from JD."""
    split_match = PREFERRED_MARKERS.search(jd_text)
    if split_match:
        required_part = jd_text[: split_match.start()]
        preferred_part = jd_text[split_match.start() :]
        required_skills = extract_skills(required_part)
        req_names = {s["name"] for s in required_skills}
        preferred_skills = [s for s in extract_skills(preferred_part) if s["name"] not in req_names]
    else:
        required_skills = extract_skills(jd_text)
        preferred_skills = []

    all_jd_skills = required_skills + [
        s for s in preferred_skills if s["name"] not in {r["name"] for r in required_skills}
    ]
    exp_matches = sorted({m.group(0).strip() for m in EXP_REQ_RE.finditer(jd_text)})
    qual_matches = sorted({m.group(0).strip() for m in QUAL_RE.finditer(jd_text)})

    return {
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "all_skills": all_jd_skills,
        "experience_requirements": exp_matches,
        "qualifications": qual_matches,
    }


def compute_tfidf_metrics(
    resume_text: str, jd_text: str, top_n: int = 12
) -> tuple[float, float, list[dict[str, Any]]]:
    """Compute TF-IDF cosine similarity and keyword coverage across top JD terms."""
    norm_resume = _preprocess_for_tfidf(resume_text)
    norm_jd = _preprocess_for_tfidf(jd_text)

    if not norm_resume or not norm_jd:
        return 0.0, 0.0, []

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.-]*\b",
        max_features=1500,
    )
    try:
        tfidf_matrix = vectorizer.fit_transform([norm_resume, norm_jd])
    except ValueError:
        return 0.0, 0.0, []

    similarity = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
    text_similarity = round(max(0.0, min(100.0, similarity * 100.0)), 1)

    feature_names = vectorizer.get_feature_names_out()
    df_weights = pd.DataFrame(
        {
            "term": feature_names,
            "resume_weight": tfidf_matrix[0].toarray().ravel(),
            "jd_weight": tfidf_matrix[1].toarray().ravel(),
        }
    )

    top_df = (
        df_weights[df_weights["jd_weight"] > 0]
        .sort_values(by=["jd_weight", "resume_weight"], ascending=[False, False])
        .head(top_n)
    )

    top_keywords = [
        {
            "term": row["term"],
            "jd_weight": round(float(row["jd_weight"]), 4),
            "resume_weight": round(float(row["resume_weight"]), 4),
            "present_in_resume": bool(row["resume_weight"] > 0),
        }
        for _, row in top_df.iterrows()
    ]

    if top_keywords:
        matched_kw_count = sum(1 for kw in top_keywords if kw["present_in_resume"])
        keyword_coverage = round((matched_kw_count / len(top_keywords)) * 100.0, 1)
    else:
        keyword_coverage = text_similarity

    return text_similarity, keyword_coverage, top_keywords


def _build_category_breakdown(
    resume_skills: list[dict[str, str]],
    jd_skills: list[dict[str, str]],
    matching_names: set[str],
) -> list[dict[str, Any]]:
    """Aggregate skill counts and match coverage across categories."""
    categories = sorted(
        {item["category"] for item in resume_skills}
        | {item["category"] for item in jd_skills}
    )
    breakdown: list[dict[str, Any]] = []
    for category in categories:
        res_count = sum(1 for s in resume_skills if s["category"] == category)
        jd_cat_skills = [s for s in jd_skills if s["category"] == category]
        jd_count = len(jd_cat_skills)
        matched_count = sum(1 for s in jd_cat_skills if s["name"] in matching_names)
        coverage = round((matched_count / jd_count) * 100.0, 1) if jd_count else 100.0
        breakdown.append(
            {
                "category": category,
                "resume_count": res_count,
                "jd_count": jd_count,
                "matched_count": matched_count,
                "coverage_pct": coverage,
            }
        )
    return breakdown


def _build_resume_strengths(
    resume_word_count: int,
    resume_page_count: int,
    matching_skills: list[dict[str, str]],
    additional_skills: list[dict[str, str]],
    sections: dict[str, Any],
) -> list[str]:
    """Identify positive evidence directly observed in the uploaded resume."""
    strengths: list[str] = []
    if matching_skills:
        top_names = ", ".join(s["name"] for s in matching_skills[:5])
        strengths.append(
            f"Direct overlap on {len(matching_skills)} job-aligned skill(s): {top_names}."
        )
    if 200 <= resume_word_count <= 950:
        strengths.append(
            f"Concise, readable length ({resume_word_count} words across {resume_page_count} page(s))."
        )
    present_sections = [
        label
        for key, label in (
            ("summary", "Summary"),
            ("skills_section", "Skills"),
            ("experience", "Experience"),
            ("projects", "Projects"),
            ("education", "Education"),
        )
        if sections.get(key)
    ]
    if len(present_sections) >= 3:
        strengths.append(f"Clear document structure with {', '.join(present_sections)} sections.")
    if additional_skills:
        extra_names = ", ".join(s["name"] for s in additional_skills[:4])
        strengths.append(
            f"Demonstrates {len(additional_skills)} complementary skill(s) beyond the core posting ({extra_names})."
        )
    if not strengths:
        strengths.append("Selectable text extracted cleanly across all pages of the uploaded PDF.")
    return strengths


def _generate_suggestions(
    resume_text: str,
    resume_word_count: int,
    text_similarity: float,
    missing_skills: list[dict[str, str]],
    top_keywords: list[dict[str, Any]],
    sections: dict[str, Any],
) -> list[dict[str, str]]:
    """Generate cautious, evidence-based recommendations grounded in actual extracted data."""
    suggestions: list[dict[str, str]] = []

    if missing_skills:
        first_skill = missing_skills[0]["name"]
        other_names = [s["name"] for s in missing_skills[1:6]]
        also_note = f" Other unmentioned requirements include {', '.join(other_names)}." if other_names else ""
        suggestions.append(
            {
                "priority": "High",
                "title": f"Verify coverage of {first_skill} and missing requirements",
                "detail": (
                    f"Your resume does not clearly mention {first_skill}, which appears in the job "
                    f"requirements. Add it only if you have relevant knowledge or experience.{also_note}"
                ),
            }
        )

    missing_terms = [kw["term"] for kw in top_keywords if not kw["present_in_resume"]][:5]
    if missing_terms:
        suggestions.append(
            {
                "priority": "High" if text_similarity < 40 else "Medium",
                "title": "Align terminology with key job-description phrases",
                "detail": (
                    f"Terms emphasized in the posting that were not found in your resume include: "
                    f"{', '.join(missing_terms)}. Where accurate, reflect these terms in your project "
                    "descriptions or skills list."
                ),
            }
        )

    missing_sec_labels = [
        label
        for key, label in (
            ("summary", "Summary"),
            ("skills_section", "Skills"),
            ("experience", "Experience"),
            ("projects", "Projects"),
            ("education", "Education"),
        )
        if not sections.get(key)
    ]
    if missing_sec_labels:
        suggestions.append(
            {
                "priority": "Medium",
                "title": "Clarify standard resume section headings",
                "detail": (
                    f"The following sections were not clearly recognized: {', '.join(missing_sec_labels)}. "
                    "Using standard headings helps automated parsers and reviewers locate evidence quickly."
                ),
            }
        )

    quantified_hits = re.findall(r"\b\d+(?:\.\d+)?%|\b\d+\+\b|\$\d+|\b\d+x\b", resume_text)
    if len(quantified_hits) < 2:
        suggestions.append(
            {
                "priority": "Medium",
                "title": "Add measurable context to existing projects",
                "detail": (
                    "Few numeric metrics were detected in your resume text. Where you have real figures "
                    "(such as dataset size, latency improvement, or test coverage), include them to "
                    "strengthen project descriptions."
                ),
            }
        )

    lowered = resume_text.lower()
    verb_count = sum(1 for verb in ACTION_VERBS if re.search(rf"\b{verb}\b", lowered))
    if verb_count < 4:
        suggestions.append(
            {
                "priority": "Low",
                "title": "Lead project bullets with clear action verbs",
                "detail": (
                    "Begin experience and project bullets with direct verbs such as 'Developed', "
                    "'Implemented', 'Analyzed', or 'Evaluated' to improve readability."
                ),
            }
        )

    if resume_word_count < 180:
        suggestions.append(
            {
                "priority": "Low",
                "title": "Provide fuller project context",
                "detail": (
                    f"Only {resume_word_count} words were extracted. Expanding your project roles and "
                    "technical responsibilities can give reviewers clearer evidence of your skills."
                ),
            }
        )
    elif resume_word_count > 1100:
        suggestions.append(
            {
                "priority": "Low",
                "title": "Tighten resume length for scannability",
                "detail": (
                    f"Your resume contains {resume_word_count} words. Condensing older or repetitive "
                    "bullets can keep the most relevant experience prominent."
                ),
            }
        )

    return suggestions


def analyze_resume_against_jd(
    resume_text: str,
    job_description: str,
    resume_filename: str,
    resume_page_count: int,
    job_title: str = "Target Role",
    company_name: str = "",
    sections: dict[str, Any] | None = None,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Run full NLP + skill matching pipeline between a resume and job description."""
    if not resume_text or not resume_text.strip():
        raise ValueError("Resume text cannot be empty.")
    if not job_description or len(job_description.strip().split()) < 8:
        raise ValueError("Please provide a job description with at least 8 words.")

    parsed_sections = sections if sections is not None else extract_resume_sections(resume_text)
    jd_analysis = analyze_job_description(job_description)

    resume_skills = extract_skills(resume_text)
    jd_skills = jd_analysis["all_skills"]

    resume_skill_names = {s["name"] for s in resume_skills}
    jd_skill_names = {s["name"] for s in jd_skills}

    matching_skills = [s for s in jd_skills if s["name"] in resume_skill_names]
    missing_skills = [s for s in jd_skills if s["name"] not in resume_skill_names]
    additional_skills = [s for s in resume_skills if s["name"] not in jd_skill_names]

    text_similarity, keyword_coverage, top_keywords = compute_tfidf_metrics(
        resume_text, job_description
    )

    if jd_skills:
        skill_coverage = round((len(matching_skills) / len(jd_skills)) * 100.0, 1)
    else:
        skill_coverage = text_similarity

    w = weights or Config.MATCH_WEIGHTS
    overall_score = round(
        w["skill_coverage"] * skill_coverage
        + w["keyword_coverage"] * keyword_coverage
        + w["text_similarity"] * text_similarity,
        1,
    )
    overall_score = max(0.0, min(100.0, overall_score))

    resume_word_count = len(resume_text.split())
    jd_word_count = len(job_description.split())

    category_breakdown = _build_category_breakdown(
        resume_skills=resume_skills,
        jd_skills=jd_skills,
        matching_names=resume_skill_names & jd_skill_names,
    )
    strengths = _build_resume_strengths(
        resume_word_count=resume_word_count,
        resume_page_count=resume_page_count,
        matching_skills=matching_skills,
        additional_skills=additional_skills,
        sections=parsed_sections,
    )
    suggestions = _generate_suggestions(
        resume_text=resume_text,
        resume_word_count=resume_word_count,
        text_similarity=text_similarity,
        missing_skills=missing_skills,
        top_keywords=top_keywords,
        sections=parsed_sections,
    )

    matched_keywords = [kw["term"] for kw in top_keywords if kw["present_in_resume"]]
    missing_keywords = [kw["term"] for kw in top_keywords if not kw["present_in_resume"]]
    preview = resume_text[:1200] + ("..." if len(resume_text) > 1200 else "")

    return {
        "resume_filename": resume_filename,
        "job_title": job_title.strip() or "Target Role",
        "company_name": company_name.strip(),
        "resume_word_count": resume_word_count,
        "resume_page_count": resume_page_count,
        "jd_word_count": jd_word_count,
        "overall_score": overall_score,
        "text_similarity": text_similarity,
        "tfidf_similarity": text_similarity,  # backward-compatible alias
        "skill_coverage": skill_coverage,
        "skill_match_rate": skill_coverage,  # backward-compatible alias
        "keyword_coverage": keyword_coverage,
        "score_formula": (
            f"{int(w['skill_coverage'] * 100)}% Skill Coverage + "
            f"{int(w['keyword_coverage'] * 100)}% Keyword Coverage + "
            f"{int(w['text_similarity'] * 100)}% Text Similarity"
        ),
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "additional_skills": additional_skills,
        "resume_skills": resume_skills,
        "jd_skills": jd_skills,
        "jd_analysis": jd_analysis,
        "category_breakdown": category_breakdown,
        "top_keywords": top_keywords,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "strengths": strengths,
        "suggestions": suggestions,
        "extracted_sections": parsed_sections,
        "resume_preview": preview,
        "job_description": job_description.strip(),
    }
