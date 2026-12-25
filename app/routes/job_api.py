"""
Job Description API Blueprint for ResumeAI.

Provides `POST /api/jobs/match` to compare an extracted resume against a
target job description using deterministic Python matching logic.

Privacy & Security:
- Runs strictly in memory without saving resumes or job descriptions to disk.
- Never logs resume text, personal information, job descriptions, or secrets.
- Works completely independently of OpenAI (no external API calls required).
"""

from flask import Blueprint, current_app, jsonify, request

from app.services.job_match_service import match_resume_to_job

MIN_JOB_DESCRIPTION_LENGTH = 30
MAX_JOB_DESCRIPTION_LENGTH = 20_000
MAX_RESUME_TEXT_LENGTH = 200_000

job_bp = Blueprint("job_api", __name__, url_prefix="/api/jobs")


@job_bp.route("/match", methods=["POST"])
def match_job():
    """
    Compare extracted resume data/text against a target job description.

    Expects JSON body:
    {
        "resume_text": "<extracted PDF text>",      # or "text"
        "job_description": "<pasted job text>",
        "parsed_resume": { ... }                    # optional Phase 5 result to reuse
    }
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Invalid Request",
                    "error_code": "INVALID_JSON",
                    "message": "Request body must be valid JSON containing 'resume_text' and 'job_description'.",
                }
            ),
            400,
        )

    resume_text = payload.get("resume_text")
    if resume_text is None:
        resume_text = payload.get("text")

    if not isinstance(resume_text, str) or not resume_text.strip():
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Missing Resume Data",
                    "error_code": "MISSING_RESUME_TEXT",
                    "message": "Please upload and extract your PDF resume before matching a job description.",
                }
            ),
            400,
        )

    if len(resume_text) > MAX_RESUME_TEXT_LENGTH:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Resume Text Too Large",
                    "error_code": "RESUME_TEXT_TOO_LARGE",
                    "message": "Resume text exceeds the maximum supported length for matching.",
                }
            ),
            413,
        )

    job_description = payload.get("job_description")
    if not isinstance(job_description, str) or not job_description.strip():
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Missing Job Description",
                    "error_code": "MISSING_JOB_DESCRIPTION",
                    "message": "Please paste a job description before running job matching.",
                }
            ),
            400,
        )

    trimmed_jd = job_description.strip()
    if len(trimmed_jd) < MIN_JOB_DESCRIPTION_LENGTH:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Job Description Too Short",
                    "error_code": "JOB_DESCRIPTION_TOO_SHORT",
                    "message": (
                        f"Job description is too short ({len(trimmed_jd)} characters). "
                        f"Please enter at least {MIN_JOB_DESCRIPTION_LENGTH} characters."
                    ),
                }
            ),
            400,
        )

    if len(trimmed_jd) > MAX_JOB_DESCRIPTION_LENGTH:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Job Description Too Large",
                    "error_code": "JOB_DESCRIPTION_TOO_LARGE",
                    "message": "Job description exceeds the maximum supported length (20,000 characters).",
                }
            ),
            413,
        )

    parsed_resume = payload.get("parsed_resume")
    if parsed_resume is not None and not isinstance(parsed_resume, dict):
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Invalid Resume Data",
                    "error_code": "INVALID_PARSED_RESUME",
                    "message": "'parsed_resume' must be a JSON object when provided.",
                }
            ),
            400,
        )

    try:
        result = match_resume_to_job(
            resume_text=resume_text,
            job_description=trimmed_jd,
            parsed_resume=parsed_resume,
        )
        return (
            jsonify(
                {
                    "status": "success",
                    "message": "Job description match completed successfully.",
                    "data": result,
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
                    "error_code": "INVALID_INPUT",
                    "message": str(exc),
                }
            ),
            400,
        )
    except Exception as exc:
        # Log only the exception class name — never resume or job text
        current_app.logger.error(
            "Unexpected error during job description matching (%s)", type(exc).__name__
        )
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Internal Server Error",
                    "error_code": "JOB_MATCH_ERROR",
                    "message": "An unexpected error occurred while matching the job description.",
                }
            ),
            500,
        )
