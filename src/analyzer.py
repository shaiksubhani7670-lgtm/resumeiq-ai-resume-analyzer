"""NLP similarity engine, skill gap analyzer, and improvement recommender."""

import re
from typing import Any

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.skill_extractor import extract_skills

SECTION_PATTERNS: dict[str, tuple[str, ...]] = {
    "Summary / Profile": ("summary", "objective", "profile", "about me"),
    "Skills": ("skills", "technical skills", "technologies", "competencies"),
    "Experience": ("experience", "employment", "internship", "work history"),
    "Projects": ("projects", "academic projects", "personal projects"),
    "Education": ("education", "b.tech", "bachelor", "university", "college", "degree"),
}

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


def compute_tfidf_metrics(
    resume_text: str, jd_text: str, top_n: int = 12
) -> tuple[float, list[dict[str, Any]]]:
    """Compute TF-IDF cosine similarity and top JD keyword comparison."""
    norm_resume = _preprocess_for_tfidf(resume_text)
    norm_jd = _preprocess_for_tfidf(jd_text)

    if not norm_resume or not norm_jd:
        return 0.0, []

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
        return 0.0, []

    similarity = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
    similarity_pct = round(max(0.0, min(100.0, similarity * 100.0)), 1)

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
    return similarity_pct, top_keywords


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


def _detect_missing_sections(resume_text: str) -> list[str]:
    """Identify standard resume sections missing from the extracted text."""
    lowered = resume_text.lower()
    missing: list[str] = []
    for section, keywords in SECTION_PATTERNS.items():
        if not any(re.search(rf"\b{re.escape(kw)}\b", lowered) for kw in keywords):
            missing.append(section)
    return missing


def _generate_suggestions(
    resume_text: str,
    resume_word_count: int,
    tfidf_similarity: float,
    skill_match_rate: float,
    missing_skills: list[dict[str, str]],
    top_keywords: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Create prioritized, actionable improvement recommendations."""
    suggestions: list[dict[str, str]] = []

    if missing_skills:
        missing_names = [s["name"] for s in missing_skills[:8]]
        extra_count = max(0, len(missing_skills) - 8)
        suffix = f" (+{extra_count} more)" if extra_count else ""
        suggestions.append(
            {
                "priority": "High",
                "title": "Address missing job-required technical skills",
                "detail": (
                    f"The job description calls for {', '.join(missing_names)}{suffix}. "
                    "Add hands-on projects or coursework demonstrating the skills you know, "
                    "or prioritize learning these gaps before applying."
                ),
            }
        )

    missing_terms = [kw["term"] for kw in top_keywords if not kw["present_in_resume"]][:6]
    if missing_terms:
        suggestions.append(
            {
                "priority": "High" if tfidf_similarity < 45 else "Medium",
                "title": "Incorporate high-impact domain keywords",
                "detail": (
                    f"Important terms from the job description missing in your resume include: "
                    f"{', '.join(missing_terms)}. Mirror the role's terminology naturally in your "
                    "project bullets and summary."
                ),
            }
        )

    quantified_hits = re.findall(
        r"\b\d+(?:\.\d+)?%|\b\d+\+\b|\$\d+|\b\d+x\b",
        resume_text,
    )
    if len(quantified_hits) < 2:
        suggestions.append(
            {
                "priority": "Medium",
                "title": "Quantify project and engineering impact",
                "detail": (
                    "Only minimal measurable metrics were detected in your resume. "
                    "Add concrete outcomes such as accuracy scores, latency reductions, "
                    "dataset sizes, or user counts (e.g., 'Improved model F1-score by 14%')."
                ),
            }
        )

    missing_sections = _detect_missing_sections(resume_text)
    if missing_sections:
        suggestions.append(
            {
                "priority": "Medium",
                "title": "Include clear ATS-friendly section headings",
                "detail": (
                    f"Consider adding or clearly labeling: {', '.join(missing_sections)}. "
                    "Standard section headers help both ATS parsers and recruiters scan quickly."
                ),
            }
        )

    lowered = resume_text.lower()
    verb_count = sum(1 for verb in ACTION_VERBS if re.search(rf"\b{verb}\b", lowered))
    if verb_count < 4:
        suggestions.append(
            {
                "priority": "Low",
                "title": "Strengthen bullet points with engineering action verbs",
                "detail": (
                    "Start bullet points with strong verbs like 'Developed', 'Implemented', "
                    "'Optimized', 'Evaluated', or 'Deployed' to highlight ownership."
                ),
            }
        )

    if resume_word_count < 200:
        suggestions.append(
            {
                "priority": "Medium",
                "title": "Expand concise project descriptions",
                "detail": (
                    f"Your resume has {resume_word_count} words, which may be too brief to showcase "
                    "depth. Add architecture details, tools used, and measurable outcomes."
                ),
            }
        )
    elif resume_word_count > 1050:
        suggestions.append(
            {
                "priority": "Low",
                "title": "Tighten resume length for faster recruiter review",
                "detail": (
                    f"Your resume is {resume_word_count} words. Trim older or repetitive bullets "
                    "to keep each bullet focused on impact and core requirements."
                ),
            }
        )

    if not suggestions or (skill_match_rate >= 80 and tfidf_similarity >= 55):
        suggestions.append(
            {
                "priority": "Info",
                "title": "Strong alignment — tailor your summary for this specific role",
                "detail": (
                    "Your core skill profile aligns well with the job description. "
                    "Customize your top 2-line summary to reference the target role and key achievements."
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
) -> dict[str, Any]:
    """Run full NLP + skill matching pipeline between a resume and job description."""
    if not resume_text or not resume_text.strip():
        raise ValueError("Resume text cannot be empty.")
    if not job_description or len(job_description.strip().split()) < 8:
        raise ValueError("Please provide a job description with at least 8 words.")

    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(job_description)

    resume_skill_names = {s["name"] for s in resume_skills}
    jd_skill_names = {s["name"] for s in jd_skills}

    matching_skills = [s for s in jd_skills if s["name"] in resume_skill_names]
    missing_skills = [s for s in jd_skills if s["name"] not in resume_skill_names]

    tfidf_similarity, top_keywords = compute_tfidf_metrics(resume_text, job_description)

    if jd_skills:
        skill_match_rate = round((len(matching_skills) / len(jd_skills)) * 100.0, 1)
        overall_score = round(0.55 * skill_match_rate + 0.45 * tfidf_similarity, 1)
    else:
        skill_match_rate = tfidf_similarity
        overall_score = tfidf_similarity

    overall_score = max(0.0, min(100.0, overall_score))
    resume_word_count = len(resume_text.split())
    jd_word_count = len(job_description.split())

    category_breakdown = _build_category_breakdown(
        resume_skills=resume_skills,
        jd_skills=jd_skills,
        matching_names=resume_skill_names & jd_skill_names,
    )

    suggestions = _generate_suggestions(
        resume_text=resume_text,
        resume_word_count=resume_word_count,
        tfidf_similarity=tfidf_similarity,
        skill_match_rate=skill_match_rate,
        missing_skills=missing_skills,
        top_keywords=top_keywords,
    )

    preview = resume_text[:1200] + ("..." if len(resume_text) > 1200 else "")

    return {
        "resume_filename": resume_filename,
        "job_title": job_title.strip() or "Target Role",
        "company_name": company_name.strip(),
        "resume_word_count": resume_word_count,
        "resume_page_count": resume_page_count,
        "jd_word_count": jd_word_count,
        "overall_score": overall_score,
        "tfidf_similarity": tfidf_similarity,
        "skill_match_rate": skill_match_rate,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "resume_skills": resume_skills,
        "jd_skills": jd_skills,
        "category_breakdown": category_breakdown,
        "top_keywords": top_keywords,
        "suggestions": suggestions,
        "resume_preview": preview,
        "job_description": job_description.strip(),
    }
