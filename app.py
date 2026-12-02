"""Flask web application for AI Resume Analyzer and Job Matcher."""

import io
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.utils import secure_filename

from config import Config
from src.analyzer import analyze_resume_against_jd
from src.database import (
    delete_analysis,
    get_analysis,
    init_db,
    list_analyses,
    save_analysis,
)
from src.pdf_extractor import extract_text_from_pdf_bytes, extract_text_from_pdf_path
from src.report_generator import generate_markdown_report, generate_pdf_report
from src.skill_extractor import get_taxonomy_summary


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db_path = Path(app.config["DATABASE_PATH"])
    upload_folder = Path(app.config["UPLOAD_FOLDER"])
    upload_folder.mkdir(parents=True, exist_ok=True)
    init_db(db_path)

    def _allowed_file(filename: str) -> bool:
        return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/favicon.ico")
    def favicon():
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
            "<rect width='64' height='64' rx='14' fill='#4f46e5'/>"
            "<text x='50%' y='54%' dominant-baseline='middle' text-anchor='middle' "
            "fill='white' font-family='sans-serif' font-weight='700' font-size='28'>RQ</text></svg>"
        )
        return svg, 200, {"Content-Type": "image/svg+xml"}

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "ai-resume-analyzer"})

    @app.route("/api/taxonomy", methods=["GET"])
    def taxonomy():
        return jsonify({"categories": get_taxonomy_summary()})

    @app.route("/api/sample-data", methods=["GET"])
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
    def download_sample_resume():
        sample_pdf = Path(app.root_path) / "samples" / "sample_resume.pdf"
        if not sample_pdf.exists():
            return jsonify({"error": "Sample resume PDF not found."}), 404
        return send_file(sample_pdf, mimetype="application/pdf", as_attachment=True, download_name="sample_resume.pdf")

    @app.route("/api/analyze", methods=["POST"])
    def analyze():
        use_sample = request.form.get("use_sample", "false").lower() == "true"
        job_title = request.form.get("job_title", "Target Role")
        company_name = request.form.get("company_name", "")
        job_description = request.form.get("job_description", "")

        try:
            if use_sample:
                sample_pdf = Path(app.root_path) / "samples" / "sample_resume.pdf"
                if not sample_pdf.exists():
                    return jsonify({"error": "Sample resume PDF not found on server."}), 404
                extracted = extract_text_from_pdf_path(sample_pdf)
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

            result = analyze_resume_against_jd(
                resume_text=extracted.text,
                job_description=job_description,
                resume_filename=filename,
                resume_page_count=extracted.page_count,
                job_title=job_title,
                company_name=company_name,
            )
            analysis_id = save_analysis(Path(app.config["DATABASE_PATH"]), result)
            saved = get_analysis(Path(app.config["DATABASE_PATH"]), analysis_id)
            return jsonify({"analysis": saved}), 201
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except Exception as exc:
            return jsonify({"error": f"Failed to analyze resume: {exc}"}), 500

    @app.route("/api/history", methods=["GET"])
    def history():
        records = list_analyses(Path(app.config["DATABASE_PATH"]))
        return jsonify({"analyses": records})

    @app.route("/api/analyses/<int:analysis_id>", methods=["GET"])
    def get_single_analysis(analysis_id: int):
        record = get_analysis(Path(app.config["DATABASE_PATH"]), analysis_id)
        if not record:
            return jsonify({"error": "Analysis record not found."}), 404
        return jsonify({"analysis": record})

    @app.route("/api/analyses/<int:analysis_id>", methods=["DELETE"])
    def remove_analysis(analysis_id: int):
        deleted = delete_analysis(Path(app.config["DATABASE_PATH"]), analysis_id)
        if not deleted:
            return jsonify({"error": "Analysis record not found."}), 404
        return jsonify({"deleted": True, "id": analysis_id})

    @app.route("/api/analyses/<int:analysis_id>/report", methods=["GET"])
    def download_report(analysis_id: int):
        record = get_analysis(Path(app.config["DATABASE_PATH"]), analysis_id)
        if not record:
            return jsonify({"error": "Analysis record not found."}), 404

        fmt = request.args.get("format", "pdf").lower()
        safe_title = secure_filename(record["job_title"] or "resume_analysis") or "resume_analysis"

        if fmt == "pdf":
            pdf_bytes = generate_pdf_report(record)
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
    app.run(host="127.0.0.1", port=5001, debug=False)
