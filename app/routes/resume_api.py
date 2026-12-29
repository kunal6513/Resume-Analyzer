"""
Resume API Blueprint for ResumeAI.

Provides `POST /api/resume/upload` to validate a PDF resume in memory
and return extracted text with basic non-sensitive metadata as JSON.

Privacy & Security:
- Uploaded files are processed strictly in memory and never saved to disk.
- Extracted resume contents and personal info are never written to logs.
- Server filesystem paths are never included in API responses.
"""

from flask import Blueprint, current_app, jsonify, request
from werkzeug.utils import secure_filename

from app.services.pdf_service import PDFProcessingError, extract_pdf_text
from app.services.resume_service import parse_resume_text
from app.services.ai_service import (
    AIAnalysisError,
    analyze_resume_with_ai,
    compute_ats_heuristic_score,
)

MAX_RESUME_TEXT_LENGTH = 200_000  # Safety cap for rule-based parsing input

resume_bp = Blueprint("resume_api", __name__, url_prefix="/api/resume")

ALLOWED_MIME_TYPES = {
    "",
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
}


def _has_allowed_extension(filename):
    """Return True if the filename ends with an allowed extension (`.pdf`)."""
    if "." not in filename:
        return False
    extension = filename.rsplit(".", 1)[1].lower()
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"pdf"})
    return extension in allowed


@resume_bp.route("/upload", methods=["POST"])
def upload_resume():
    """
    Validate an uploaded PDF resume in memory and extract its text.

    Expects `multipart/form-data` with a file field named `resume` (or `file`).
    """
    # Accept either `resume` (used by our HTML form) or `file` (common API convention)
    uploaded_file = request.files.get("resume") or request.files.get("file")

    if uploaded_file is None or not uploaded_file.filename:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Missing File",
                    "error_code": "MISSING_FILE",
                    "message": "Please select a PDF resume file to upload.",
                }
            ),
            400,
        )

    # Sanitize filename for safe display only (never used as a disk path)
    safe_name = secure_filename(uploaded_file.filename)
    if not safe_name or not _has_allowed_extension(safe_name):
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Invalid File Format",
                    "error_code": "INVALID_EXTENSION",
                    "message": "Only PDF files (.pdf) are accepted.",
                }
            ),
            400,
        )

    # Basic MIME check (content signature is still verified in pdf_service)
    content_type = (uploaded_file.mimetype or "").lower().strip()
    if content_type not in ALLOWED_MIME_TYPES:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Invalid File Type",
                    "error_code": "INVALID_MIME_TYPE",
                    "message": "Only valid PDF documents are accepted.",
                }
            ),
            400,
        )

    max_size_bytes = current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)

    try:
        # Read strictly into memory with a hard upper bound (max + 1 byte)
        pdf_bytes = uploaded_file.stream.read(max_size_bytes + 1)

        if len(pdf_bytes) > max_size_bytes:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error": "File Too Large",
                        "error_code": "FILE_TOO_LARGE",
                        "message": "Uploaded file exceeds the 5 MB maximum size limit.",
                    }
                ),
                413,
            )

        result = extract_pdf_text(pdf_bytes, max_size_bytes=max_size_bytes)

        return (
            jsonify(
                {
                    "status": "success",
                    "message": "PDF uploaded and text extracted successfully.",
                    "filename": safe_name,
                    "metadata": result["metadata"],
                    "extracted_text": result["text"],
                }
            ),
            200,
        )

    except PDFProcessingError as exc:
        payload = {
            "status": "error",
            "error": "PDF Processing Failed",
            "error_code": exc.error_code,
            "message": exc.message,
        }
        if exc.details:
            payload["details"] = exc.details
        return jsonify(payload), exc.status_code

    except Exception as exc:
        # Log only the exception class name — never log file contents or personal data
        current_app.logger.error(
            "Unexpected error during PDF upload processing (%s)", type(exc).__name__
        )
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Internal Server Error",
                    "error_code": "UPLOAD_ERROR",
                    "message": "An unexpected error occurred while processing the PDF.",
                }
            ),
            500,
        )


@resume_bp.route("/extract", methods=["POST"])
def extract_resume_info():
    """
    Extract structured resume information and skills from previously extracted PDF text.

    Expects JSON body: `{"text": "<extracted resume text>"}`.
    Uses transparent rule-based Python extraction (no AI APIs).
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Invalid Request",
                    "error_code": "INVALID_JSON",
                    "message": "Request body must be valid JSON containing a 'text' field.",
                }
            ),
            400,
        )

    raw_text = payload.get("text")
    if not isinstance(raw_text, str) or not raw_text.strip():
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Missing Resume Text",
                    "error_code": "MISSING_TEXT",
                    "message": "Please provide non-empty extracted resume text to parse.",
                }
            ),
            400,
        )

    if len(raw_text) > MAX_RESUME_TEXT_LENGTH:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Text Too Large",
                    "error_code": "TEXT_TOO_LARGE",
                    "message": "Resume text exceeds the maximum supported length for extraction.",
                }
            ),
            413,
        )

    try:
        structured_data = parse_resume_text(raw_text)
        return (
            jsonify(
                {
                    "status": "success",
                    "message": "Structured resume information extracted successfully.",
                    "data": structured_data,
                }
            ),
            200,
        )
    except ValueError as exc:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Validation Error",
                    "error_code": "INVALID_TEXT",
                    "message": str(exc),
                }
            ),
            400,
        )
    except Exception as exc:
        # Never log resume contents or personal details
        current_app.logger.error(
            "Unexpected error during resume info extraction (%s)", type(exc).__name__
        )
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Internal Server Error",
                    "error_code": "EXTRACTION_ERROR",
                    "message": "An unexpected error occurred while extracting resume information.",
                }
            ),
            500,
        )


@resume_bp.route("/analyze", methods=["POST"])
def analyze_resume():
    """
    Analyze extracted resume text using the Groq API combined with
    a transparent, deterministic ATS-style heuristic score.

    Expects JSON body: `{"text": "<extracted resume text>"}`.
    Never logs personal resume data or exposes the server API key.
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Invalid Request",
                    "error_code": "INVALID_JSON",
                    "message": "Request body must be valid JSON containing a 'text' field.",
                }
            ),
            400,
        )

    raw_text = payload.get("text")
    if not isinstance(raw_text, str) or not raw_text.strip():
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Missing Resume Text",
                    "error_code": "MISSING_TEXT",
                    "message": "Please extract PDF resume text before running AI analysis.",
                }
            ),
            400,
        )

    if len(raw_text) > MAX_RESUME_TEXT_LENGTH:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Text Too Large",
                    "error_code": "TEXT_TOO_LARGE",
                    "message": "Resume text exceeds the maximum supported length for analysis.",
                }
            ),
            413,
        )

    try:
        # Step 1: Deterministic rule-based parsing & transparent heuristic score
        parsed_resume = parse_resume_text(raw_text)
        ats_heuristic = compute_ats_heuristic_score(raw_text, parsed_resume)

        # Step 2: Real Groq API analysis (key read strictly server-side)
        ai_result = analyze_resume_with_ai(
            resume_text=raw_text,
            api_key=current_app.config.get("GROQ_API_KEY"),
            model=current_app.config.get("GROQ_MODEL"),
            timeout=current_app.config.get("GROQ_TIMEOUT_SECONDS", 60.0),
            max_retries=current_app.config.get("GROQ_MAX_RETRIES", 2),
        )

        return (
            jsonify(
                {
                    "status": "success",
                    "message": "AI resume analysis completed successfully.",
                    "model": ai_result["model"],
                    "ats_heuristic": ats_heuristic,
                    "analysis": ai_result["analysis"],
                }
            ),
            200,
        )
    except AIAnalysisError as exc:
        # Log only safe error metadata (never resume text, personal info, or API secrets)
        if exc.diagnostic:
            current_app.logger.warning(
                "AI resume analysis failed with code=%s status=%s (%s)",
                exc.error_code,
                exc.status_code,
                exc.diagnostic,
            )
        else:
            current_app.logger.warning(
                "AI resume analysis failed with code=%s status=%s",
                exc.error_code,
                exc.status_code,
            )
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "AI Analysis Failed",
                    "error_code": exc.error_code,
                    "message": exc.message,
                }
            ),
            exc.status_code,
        )
    except Exception as exc:
        current_app.logger.error(
            "Unexpected error during AI resume analysis (%s)", type(exc).__name__
        )
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Internal Server Error",
                    "error_code": "ANALYSIS_ERROR",
                    "message": "An unexpected error occurred while analyzing the resume.",
                }
            ),
            500,
        )
