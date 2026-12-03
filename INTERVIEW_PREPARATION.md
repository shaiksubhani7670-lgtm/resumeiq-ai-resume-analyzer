# Interview Preparation Guide — RESUMEIQ (AI Resume Analyzer)

## 1. Project Introduction
**RESUMEIQ** is a full-stack, multi-user AI resume analysis and job-matching web application. Users create private accounts, upload PDF resumes, extract structured resume sections, compare their experience against target job descriptions using NLP, inspect skill and keyword gaps, track history, and download formatted PDF reports.

---

## 2. Problem Statement
Job seekers frequently submit generic resumes without knowing which required skills or domain keywords are missing from their applications. Manually cross-checking multi-page PDFs against job postings is slow, and many online tools either hide their scoring logic or expose sensitive career documents without proper account isolation. RESUMEIQ solves this with transparent, deterministic NLP scoring inside a private, authenticated workspace.

---

## 3. Application Architecture
```text
Browser (Void & Ember UI — HTML / Modular CSS / JS / Chart.js)
   │  Session Cookies + CSRF Token + Multipart PDF / Form Requests
   ▼
Flask Application (app.py)
   ├── src/security.py         ──▶ PBKDF2-SHA256 hashing, CSRF validation, @login_required
   ├── src/pdf_extractor.py    ──▶ PyMuPDF validation, cleaning, header dedup & section parsing
   ├── src/skill_extractor.py  ──▶ 7-domain canonical skill dictionary & boundary-safe regex
   ├── src/analyzer.py         ──▶ JD parser, Scikit-learn TF-IDF cosine, keyword & suggestion engine
   ├── src/database.py         ──▶ Relational SQLite (users, resumes, job_descriptions, analyses, reports)
   └── src/report_generator.py ──▶ PyMuPDF PDF & Markdown report generation
```

---

## 4. Authentication Workflow
1. **Sign Up (`/signup`):** Validates required fields, email format, email uniqueness, password length (>= 8 chars), and confirmation match. Hashes the password with PBKDF2-SHA256 (`generate_password_hash`), inserts the user into `users`, clears/rotates the session, sets `session["user_id"]`, and generates a `csrf_token`.
2. **Sign In (`/signin`):** Looks up the user by normalized email, verifies `check_password_hash`, rejects invalid credentials with HTTP 401, and redirects to `/workspace`.
3. **Route Protection:** `@login_required` protects all workspace pages and `/api/*` data endpoints, redirecting unauthenticated page requests to `/signin` and returning HTTP 401 for unauthenticated API calls.
4. **Logout (`POST /logout`) & Cache Control:** Clears the session and sets `Cache-Control: no-store, no-cache, must-revalidate, private` on responses so browser Back navigation cannot expose private pages.

---

## 5. Database Structure
Five relational SQLite tables with foreign keys (`ON DELETE CASCADE`) and indexes:
- **`users`:** `id`, `full_name`, `email` (UNIQUE), `password_hash`, `created_at`, `updated_at`
- **`resumes`:** `id`, `user_id` (FK), `original_filename`, `stored_filename`, `file_reference`, `extracted_text_reference`, `page_count`, `word_count`, `extracted_sections_json`, `upload_date`, `processing_status`
- **`job_descriptions`:** `id`, `user_id` (FK), `job_title`, `company_name`, `job_description`, `created_at`
- **`analyses`:** `id`, `user_id` (FK), `resume_id` (FK), `job_description_id` (FK), `overall_score`, `text_similarity`, `skill_coverage`, `keyword_coverage`, `result_data`, `created_at`
- **`reports`:** `id`, `user_id` (FK), `analysis_id` (FK), `file_reference`, `created_at`

---

## 6. PDF Extraction & Text Preprocessing
- `extract_text_from_pdf_bytes` checks the `%PDF` magic header, rejects malformed/corrupted files, rejects password-protected PDFs (`doc.needs_pass`), rejects zero-page PDFs, and rejects scanned image-only PDFs (< 10 extracted words) without pretending OCR was performed.
- Multi-page cleaning deduplicates repeated header/footer lines appearing on all pages, normalizes whitespace, and runs `extract_resume_sections` to identify candidate name, email, phone, Summary, Skills, Experience, Projects, Education, and Certifications.

---

## 7. Skill Extraction, TF-IDF, Cosine Similarity & Matching Score
- **Skill Extraction:** Boundary-aware regex (`(?<![A-Za-z0-9_])alias(?![A-Za-z0-9_+#])`) maps aliases (`sklearn` &rarr; `Scikit-learn`, `postgres` &rarr; `PostgreSQL`, `k8s` &rarr; `Kubernetes`) across 7 categories (`Programming Languages`, `Frameworks`, `Databases`, `Tools`, `Cloud Platforms`, `Data Analysis`, `AI & Machine Learning`).
- **TF-IDF & Cosine Similarity:** `TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)` converts normalized resume and JD text into unigram+bigram vectors; `cosine_similarity` measures lexical alignment (`text_similarity`).
- **Keyword Coverage:** Ranks the top 12 JD terms by TF-IDF weight using a Pandas DataFrame and computes the percentage present in the resume (`keyword_coverage`).
- **Overall Score Formula:**
  $$\text{Overall Score} = 0.45 \times \text{Skill Coverage} + 0.30 \times \text{Keyword Coverage} + 0.25 \times \text{Text Similarity}$$

---

## 8. Recommendation Logic & Report Generation
- **Recommendations:** Grouped into **High**, **Medium**, and **Low** priority based on missing required skills, missing high-weight JD keywords, missing standard sections, lack of numeric context, and word count. Never fabricates qualifications and explicitly advises adding skills only if the candidate has real experience.
- **Reports:** `generate_pdf_report` uses PyMuPDF to draw a Void & Ember header banner, wrap text cleanly across A4 pages, and include all score breakdowns, skills, keywords, recommendations, and an explicit non-ATS disclaimer.

---

## 9. Security & Testing
- **Security:** PBKDF2-SHA256 hashing, per-session CSRF tokens (`secrets.compare_digest`), HTTP-only `SameSite=Lax` cookies, `secure_filename` + UUID prefixing, private upload/report folders outside `static/`, and `AND user_id = ?` ownership checks on every DB query.
- **Testing:** Automated Pytest suite covering PDF validation, multi-page section extraction, skill boundaries, JD parsing, relational CRUD, auth validation, CSRF/protected routes, cross-user isolation, and PDF report downloads.

---

## 10. Limitations & Future Enhancements
- **Limitations:** Image-only scanned PDFs require OCR (not included); TF-IDF matches lexical unigrams/bigrams rather than deep semantic synonyms; password recovery requires an external SMTP provider (not configured).
- **Future Enhancements:** Optional OCR fallback, sentence-transformer semantic similarity, SMTP-backed password reset, and side-by-side resume version diffing.

---

## 11. 25+ Technical Interview Questions & Answers

1. **Q: How does RESUMEIQ calculate the overall matching score?**
   **A:** It combines three transparent metrics: 45% Skill Coverage (matched vs. total JD skills), 30% Keyword Coverage (top 12 JD TF-IDF terms present in the resume), and 25% Text Similarity (TF-IDF cosine similarity).
2. **Q: Why use TF-IDF with `sublinear_tf=True`?**
   **A:** Sublinear TF (`1 + log(tf)`) dampens repeated terms so stuffing the same keyword many times does not artificially inflate the similarity score.
3. **Q: Why include bigrams (`ngram_range=(1, 2)`) in `TfidfVectorizer`?**
   **A:** Technical concepts like `machine learning`, `rest apis`, and `cosine similarity` carry meaning as two-word phrases that single words alone would split.
4. **Q: Why use Cosine Similarity instead of Euclidean distance?**
   **A:** Cosine similarity measures the angle between vectors rather than magnitude, making it fair when comparing a 2-page resume against a shorter job description.
5. **Q: How do you prevent short skills like `C` or `R` from matching inside ordinary words?**
   **A:** By using explicit multi-word aliases (`c language`, `r programming`) and custom negative lookaround regex boundaries that still preserve symbols like `C++` and `C#`.
6. **Q: How does your PDF extractor handle scanned image-only PDFs?**
   **A:** PyMuPDF extracts embedded text; if fewer than 10 words are found, it raises a clear `ValueError` stating text could not be extracted and OCR is not performed, rather than failing silently.
7. **Q: How do you handle repeated headers/footers in multi-page PDFs?**
   **A:** Lines appearing across every page of a multi-page document (under 80 characters) are filtered out before section parsing.
8. **Q: How do you separate required vs. preferred skills in a job description?**
   **A:** `analyze_job_description` searches for headings like `Preferred Skills` or `Nice to Have` and extracts skills separately before combining them for overall coverage.
9. **Q: How are user passwords stored securely?**
   **A:** Using `werkzeug.security.generate_password_hash` with `pbkdf2:sha256` and 16-byte random salts. Plaintext passwords are never stored or logged.
10. **Q: How do you prevent Cross-Site Request Forgery (CSRF)?**
    **A:** A cryptographically random token is stored in the user's Flask session and validated via `secrets.compare_digest` on all state-changing `POST` and `DELETE` requests (via form input or `X-CSRF-Token` header).
11. **Q: How do you prevent one user from viewing another user's analysis by changing `/results/1` to `/results/2`?**
    **A:** Every database query for resumes, analyses, and reports includes `WHERE id = ? AND user_id = ?` using the authenticated `session["user_id"]`, returning HTTP 404 if not owned by the caller.
12. **Q: Why store uploaded PDFs outside `static/`?**
    **A:** Files in `static/` are publicly served by URL. Storing uploads in `instance/private_uploads/user_<id>/` with UUID-prefixed `secure_filename` ensures private documents are never exposed publicly.
13. **Q: How do you prevent browser Back button exposure after logout?**
    **A:** `@app.after_request` attaches `Cache-Control: no-store, no-cache, must-revalidate, max-age=0, private` and `Pragma: no-cache` on authenticated responses.
14. **Q: Why use `ON DELETE CASCADE` in SQLite?**
    **A:** With `PRAGMA foreign_keys = ON`, deleting a user or resume automatically cleans up dependent analyses and report records atomically, and the app also unlinks associated files on disk.
15. **Q: How did you migrate the schema safely from single-user to multi-user?**
    **A:** `init_db` inspects `PRAGMA table_info(analyses)` and, if `user_id` is absent, renames the legacy table to `analyses_legacy` before creating the new relational tables—preserving existing data.
16. **Q: Why didn't you include a fake "Forgot Password" email confirmation?**
    **A:** Without a configured SMTP/email provider, pretending a reset email was sent would be misleading. Authenticated users can securely change their password in `/profile` after verifying their current password.
17. **Q: What is the difference between Skill Coverage and Keyword Coverage?**
    **A:** Skill Coverage checks structured technical skills from the 7-domain dictionary; Keyword Coverage checks the top 12 weighted TF-IDF n-grams from the entire job description.
18. **Q: How does RESUMEIQ avoid fabricating candidate qualifications?**
    **A:** Section extraction only captures text actually present under recognized headings, and recommendations explicitly remind users to add missing skills only if they possess real experience.
19. **Q: What happens when a user uploads a corrupted or password-protected PDF?**
    **A:** PyMuPDF checks `doc.needs_pass` and catches open errors, converting them into user-friendly HTTP 400 JSON messages without crashing the server.
20. **Q: Why use Flask `session` cookies with `HttpOnly` and `SameSite=Lax`?**
    **A:** `HttpOnly` blocks JavaScript `document.cookie` access (mitigating XSS cookie theft), while `SameSite=Lax` helps protect against cross-site request leaks.
21. **Q: How does Pandas help in `analyzer.py`?**
    **A:** Pandas aligns feature names with resume and JD TF-IDF weights in a DataFrame so top JD terms can be sorted and compared cleanly.
22. **Q: How did you test cross-user data isolation?**
    **A:** Both in Pytest (`test_api.py`, `test_database.py`) and in headless Chrome E2E tests, where User 1 creates an analysis and User 2 attempts to access User 1's `/results/<id>`, `/api/analyses/<id>`, and PDF report—verifying HTTP 404.
23. **Q: How do you handle file size limits?**
    **A:** `MAX_CONTENT_LENGTH = 5 * 1024 * 1024` (5 MB) is enforced by Flask, with an `@app.errorhandler(413)` returning a clean JSON error.
24. **Q: How is the downloadable PDF report generated?**
    **A:** `report_generator.py` builds an A4 document in memory with PyMuPDF, formats the Void & Ember header, wraps text across pages, records the file reference in `reports`, and streams it via `send_file`.
25. **Q: How would you scale RESUMEIQ for production?**
    **A:** Migrate SQLite to PostgreSQL, store private uploads in S3-compatible object storage with signed URLs, run Flask behind Gunicorn + Nginx with `SESSION_COOKIE_SECURE=true`, and add Redis-backed rate limiting.

---

## 12. ATS-Friendly Resume Bullet Points

- **Built a multi-user AI resume analysis platform (`RESUMEIQ`)** using Python, Flask, PyMuPDF, Scikit-learn, Pandas, and SQLite with PBKDF2-SHA256 authentication, CSRF protection, and strict per-user data isolation.
- **Engineered an end-to-end NLP matching pipeline** combining TF-IDF (unigrams/bigrams) cosine similarity, 7-domain canonical skill extraction, and keyword coverage scoring to generate prioritized improvement recommendations and downloadable PDF reports.
- **Validated reliability and security** with 9 automated Pytest unit/integration suites and 2-user end-to-end browser verification covering PDF error handling, cross-account access control, and responsive layouts.
