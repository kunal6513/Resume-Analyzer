"""
Centralized HTTP error handlers for ResumeAI.

Returns structured JSON errors for API requests (`/api/...` or clients
preferring JSON) and clean HTML error pages for normal browser requests.
"""

from flask import jsonify, render_template, request


def _wants_json_response():
    """Return True when the request targets the API or prefers JSON over HTML."""
    if request.path.startswith("/api/"):
        return True
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return (
        best == "application/json"
        and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]
    )


def register_error_handlers(app):
    """Attach 404 and 500 error handlers to the Flask application."""

    @app.errorhandler(404)
    def handle_not_found(error):
        """Handle missing routes and resources cleanly."""
        if _wants_json_response():
            return (
                jsonify(
                    {
                        "status": "error",
                        "error": "Not Found",
                        "message": "The requested API endpoint or resource does not exist.",
                        "path": request.path,
                    }
                ),
                404,
            )
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def handle_file_too_large(error):
        """Return a clear message when an uploaded file exceeds MAX_CONTENT_LENGTH (5 MB)."""
        if _wants_json_response():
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
        return "Uploaded file exceeds the 5 MB maximum size limit.", 413

    @app.errorhandler(500)
    def handle_internal_error(error):
        """Log unexpected server errors without leaking stack traces to clients."""
        app.logger.exception("Unhandled internal server error: %s", error)
        if _wants_json_response():
            return (
                jsonify(
                    {
                        "status": "error",
                        "error": "Internal Server Error",
                        "message": "An unexpected error occurred on the server.",
                    }
                ),
                500,
            )
        return render_template("errors/500.html"), 500
