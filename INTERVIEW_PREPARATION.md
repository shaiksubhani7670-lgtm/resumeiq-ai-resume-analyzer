# Interview Preparation Guide — AI Resume Analyzer and Job Matcher

## 1. Project Introduction
**ResumeIQ (AI Resume Analyzer and Job Matcher)** is a full-stack web application built with Python, Flask, Scikit-learn, PyMuPDF, Pandas, and SQLite. It allows a candidate or recruiter to upload a PDF resume, paste a target job description, and receive an objective match analysis including a composite match score, TF-IDF cosine similarity, matching and missing technical skills, visual analytics charts, prioritized resume improvement tips, and downloadable PDF/Markdown reports.

---

## 2. Problem Statement
Job seekers—especially fresh graduates—often apply to multiple roles with a single generic resume and get rejected by Applicant Tracking Systems (ATS) without knowing why. Manually comparing a multi-section PDF resume against every job posting is slow and error-prone. There is a need for an automated, transparent tool that parses PDF resumes, quantifies textual and skill alignment against a job description, and recommends concrete edits.

---

## 3. Why I Developed This Project
As a final-year B.Tech CSE student preparing for software and AI/ML roles, I wanted to build a practical, end-to-end NLP application rather than a static toy script. Developing this project helped me combine:
- Document parsing with **PyMuPDF**
- Applied NLP vectorization and similarity scoring with **Scikit-learn**
- Tabular data manipulation with **Pandas**
- REST API design and file handling in **Flask**
- Persistent history storage in **SQLite**
- A responsive, dashboard-driven frontend using **HTML, CSS, JavaScript, and Chart.js**

---

## 4. System Architecture
```text
Browser UI (HTML / CSS / JS / Chart.js)
   │  Multipart PDF upload + Job Description (POST /api/analyze)
   ▼
Flask Web Server (app.py)
   ├── src/pdf_extractor.py    ──▶ Extracts & cleans multi-page PDF text via PyMuPDF
   ├── src/skill_extractor.py  ──▶ Boundary-safe regex extraction against 50+ canonical skills
   ├── src/analyzer.py         ──▶ Scikit-learn TF-IDF + Cosine Similarity + Pandas keyword table
   ├── src/database.py         ──▶ Saves & retrieves full JSON/numeric records in SQLite
   └── src/report_generator.py ──▶ Builds downloadable PDF (PyMuPDF) & Markdown reports
```

---

## 5. Technologies Used
- **Backend Framework:** Python 3, Flask
- **PDF Processing & Generation:** PyMuPDF (`pymupdf`)
- **NLP & Machine Learning:** Scikit-learn (`TfidfVectorizer`, `cosine_similarity`), Pandas, NumPy
- **Database:** SQLite (`sqlite3`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES6+), Chart.js
- **Testing:** Pytest

---

## 6. Explanation of Important Code
1. **`src/pdf_extractor.py` (`extract_text_from_pdf_bytes`)**:
   - Validates the `%PDF` file header and rejects encrypted or zero-page PDFs.
   - Opens the binary stream in memory (`pymupdf.open(stream=pdf_bytes, filetype="pdf")`) so files do not even need permanent disk storage just to parse text.
   - Raises a clear error if fewer than 10 words are extracted (e.g., scanned image-only PDFs).
2. **`src/skill_extractor.py` (`extract_skills`)**:
   - Uses a structured `SkillSpec` dataclass containing canonical skill name, category, and aliases (for example, `sklearn` maps to `Scikit-learn` and `postgres` maps to `PostgreSQL`).
   - Uses negative lookbehind/lookahead regex boundaries `(?<![A-Za-z0-9_])...(?![A-Za-z0-9_+#])` so short skills like `C++` match accurately while `R` or `C` do not falsely match inside normal words.
3. **`src/analyzer.py` (`compute_tfidf_metrics` and `analyze_resume_against_jd`)**:
   - Normalizes resume and JD text, fits a unigram+bigram `TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)`, and computes cosine similarity.
   - Uses a Pandas `DataFrame` to rank the top job description keywords by TF-IDF weight and checks whether each keyword appears in the resume.
   - Combines `55% * skill_match_rate + 45% * tfidf_similarity` into `overall_score`, generates category coverage metrics, and creates prioritized improvement suggestions.
4. **`src/database.py` (`init_db`, `save_analysis`, `list_analyses`, `get_analysis`, `delete_analysis`)**:
   - Uses parameterized SQL queries (`?` placeholders) to prevent SQL injection and stores structured lists (skills, keywords, suggestions) as serialized JSON columns.

---

## 7. Database Structure
Single normalized SQLite table `analyses` in `instance/resume_analyzer.db`:
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `resume_filename`, `job_title`, `company_name` (TEXT)
- `resume_word_count`, `resume_page_count`, `jd_word_count` (INTEGER)
- `overall_score`, `tfidf_similarity`, `skill_match_rate` (REAL)
- `matching_skills_json`, `missing_skills_json`, `resume_skills_json`, `jd_skills_json` (TEXT)
- `category_breakdown_json`, `top_keywords_json`, `suggestions_json` (TEXT)
- `resume_preview`, `job_description` (TEXT)
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)

---

## 8. Algorithms Used
1. **TF-IDF (Term Frequency–Inverse Document Frequency):** Converts text into weighted numerical vectors where frequent terms in a document get higher weight, moderated by sublinear scaling (`1 + log(tf)`). Including bigrams (`ngram_range=(1, 2)`) captures multi-word concepts like `machine learning` and `rest apis`.
2. **Cosine Similarity:** Measures the cosine of the angle between the resume vector and job description vector:
   $$\text{similarity}(A, B) = \frac{A \cdot B}{\|A\|\|B\|}$$
   A value near 1.0 (100%) means the two documents share a very similar vocabulary distribution regardless of document length.
3. **Canonical Alias Skill Matching:** Maps varied spellings and abbreviations in resumes and JDs to a unified taxonomy before set intersection (`resume_skills & jd_skills`) and set difference (`jd_skills - resume_skills`).

---

## 9. How the Application Works Step by Step
1. The Flask app initializes the SQLite database on startup (`init_db`).
2. On the frontend, the user uploads a PDF resume (or loads the bundled `sample_resume.pdf`) and pastes a job description.
3. JavaScript sends a `multipart/form-data` POST request to `/api/analyze`.
4. The backend extracts text with PyMuPDF, runs skill extraction and TF-IDF cosine similarity, generates suggestions, and saves the result in SQLite.
5. The JSON response populates the Match Dashboard KPI cards, 3 Chart.js visualizations, skill chips, and suggestions.
6. The user can inspect past runs in Analysis History, view score trends, delete old records, or download formatted PDF/Markdown reports.

---

## 10. Challenges and Solutions
- **Challenge 1: False positives on short skill names (`C`, `R`, `Go`).**
  - *Solution:* Used explicit multi-word aliases (`c language`, `r programming`, `golang`) and custom lookaround regex boundaries that preserve symbols like `+` and `#` for `C++` and `C#`.
- **Challenge 2: Scanned or corrupted PDFs crashing the server.**
  - *Solution:* Added `%PDF` header verification, encrypted-PDF checks, minimum extracted word thresholds, and clean `ValueError` handling returning HTTP 400 JSON messages.
- **Challenge 3: Keeping TF-IDF meaningful on short vs. long resumes.**
  - *Solution:* Enabled `sublinear_tf=True` and combined TF-IDF cosine similarity (45%) with structured skill match coverage (55%) so keyword stuffing alone cannot inflate the score.

---

## 11. Limitations
- Image-only (scanned) PDFs without embedded text cannot be parsed because OCR (like Tesseract) is not enabled in this lightweight version.
- TF-IDF matches exact words/bigrams rather than deep semantic synonyms (e.g., "built APIs" vs. "architected web services"), though canonical skill aliases partially bridge this gap.
- The skill taxonomy focuses on software, web, cloud, and AI/ML roles; non-technical job descriptions fall back to TF-IDF scoring only.

---

## 12. Possible Improvements
- Add optional OCR fallback (`pytesseract`) for scanned resumes.
- Incorporate sentence embeddings (e.g., Sentence-BERT) alongside TF-IDF for semantic similarity.
- Support `.docx` resumes and multi-resume batch ranking for recruiters.
- Add user authentication for multi-user cloud deployments.

---

## 13. Technical Interview Questions & Answers (20+)

1. **Q: What problem does your AI Resume Analyzer solve?**
   **A:** It automates resume-to-job-description screening by extracting text from PDF resumes, computing TF-IDF cosine similarity, identifying matching and missing skills, and providing concrete improvement suggestions.
2. **Q: Why did you choose PyMuPDF over PyPDF2?**
   **A:** PyMuPDF (`pymupdf`) is significantly faster, handles multi-column layouts and special characters more reliably, and also lets us generate clean PDF reports using the same library.
3. **Q: What is TF-IDF and why did you use it?**
   **A:** TF-IDF stands for Term Frequency–Inverse Document Frequency. It converts text into numerical vectors by giving higher weight to informative domain words and lower weight to common words. It is lightweight, fast, deterministic, and ideal for comparing resume and JD keyword overlap.
4. **Q: Why use Cosine Similarity instead of Euclidean distance for text comparison?**
   **A:** Euclidean distance depends heavily on document length (a 2-page resume vs. a short JD), whereas cosine similarity measures the angle between normalized vectors, focusing on topic and term distribution rather than raw word count.
5. **Q: What does `ngram_range=(1, 2)` do in `TfidfVectorizer`?**
   **A:** It extracts both single words (unigrams like `python`) and two-word phrases (bigrams like `machine learning` or `rest apis`), preserving multi-word technical concepts.
6. **Q: What is `sublinear_tf=True` and why is it helpful?**
   **A:** It replaces raw term frequency `tf` with `1 + log(tf)`, which prevents someone from artificially boosting their score simply by repeating a keyword 20 times.
7. **Q: How do you calculate the Overall Match Score?**
   **A:** When technical skills are detected in the job description, the score is `0.55 * skill_match_rate + 0.45 * tfidf_similarity`. If no structured skills are found in the JD, it uses `tfidf_similarity` directly.
8. **Q: Why combine Skill Match Rate and TF-IDF instead of using TF-IDF alone?**
   **A:** TF-IDF compares the entire vocabulary, including filler phrases ("equal opportunity employer", "fast-paced team"). Combining it with explicit canonical skill matching ensures required technical skills carry clear weight.
9. **Q: How do you handle skill aliases like `sklearn` vs `Scikit-learn` or `postgres` vs `PostgreSQL`?**
   **A:** Each skill in `SKILL_TAXONOMY` has a canonical name and a tuple of aliases. Boundary-aware regex matches any alias and normalizes it to the canonical skill name before comparison.
10. **Q: Why couldn't you use standard `\b` word boundaries for skills like `C++` and `C#`?**
    **A:** In regex, `+` and `#` are non-word characters, so `\b` after `C++` behaves unexpectedly. Using negative lookarounds `(?<![A-Za-z0-9_])` and `(?![A-Za-z0-9_+#])` handles symbols cleanly.
11. **Q: How does your app handle scanned (image-based) PDFs?**
    **A:** PyMuPDF extracts embedded text. If fewer than 10 readable words are returned, `pdf_extractor.py` raises a `ValueError`, and Flask returns a 400 error explaining that image-only PDFs are not supported.
12. **Q: Why did you choose Flask and SQLite for this project?**
    **A:** Flask is minimal, modular, and ideal for REST APIs in Python, while SQLite requires zero external server setup and stores analysis history persistently in a single file.
13. **Q: How do you prevent SQL injection in `database.py`?**
    **A:** Every query uses parameterized `?` placeholders via `sqlite3` instead of string concatenation or f-strings.
14. **Q: How do you prevent malicious or oversized file uploads?**
    **A:** We enforce `MAX_CONTENT_LENGTH` (5 MB) in Flask config, check `.pdf` extensions with `secure_filename`, and verify the binary `%PDF` signature before opening with PyMuPDF.
15. **Q: Why store lists like `matching_skills` as JSON strings in SQLite?**
    **A:** Each analysis has variable-length arrays of skills, keywords, and suggestions. Serializing them with `json.dumps` keeps the schema simple while allowing fast retrieval for the dashboard without complex multi-table joins.
16. **Q: How do you generate downloadable PDF reports?**
    **A:** `report_generator.py` creates an A4 PDF document in memory using PyMuPDF, draws a styled header banner, wraps text across pages automatically, and streams the bytes with Flask's `send_file`.
17. **Q: What role does Pandas play in your analyzer?**
    **A:** Pandas builds a structured DataFrame aligning `feature_names`, `resume_weight`, and `jd_weight` from the TF-IDF matrix so we can sort and extract the top JD keywords cleanly.
18. **Q: How did you test this application?**
    **A:** Using Pytest across three test modules: `test_analyzer.py` (skill boundaries, PDF validation, TF-IDF scoring), `test_database.py` (SQLite CRUD), and `test_api.py` (Flask upload, sample flow, history, and PDF/Markdown download routes).
19. **Q: What happens if two users upload files with the same filename?**
    **A:** Because PDFs are parsed directly from in-memory bytes (`uploaded.read()`) and stored as parsed analysis records in SQLite with auto-incrementing IDs, filenames never collide on disk.
20. **Q: How would you scale this application for 10,000 concurrent users?**
    **A:** Move from SQLite to PostgreSQL, offload PDF parsing and NLP analysis to background workers (Celery + Redis), serve Flask behind Gunicorn + Nginx, and optionally upgrade similarity scoring with cached transformer embeddings.
