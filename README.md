# AI Resume Analyzer and Job Matcher

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-TF--IDF%20%2B%20Cosine-F7931E?logo=scikitlearn&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-PDF%20Parsing-4F46E5)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-10B981)

An AI-powered resume analysis and job description matching web application built with **Python, Flask, PyMuPDF, Scikit-learn, Pandas, SQLite, and Chart.js**. Upload a PDF resume, paste a target job description, and inspect real NLP similarity scores, matched vs. missing technical skills, keyword importance charts, prioritized resume improvement tips, persistent analysis history, and downloadable PDF/Markdown reports.

---

## Features

- **PDF Resume Upload & Parsing:** Drag-and-drop PDF upload (with `%PDF` header, encrypted-file, and image-only PDF validation) powered by **PyMuPDF**.
- **Real NLP Similarity Scoring:** Computes **TF-IDF** (unigrams + bigrams with sublinear TF scaling) and **Cosine Similarity** using **Scikit-learn**, paired with a **Pandas** keyword weight comparison table.
- **Technical Skill Extraction & Gap Analysis:** Detects 50+ canonical technical skills across 6 domains (with boundary-safe regex and alias normalization such as `sklearn` &rarr; `Scikit-learn`, `postgres` &rarr; `PostgreSQL`, `k8s` &rarr; `Kubernetes`).
- **Actionable Improvement Suggestions:** Generates prioritized (`High`, `Medium`, `Low`) feedback on missing skills, high-weight JD keywords, quantified impact metrics, ATS section structure, and word count.
- **Interactive SaaS Dashboard:** Responsive sidebar layout with KPI cards, Chart.js visualizations (Score Doughnut, Category Skill Coverage Bar Chart, Top TF-IDF Keywords Chart, and History Score Progression).
- **Persistent SQLite History:** Automatically saves every analysis in SQLite so candidates can compare iterations, reopen previous dashboards, or delete entries.
- **Exportable Reports:** Download formatted **PDF** reports (rendered with PyMuPDF) or **Markdown** (`.md`) reports.
- **Bundled Sample Data:** Includes a sample resume PDF (`samples/sample_resume.pdf`) and job description (`samples/sample_job_description.txt`) for instant one-click evaluation.

---

## Screenshots

### 1. New Resume Analysis & Upload Workspace
![New Resume Analysis](screenshots/01_new_analysis.png)

### 2. Match Dashboard, Charts & Skill Gap Breakdown
![Match Dashboard](screenshots/02_match_dashboard.png)

### 3. Saved Analysis History & Score Trend
![Analysis History](screenshots/04_analysis_history.png)

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python, Flask, Werkzeug |
| **NLP & Data** | Scikit-learn (`TfidfVectorizer`, `cosine_similarity`), Pandas, NumPy |
| **PDF Engine** | PyMuPDF (`pymupdf`) for text extraction and PDF report generation |
| **Database** | SQLite (`sqlite3`) with automatic schema initialization |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (ES6+), Chart.js |
| **Testing** | Pytest |

---

## Architecture & Folder Structure

```text
ai-resume-analyzer/
├── app.py                        # Flask application factory & REST API routes
├── config.py                     # Configuration (SQLite path, upload limits)
├── pyproject.toml                # Pytest configuration
├── requirements.txt              # Python dependencies
├── README.md                     # Project documentation
├── INTERVIEW_PREPARATION.md      # Technical walkthrough & 20+ interview Q&As
├── LICENSE                       # MIT License
├── src/
│   ├── __init__.py
│   ├── database.py               # SQLite schema & CRUD operations
│   ├── pdf_extractor.py          # PyMuPDF validation and text cleaning
│   ├── skill_extractor.py        # Canonical technical skill taxonomy & regex engine
│   ├── analyzer.py               # TF-IDF cosine similarity & suggestion generator
│   └── report_generator.py       # Downloadable PDF & Markdown report builders
├── templates/
│   └── index.html                # Responsive SaaS dashboard template
├── static/
│   ├── css/styles.css            # Modern responsive styling
│   └── js/app.js                 # Frontend state, Chart.js rendering & API client
├── samples/
│   ├── generate_samples.py       # Script to regenerate sample PDF & JD
│   ├── sample_resume.pdf         # Sample B.Tech CSE resume PDF
│   └── sample_job_description.txt
├── screenshots/                  # Application screenshots
└── tests/
    ├── test_analyzer.py          # NLP, skill matching, and PDF parsing unit tests
    ├── test_database.py          # SQLite CRUD tests
    └── test_api.py               # Flask API integration tests
```

---

## NLP Methodology

1. **Text Cleaning & Extraction:** PyMuPDF extracts raw text across all pages, normalizes whitespace, and verifies that the document contains selectable text.
2. **TF-IDF Cosine Similarity:** Both the resume and job description are vectorized using `TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)`. Cosine similarity is computed between the two vectors and scaled to `0–100%`.
3. **Skill Match Rate:** Technical skills extracted from the job description are compared against skills extracted from the resume (`matched / required * 100`).
4. **Composite Match Score:**
   $$\text{Overall Score} = 0.55 \times \text{Skill Match Rate} + 0.45 \times \text{TF-IDF Similarity}$$
   *(When no technical skills appear in a generic job description, the engine falls back cleanly to TF-IDF Similarity.)*

---

## Installation & Running Locally

### 1. Clone the repository
```bash
git clone https://github.com/shaiksubhani7670-lgtm/ai-resume-analyzer.git
cd ai-resume-analyzer
```

### 2. Create and activate a virtual environment (recommended)
```bash
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Start the application
```bash
python app.py
```
Open your browser at `http://127.0.0.1:5001`. The SQLite database (`instance/resume_analyzer.db`) is created automatically on first startup.

---

## Sample Usage & API Endpoints

1. Click **"Use Sample Resume & JD"** on the **New Analysis** page (or upload any PDF resume and paste a job description).
2. Click **"Run NLP Match Analysis"** to compute similarity, skill gaps, and improvement suggestions.
3. Export results using **"Download PDF Report"** or **"Download Markdown"**.

### REST Endpoints
- `GET /api/health` — Service health check
- `POST /api/analyze` — Multipart form analysis (`resume`, `job_title`, `company_name`, `job_description`, or `use_sample=true`)
- `GET /api/history` — List saved analyses
- `GET /api/analyses/<id>` — Retrieve a single analysis
- `DELETE /api/analyses/<id>` — Delete an analysis record
- `GET /api/analyses/<id>/report?format=pdf|md` — Download PDF or Markdown report
- `GET /api/taxonomy` — Return supported skills grouped by category

---

## Running Tests

```bash
pytest -v
```

---

## Future Improvements

- Add optional OCR fallback (`pytesseract`) for scanned image-based PDFs.
- Support `.docx` resume uploads alongside PDF.
- Add semantic embedding similarity (e.g., Sentence-BERT) to complement TF-IDF lexical matching.
- Support multi-resume batch ranking against a single job description.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
