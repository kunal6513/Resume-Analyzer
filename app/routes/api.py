"""
Core REST API Blueprint for ResumeAI.

All endpoints in this Blueprint live under the `/api` URL prefix
and return JSON responses.
"""

from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/health", methods=["GET"])
def api_health():
    """
    Health-check API endpoint.

    Returns basic service status, active environment, and UTC timestamp
    so developers or monitoring tools can confirm the backend is alive.
    """
    return jsonify(
        {
            "status": "ok",
            "service": current_app.config.get("APP_NAME", "ResumeAI"),
            "environment": current_app.config.get("ENV", "development"),
            "phase": current_app.config.get("APP_PHASE"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    ), 200
