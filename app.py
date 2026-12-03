"""Flask web application for RESUMEIQ — Authenticated AI Resume Analyzer."""

import io
import os
import uuid
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import secure_filename

from config import Config
from src.analyzer import analyze_resume_against_jd
from src.database import (
    clear_analyses_for_user,
    create_user,
    delete_analysis_for_user,
    delete_resume_for_user,
    delete_user_account,
    get_analysis_for_user,
    get_resume_for_user,
    get_user_auth_by_id,
    get_user_by_email,
    get_user_by_id,
    init_db,
    list_analyses_for_user,
    list_jds_for_user,
    list_reports_for_user,
    list_resumes_for_user,
    save_analysis,
    save_job_description,
    save_report,
    save_resume,
    update_user_name,
    update_user_password,
)
from src.pdf_extractor import extract_text_from_pdf_bytes, extract_text_from_pdf_path
from src.report_generator import generate_markdown_report, generate_pdf_report
from src.security import (
    get_or_create_csrf_token,
    hash_password,
    login_required,
    validate_csrf_request,
    validate_email,
    verify_password,
)
from src.skill_extractor import get_taxonomy_summary


def _safe_unlink(path_str: str | None) -> None:
    """Remove a private file if it exists on disk."""
    if not path_str:
        return
    try:
        p = Path(path_str)
        if p.exists() and p.is_file():
            p.unlink()
    except OSError:
        pass


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    db_path = Path(app.config["DATABASE_PATH"])
    upload_folder = Path(app.config["UPLOAD_FOLDER"])
    report_folder = Path(app.config["REPORT_FOLDER"])
    upload_folder.mkdir(parents=True, exist_ok=True)
    report_folder.mkdir(parents=True, exist_ok=True)
    init_db(db_path)

    def _allowed_file(filename: str) -> bool:
        return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]

    def _current_user() -> dict[str, Any] | None:
        uid = session.get("user_id")
        if not uid:
            return None
        return get_user_by_id(Path(app.config["DATABASE_PATH"]), int(uid))

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": get_or_create_csrf_token,
            "current_user": _current_user(),
        }

    @app.before_request
    def enforce_csrf():
        if request.endpoint == "favicon":
            return None
        validate_csrf_request()
        return None

    @app.after_request
    def apply_security_headers(response):
        # Prevent browser back-button caching of private authenticated pages
        if session.get("user_id") or request.path not in {"/", "/signin", "/signup"}:
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0, private"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        return response

    # ------------------------------------------------------------------
    # Public & Authentication Routes
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        return render_template("landing.html", active_page="landing")

    @app.route("/signup", methods=["GET", "POST"])
    def signup():
        if session.get("user_id"):
            return redirect(url_for("workspace"))

        if request.method == "GET":
            return render_template("signup.html", active_page="signup")

        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        error = None
        if not full_name or len(full_name) < 2:
            error = "Please enter your full name (at least 2 characters)."
        elif not validate_email(email):
            error = "Please enter a valid email address."
        elif len(password) < 8:
            error = "Password must be at least 8 characters long."
        elif password != confirm_password:
            error = "Password and confirmation password do not match."
        elif get_user_by_email(Path(app.config["DATABASE_PATH"]), email):
            error = "An account with this email address already exists."

        if error:
            return render_template(
                "signup.html",
                active_page="signup",
                error=error,
                form_data={"full_name": full_name, "email": email},
            ), 400

        user_id = create_user(
            Path(app.config["DATABASE_PATH"]),
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
        )
        session.clear()
        session.permanent = True
        session["user_id"] = user_id
        get_or_create_csrf_token()
        return redirect(url_for("workspace"))

    @app.route("/signin", methods=["GET", "POST"])
    def signin():
        if session.get("user_id"):
            return redirect(url_for("workspace"))

        if request.method == "GET":
            return render_template("signin.html", active_page="signin")

        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = get_user_by_email(Path(app.config["DATABASE_PATH"]), email) if email else None
        if not user or not verify_password(password, user["password_hash"]):
            return render_template(
                "signin.html",
                active_page="signin",
                error="Invalid email address or password.",
                form_data={"email": email},
            ), 401

        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        get_or_create_csrf_token()
        next_url = request.args.get("next") or ""
        if next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect(url_for("workspace"))

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        resp = redirect(url_for("index"))
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return resp

    # ------------------------------------------------------------------
    # Authenticated Workspace Pages
    # ------------------------------------------------------------------
    @app.route("/workspace")
    @login_required
    def workspace():
        uid = int(session["user_id"])
        db = Path(app.config["DATABASE_PATH"])
        analyses = list_analyses_for_user(db, uid, limit=20)
        resumes = list_resumes_for_user(db, uid, limit=10)
        jds = list_jds_for_user(db, uid, limit=10)
        avg_score = (
            round(sum(a["overall_score"] for a in analyses) / len(analyses), 1)
            if analyses
            else 0.0
        )
        best_score = max((a["overall_score"] for a in analyses), default=0.0)
        return render_template(
            "workspace.html",
            active_page="workspace",
            analyses=analyses,
            resumes=resumes,
            jds=jds,
            avg_score=avg_score,
            best_score=best_score,
        )

    @app.route("/analyze")
    @login_required
    def analyze_page():
        uid = int(session["user_id"])
        resumes = list_resumes_for_user(Path(app.config["DATABASE_PATH"]), uid, limit=20)
        return render_template("analyze.html", active_page="analyze", saved_resumes=resumes)

    @app.route("/results")
    @login_required
    def results_latest():
        uid = int(session["user_id"])
        analyses = list_analyses_for_user(Path(app.config["DATABASE_PATH"]), uid, limit=1)
        if analyses:
            return redirect(url_for("results_page", analysis_id=analyses[0]["id"]))
        return render_template("results.html", active_page="results", analysis=None)

    @app.route("/results/<int:analysis_id>")
    @login_required
    def results_page(analysis_id: int):
        uid = int(session["user_id"])
        record = get_analysis_for_user(Path(app.config["DATABASE_PATH"]), analysis_id, uid)
        if not record:
            return render_template("results.html", active_page="results", analysis=None), 404
        return render_template("results.html", active_page="results", analysis=record)

    @app.route("/history")
    @login_required
    def history_page():
        uid = int(session["user_id"])
        analyses = list_analyses_for_user(Path(app.config["DATABASE_PATH"]), uid, limit=100)
        return render_template("history.html", active_page="history", analyses=analyses)

    @app.route("/skills")
    @login_required
    def skills_page():
        uid = int(session["user_id"])
        db = Path(app.config["DATABASE_PATH"])
        analyses = list_analyses_for_user(db, uid, limit=25)
        selected_id = request.args.get("analysis_id", type=int)
        selected = (
            get_analysis_for_user(db, selected_id, uid)
            if selected_id
            else (analyses[0] if analyses else None)
        )
        return render_template(
            "skills.html",
            active_page="skills",
            analyses=analyses,
            selected_analysis=selected,
            taxonomy=get_taxonomy_summary(),
        )

    @app.route("/reports")
    @login_required
    def reports_page():
        uid = int(session["user_id"])
        db = Path(app.config["DATABASE_PATH"])
        analyses = list_analyses_for_user(db, uid, limit=50)
        reports = list_reports_for_user(db, uid, limit=50)
        return render_template(
            "reports.html",
            active_page="reports",
            analyses=analyses,
            reports=reports,
        )

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile_page():
        uid = int(session["user_id"])
        db = Path(app.config["DATABASE_PATH"])
        message = None
        error = None

        if request.method == "POST":
            action = request.form.get("action", "")
            if action == "update_name":
                new_name = (request.form.get("full_name") or "").strip()
                if len(new_name) < 2:
                    error = "Full name must be at least 2 characters."
                else:
                    update_user_name(db, uid, new_name)
                    message = "Profile name updated."
            elif action == "change_password":
                current_pw = request.form.get("current_password") or ""
                new_pw = request.form.get("new_password") or ""
                confirm_pw = request.form.get("confirm_password") or ""
                auth_user = get_user_auth_by_id(db, uid)
                if not auth_user or not verify_password(current_pw, auth_user["password_hash"]):
                    error = "Current password is incorrect."
                elif len(new_pw) < 8:
                    error = "New password must be at least 8 characters long."
                elif new_pw != confirm_pw:
                    error = "New password and confirmation do not match."
                else:
                    update_user_password(db, uid, hash_password(new_pw))
                    message = "Password updated securely."
            elif action == "delete_account":
                confirm_word = (request.form.get("confirm_delete") or "").strip()
                if confirm_word != "DELETE":
                    error = "Type DELETE in uppercase to confirm account removal."
                else:
                    refs = delete_user_account(db, uid)
                    for path_list in refs.values():
                        for p in path_list:
                            _safe_unlink(p)
                    session.clear()
                    return redirect(url_for("index"))

        user = get_user_by_id(db, uid)
        analyses = list_analyses_for_user(db, uid, limit=20)
        resumes = list_resumes_for_user(db, uid, limit=50)
        return render_template(
            "profile.html",
            active_page="profile",
            user=user,
            analyses=analyses,
            resumes=resumes,
            message=message,
            error=error,
        )

    @app.route("/settings")
    @login_required
    def settings_page():
        uid = int(session["user_id"])
        db = Path(app.config["DATABASE_PATH"])
        analyses = list_analyses_for_user(db, uid, limit=100)
        resumes = list_resumes_for_user(db, uid, limit=100)
        return render_template(
            "settings.html",
            active_page="settings",
            analyses_count=len(analyses),
            resumes_count=len(resumes),
        )

    @app.route("/favicon.ico")
    def favicon():
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
            "<rect width='64' height='64' rx='12' fill='#FF4500'/>"
            "<text x='50%' y='54%' dominant-baseline='middle' text-anchor='middle' "
            "fill='#050505' font-family='serif' font-weight='700' font-size='28'>RQ</text></svg>"
        )
        return svg, 200, {"Content-Type": "image/svg+xml"}

    # ------------------------------------------------------------------
    # Authenticated & Public API Routes
    # ------------------------------------------------------------------
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok"})

    @app.route("/api/taxonomy", methods=["GET"])
    @login_required
    def taxonomy():
        return jsonify({"categories": get_taxonomy_summary()})

    @app.route("/api/sample-data", methods=["GET"])
    @login_required
    def sample_data():
        sample_pdf = Path(app.root_path) / "samples" / "sample_resume.pdf"
        sample_jd = Path(app.root_path) / "samples" / "sample_job_description.txt"
        if not sample_pdf.exists() or not sample_jd.exists():
            return jsonify({"error": "Sample files are unavailable."}), 404
        return jsonify(
            {
                "resume_filename": sample_pdf.name,
                "job_title": "AI / ML Engineer (Entry Level)",
                "company_name": "NovaTech Labs",
                "job_description": sample_jd.read_text(encoding="utf-8"),
            }
        )

    @app.route("/api/sample-resume.pdf", methods=["GET"])
    @login_required
    def download_sample_resume():
        sample_pdf = Path(app.root_path) / "samples" / "sample_resume.pdf"
        if not sample_pdf.exists():
            return jsonify({"error": "Sample resume PDF not found."}), 404
        return send_file(
            sample_pdf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="sample_resume.pdf",
        )

    @app.route("/api/extract-preview", methods=["POST"])
    @login_required
    def extract_preview():
        use_sample = request.form.get("use_sample", "false").lower() == "true"
        try:
            if use_sample:
                sample_pdf = Path(app.root_path) / "samples" / "sample_resume.pdf"
                if not sample_pdf.exists():
                    return jsonify({"error": "Sample resume PDF not found."}), 404
                extracted = extract_text_from_pdf_path(sample_pdf)
                filename = sample_pdf.name
            else:
                uploaded = request.files.get("resume")
                if not uploaded or not uploaded.filename:
                    return jsonify({"error": "Please select a PDF resume file."}), 400
                filename = secure_filename(uploaded.filename)
                if not _allowed_file(filename):
                    return jsonify({"error": "Only PDF files (.pdf) are supported."}), 400
                extracted = extract_text_from_pdf_bytes(uploaded.read())

            preview = extracted.text[:1600] + ("..." if len(extracted.text) > 1600 else "")
            return jsonify(
                {
                    "filename": filename,
                    "page_count": extracted.page_count,
                    "word_count": extracted.word_count,
                    "sections": extracted.sections,
                    "preview": preview,
                }
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except Exception:
            return jsonify({"error": "Unable to preview this PDF document."}), 500

    @app.route("/api/analyze", methods=["POST"])
    @login_required
    def analyze():
        uid = int(session["user_id"])
        db = Path(app.config["DATABASE_PATH"])
        use_sample = request.form.get("use_sample", "false").lower() == "true"
        reuse_resume_id = request.form.get("resume_id", type=int)
        job_title = (request.form.get("job_title") or "Target Role").strip()
        company_name = (request.form.get("company_name") or "").strip()
        job_description = request.form.get("job_description") or ""

        try:
            user_upload_dir = Path(app.config["UPLOAD_FOLDER"]) / f"user_{uid}"
            user_upload_dir.mkdir(parents=True, exist_ok=True)

            if reuse_resume_id:
                existing_resume = get_resume_for_user(db, reuse_resume_id, uid)
                if not existing_resume:
                    return jsonify({"error": "Selected resume was not found."}), 404
                text_path = Path(existing_resume["extracted_text_reference"])
                if not text_path.exists():
                    return jsonify({"error": "Stored resume text could not be located."}), 404
                resume_text = text_path.read_text(encoding="utf-8")
                filename = existing_resume["original_filename"]
                page_count = existing_resume["page_count"]
                sections = existing_resume["extracted_sections"]
                resume_id = existing_resume["id"]
            else:
                if use_sample:
                    sample_pdf = Path(app.root_path) / "samples" / "sample_resume.pdf"
                    if not sample_pdf.exists():
                        return jsonify({"error": "Sample resume PDF not found on server."}), 404
                    pdf_bytes = sample_pdf.read_bytes()
                    filename = sample_pdf.name
                else:
                    uploaded = request.files.get("resume")
                    if not uploaded or not uploaded.filename:
                        return jsonify({"error": "Please select a PDF resume file to upload."}), 400
                    filename = secure_filename(uploaded.filename)
                    if not _allowed_file(filename):
                        return jsonify({"error": "Only PDF files (.pdf) are supported."}), 400
                    pdf_bytes = uploaded.read()

                extracted = extract_text_from_pdf_bytes(pdf_bytes)
                resume_text = extracted.text
                page_count = extracted.page_count
                sections = extracted.sections

                stored_name = f"{uuid.uuid4().hex}_{filename}"
                pdf_dest = user_upload_dir / stored_name
                txt_dest = user_upload_dir / f"{stored_name}.txt"
                pdf_dest.write_bytes(pdf_bytes)
                txt_dest.write_text(resume_text, encoding="utf-8")

                resume_id = save_resume(
                    db_path=db,
                    user_id=uid,
                    original_filename=filename,
                    stored_filename=stored_name,
                    file_reference=str(pdf_dest),
                    extracted_text_reference=str(txt_dest),
                    page_count=page_count,
                    word_count=extracted.word_count,
                    extracted_sections=sections,
                    processing_status="processed",
                )

            result = analyze_resume_against_jd(
                resume_text=resume_text,
                job_description=job_description,
                resume_filename=filename,
                resume_page_count=page_count,
                job_title=job_title,
                company_name=company_name,
                sections=sections,
                weights=app.config["MATCH_WEIGHTS"],
            )

            jd_id = save_job_description(
                db_path=db,
                user_id=uid,
                job_title=result["job_title"],
                company_name=result["company_name"],
                job_description=result["job_description"],
            )
            analysis_id = save_analysis(
                db_path=db,
                user_id=uid,
                resume_id=resume_id,
                job_description_id=jd_id,
                result=result,
            )
            saved = get_analysis_for_user(db, analysis_id, uid)
            return jsonify({"analysis": saved}), 201
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except Exception:
            return jsonify({"error": "Unable to complete resume analysis. Please verify your inputs."}), 500

    @app.route("/api/history", methods=["GET"])
    @login_required
    def history():
        uid = int(session["user_id"])
        records = list_analyses_for_user(Path(app.config["DATABASE_PATH"]), uid)
        return jsonify({"analyses": records})

    @app.route("/api/analyses/<int:analysis_id>", methods=["GET"])
    @login_required
    def get_single_analysis(analysis_id: int):
        uid = int(session["user_id"])
        record = get_analysis_for_user(Path(app.config["DATABASE_PATH"]), analysis_id, uid)
        if not record:
            return jsonify({"error": "Analysis record not found."}), 404
        return jsonify({"analysis": record})

    @app.route("/api/analyses/<int:analysis_id>", methods=["DELETE"])
    @login_required
    def remove_analysis(analysis_id: int):
        uid = int(session["user_id"])
        report_refs = delete_analysis_for_user(Path(app.config["DATABASE_PATH"]), analysis_id, uid)
        if report_refs is None:
            return jsonify({"error": "Analysis record not found."}), 404
        for ref in report_refs:
            _safe_unlink(ref)
        return jsonify({"deleted": True, "id": analysis_id})

    @app.route("/api/analyses/clear", methods=["DELETE"])
    @login_required
    def clear_analyses():
        uid = int(session["user_id"])
        removed = clear_analyses_for_user(Path(app.config["DATABASE_PATH"]), uid)
        return jsonify({"cleared": True, "removed_count": removed})

    @app.route("/api/resumes/<int:resume_id>", methods=["DELETE"])
    @login_required
    def remove_resume(resume_id: int):
        uid = int(session["user_id"])
        refs = delete_resume_for_user(Path(app.config["DATABASE_PATH"]), resume_id, uid)
        if not refs:
            return jsonify({"error": "Resume not found."}), 404
        _safe_unlink(refs.get("file_reference"))
        _safe_unlink(refs.get("extracted_text_reference"))
        for r in refs.get("report_files", []):
            _safe_unlink(r)
        return jsonify({"deleted": True, "id": resume_id})

    @app.route("/api/analyses/<int:analysis_id>/report", methods=["GET"])
    @login_required
    def download_report(analysis_id: int):
        uid = int(session["user_id"])
        db = Path(app.config["DATABASE_PATH"])
        record = get_analysis_for_user(db, analysis_id, uid)
        if not record:
            return jsonify({"error": "Analysis record not found."}), 404

        fmt = request.args.get("format", "pdf").lower()
        safe_title = secure_filename(record["job_title"] or "resume_analysis") or "resume_analysis"

        if fmt == "pdf":
            pdf_bytes = generate_pdf_report(record)
            user_rep_dir = Path(app.config["REPORT_FOLDER"]) / f"user_{uid}"
            user_rep_dir.mkdir(parents=True, exist_ok=True)
            rep_path = user_rep_dir / f"{safe_title}_report_{analysis_id}.pdf"
            rep_path.write_bytes(pdf_bytes)
            save_report(db, uid, analysis_id, str(rep_path))
            return send_file(
                io.BytesIO(pdf_bytes),
                mimetype="application/pdf",
                as_attachment=True,
                download_name=f"{safe_title}_report_{analysis_id}.pdf",
            )
        if fmt in {"md", "markdown"}:
            md_text = generate_markdown_report(record)
            return send_file(
                io.BytesIO(md_text.encode("utf-8")),
                mimetype="text/markdown; charset=utf-8",
                as_attachment=True,
                download_name=f"{safe_title}_report_{analysis_id}.md",
            )
        return jsonify({"error": "Unsupported report format. Use 'pdf' or 'md'."}), 400

    @app.errorhandler(413)
    def file_too_large(_error):
        return jsonify({"error": "Uploaded PDF exceeds the 5 MB file size limit."}), 413

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=False)
