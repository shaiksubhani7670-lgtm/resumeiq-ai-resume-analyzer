# RESUMEIQ — AI Resume Analyzer & Job Matcher

![Python](https://img.shields.io/badge/Python-3.11%2B-FF4500?style=flat-square)
![Flask](https://img.shields.io/badge/Flask-3.1-111111?style=flat-square)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-TF--IDF%20%2B%20Cosine-FF4500?style=flat-square)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-PDF%20Engine-111111?style=flat-square)
![SQLite](https://img.shields.io/badge/Database-SQLite-111111?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-FF4500?style=flat-square)

**RESUMEIQ** is a full-stack, authenticated AI resume analysis and job-matching web application built with **Python, Flask, PyMuPDF, Scikit-learn, Pandas, and SQLite**. Designed with a custom **Void & Ember** editorial interface, it enables users to register private accounts, upload PDF resumes, extract structured sections, compare alignment against target job descriptions using TF-IDF and cosine similarity, uncover skill and keyword gaps, and download formatted PDF reports.

---

## Core Features

- **User Authentication & Account Isolation:**
  - Sign Up (`/signup`), Sign In (`/signin`), Sign Out (`POST /logout`), and Account Profile (`/profile`)
  - PBKDF2-SHA256 password hashing, CSRF protection on state-changing routes, HTTP-only session cookies, `no-store` cache headers on authenticated pages, and strict `user_id` ownership enforcement across all resumes, job descriptions, analyses, and reports.
- **PDF Validation & Section Extraction:**
  - Drag-and-drop PDF upload with `%PDF` signature verification, 5 MB size cap, corrupted/password-protected/empty/scanned PDF rejection, and multi-page header/footer deduplication.
  - Recognizes candidate contact info (name, email, phone) and structured sections (Summary, Skills, Experience, Projects, Education, Certifications) without fabricating missing fields.
- **Job Description & NLP Matching Engine:**
  - Extracts required vs. preferred skills, experience requirements, and qualifications from job descriptions.
  - Computes **Skill Coverage (45%)**, **Keyword Coverage (30%)**, and **Text Similarity via TF-IDF + Cosine Similarity (25%)** into a transparent **Overall Match Score**.
  - Classifies **Matching Skills**, **Missing Skills**, **Additional Skills**, **Matched/Missing Keywords**, **Resume Strengths**, and **High/Medium/Low Priority Recommendations**.
- **History, Skill Explorer & Downloadable Reports:**
  - Searchable/filterable analysis history (`/history`), domain-grouped Skill Gap Explorer (`/skills`), dedicated Reports view (`/reports`), and downloadable **PDF** and **Markdown** reports.

---

## Screenshots

### 1. Editorial Landing Page
![Landing Page](screenshots/01_landing.png)

### 2. Authentication (Sign Up)
![Sign Up](screenshots/02_signup.png)

### 3. Resume Upload Studio
![Upload Studio](screenshots/05_analyze.png)

### 4. AI Analysis Results
![Analysis Results](screenshots/06_results.png)

### 5. Skill Gap Explorer
![Skill Gap Explorer](screenshots/08_skills.png)

---

## Architecture & Folder Structure

```text
ai-resume-analyzer/
├── app.py                        # Flask app factory, auth, protected routes & REST API
├── config.py                     # Environment-based configuration & match weights
├── .env.example                  # Sample environment variables
├── pyproject.toml                # Pytest configuration
├── requirements.txt              # Python dependencies
├── README.md                     # Developer documentation
├── INTERVIEW_PREPARATION.md      # Architecture deep dive & 25+ interview Q&As
├── LICENSE                       # MIT License
├── src/
│   ├── __init__.py
│   ├── security.py               # Password hashing, CSRF validation, @login_required
│   ├── database.py               # Relational SQLite schema (users, resumes, job_descriptions, analyses, reports)
│   ├── pdf_extractor.py          # PyMuPDF validation, text cleaning & section recognition
│   ├── skill_extractor.py        # 7-domain canonical skill dictionary & boundary-safe regex
│   ├── analyzer.py               # JD parser, TF-IDF cosine engine & recommendation generator
│   └── report_generator.py       # Downloadable PDF (PyMuPDF) & Markdown report builders
├── templates/
│   ├── base.html                 # Shared layout, Void & Ember tokens, CSRF meta, toasts
│   ├── partials/app_shell.html   # Authenticated workspace sidebar & topbar
│   ├── landing.html              # Public landing page
│   ├── signup.html / signin.html # Authentication pages
│   ├── workspace.html            # Authenticated user dashboard
│   ├── analyze.html              # Two-column Resume Upload Studio
│   ├── results.html              # 9-section Analysis Results report
│   ├── history.html              # Searchable & filterable history
│   ├── skills.html               # Domain-level Skill Gap Explorer
│   ├── reports.html              # Downloadable PDF & Markdown reports
│   ├── profile.html              # Account, password, document & deletion controls
│   └── settings.html             # Preferences & privacy controls
├── static/
│   ├── css/                      # Modular Void & Ember stylesheets (tokens, per-page, responsive)
│   └── js/app.js                 # CSRF-aware client controller & Chart.js visualizations
├── samples/                      # Synthetic sample resume PDF & sample job description
├── screenshots/                  # Verified UI screenshots
└── tests/                        # Unit, database, security & API integration tests
```

---

## Installation & Running Locally

### 1. Clone the repository
```bash
git clone https://github.com/shaiksubhani7670-lgtm/resumeiq-ai-resume-analyzer.git
cd resumeiq-ai-resume-analyzer
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate
```

### 3. Install dependencies & configure environment
```bash
pip install -r requirements.txt
copy .env.example .env   # Optional: customize SECRET_KEY or paths
```

### 4. Start the application
```bash
python app.py
```
Open `http://127.0.0.1:5001` in your browser, create an account on `/signup`, and start analyzing resumes.

---

## Running Tests

```bash
pytest -v
```

---

## Security & Privacy Notes

- Passwords are never stored in plaintext (PBKDF2-SHA256 via `werkzeug.security`).
- Uploaded PDFs and generated reports are stored in private server directories (`instance/private_uploads/`, `instance/private_reports/`) outside `static/` and are served only after `user_id` ownership verification.
- All `POST` and `DELETE` endpoints validate a per-session CSRF token.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
