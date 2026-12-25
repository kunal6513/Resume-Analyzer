"""
Application package initializer for ResumeAI.

Uses the Flask Application Factory pattern (`create_app`), which keeps
configuration, blueprints, and error handlers cleanly separated and
makes future testing and feature phases easy to plug in.
"""

import os
from flask import Flask
from config import get_config
from app.errors import register_error_handlers


def create_app(config_class=None):
    """Create, configure, and return a Flask application instance."""
    app = Flask(__name__)

    # Load environment-aware configuration (development or production)
    active_config = config_class or get_config()
    app.config.from_object(active_config)

    # Require a real SECRET_KEY in production so secrets are never left unset
    if app.config.get("ENV") == "production" and not app.config.get("SECRET_KEY"):
        raise ValueError(
            "SECRET_KEY environment variable must be set when running in production."
        )

    # Ensure the uploads directory exists (used in future phases)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Register modular Blueprints (website routes separated from API routes)
    from app.routes import api_bp, job_bp, resume_bp, web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(job_bp)

    # Register centralized 404 and 500 error handlers
    register_error_handlers(app)

    # Apply lightweight standard security headers to all responses
    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        return response

    return app
