"""Generate realistic sample resume PDF and job description text for testing and demos."""

from pathlib import Path

import pymupdf

SAMPLE_DIR = Path(__file__).resolve().parent

RESUME_LINES = [
    ("ARJUN MEHTA", 16, True),
    ("B.Tech Computer Science & Engineering (2027) | Hyderabad, India | github.com/arjunmehta", 9.5, False),
    ("", 6, False),
    ("SUMMARY", 11.5, True),
    (
        "Final-year Computer Science student focused on Python backend development, machine learning, "
        "and applied NLP. Built end-to-end Flask and Scikit-learn applications backed by SQLite databases.",
        9.5,
        False,
    ),
    ("", 6, False),
    ("TECHNICAL SKILLS", 11.5, True),
    ("Languages: Python, SQL, JavaScript, HTML5, CSS3, Bash", 9.5, False),
    ("Frameworks & Libraries: Flask, Pandas, NumPy, Scikit-learn, PyMuPDF, Matplotlib", 9.5, False),
    ("ML & NLP: Machine Learning, NLP, TF-IDF, Cosine Similarity, Feature Engineering, Statistics", 9.5, False),
    ("Databases & Tools: SQLite, PostgreSQL, Git, REST APIs, Pytest, Linux", 9.5, False),
    ("", 6, False),
    ("PROJECTS", 11.5, True),
    ("AI Document Search Engine | Python, Flask, Scikit-learn, TF-IDF, SQLite", 10, True),
    (
        "- Implemented document indexing and cosine similarity ranking across 1,200+ technical PDFs, "
        "improving query relevance by 28%.",
        9.5,
        False,
    ),
    (
        "- Designed REST APIs in Flask and automated unit testing with Pytest achieving 92% test coverage.",
        9.5,
        False,
    ),
    ("Customer Retention Analytics Dashboard | Python, Pandas, NumPy, Scikit-learn", 10, True),
    (
        "- Built classification pipelines comparing Logistic Regression and Random Forest on 7,000+ records, "
        "reaching 84% ROC-AUC.",
        9.5,
        False,
    ),
    (
        "- Cleaned missing values, engineered tenure features, and visualized churn drivers for stakeholders.",
        9.5,
        False,
    ),
    ("", 6, False),
    ("EXPERIENCE", 11.5, True),
    ("Software Engineering Intern — DataPulse Analytics (May 2026 - Jul 2026)", 10, True),
    (
        "- Developed Python ETL scripts with Pandas to process 50,000+ daily rows into PostgreSQL, "
        "reducing batch runtime by 35%.",
        9.5,
        False,
    ),
    (
        "- Collaborated in Agile sprints using Git and REST APIs to ship internal reporting endpoints.",
        9.5,
        False,
    ),
    ("", 6, False),
    ("EDUCATION", 11.5, True),
    ("B.Tech in Computer Science and Engineering — Expected Graduation: 2027 | CGPA: 8.6/10", 9.5, False),
]

SAMPLE_JD = """Job Title: Junior AI / ML & Backend Software Engineer
Company: NovaTech Labs

About the Role:
We are seeking an entry-level AI/ML and Python Software Engineer to build intelligent document processing pipelines, REST APIs, and scalable data services.

Required Qualifications & Skills:
- Strong proficiency in Python, SQL, and REST APIs using Flask or FastAPI.
- Hands-on experience with Pandas, NumPy, Scikit-learn, and Machine Learning workflows.
- Practical knowledge of NLP techniques including TF-IDF, Cosine Similarity, and text extraction (PyMuPDF).
- Experience working with relational databases such as PostgreSQL or SQLite.
- Familiarity with Docker, CI/CD pipelines, AWS cloud services, and Git version control.
- Ability to write automated tests with Pytest and work in Agile engineering teams.

Preferred Skills:
- Exposure to Deep Learning frameworks such as PyTorch or TensorFlow.
- Experience with Redis caching or Kubernetes deployments.
"""


def generate_samples() -> None:
    """Create sample_resume.pdf and sample_job_description.txt."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    y = 48.0
    margin_x = 46.0

    for text, size, is_bold in RESUME_LINES:
        if not text:
            y += size
            continue
        fontname = "hebo" if is_bold else "helv"
        color = (0.09, 0.14, 0.28) if is_bold and size >= 11 else (0.18, 0.21, 0.27)
        # Simple wrap at 88 chars for clean PDF layout
        words = text.split(" ")
        line = ""
        for word in words:
            candidate = f"{line} {word}".strip()
            if len(candidate) > 88:
                page.insert_text((margin_x, y), line, fontsize=size, fontname=fontname, color=color)
                y += size + 4.5
                line = word
            else:
                line = candidate
        if line:
            page.insert_text((margin_x, y), line, fontsize=size, fontname=fontname, color=color)
            y += size + 5.0

    pdf_path = SAMPLE_DIR / "sample_resume.pdf"
    doc.save(str(pdf_path))
    doc.close()

    jd_path = SAMPLE_DIR / "sample_job_description.txt"
    jd_path.write_text(SAMPLE_JD.strip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate_samples()
    print("Sample files generated successfully.")
