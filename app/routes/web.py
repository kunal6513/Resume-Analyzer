"""
Website (HTML page) routes Blueprint for ResumeAI.

Keeps browser-facing HTML page routes separate from JSON API routes.
"""

from flask import Blueprint, jsonify, render_template, current_app

web_bp = Blueprint("web", __name__)


@web_bp.route("/")
def index():
    """Render the main ResumeAI landing page."""
    return render_template("index.html")


@web_bp.route("/health")
def legacy_health():
    """
    Backward-compatible health endpoint kept from earlier phases.
    Prefer `GET /api/health` for API clients.
    """
    return jsonify(
        {
            "project": current_app.config.get("APP_NAME", "ResumeAI"),
            "status": "ok",
            "phase": current_app.config.get("APP_PHASE"),
            "api_health": "/api/health",
        }
    )
