"""
Routes package initializer for ResumeAI.

Exports all Blueprints so `app/__init__.py` can import and register them
from one clean place:
- `web_bp`    -> HTML website routes (`/`)
- `api_bp`    -> core JSON API routes (`/api/health`)
- `resume_bp` -> resume upload & extraction API routes (`/api/resume/...`)
- `job_bp`    -> future job API routes (`/api/jobs/...`)
"""

from app.routes.web import web_bp
from app.routes.api import api_bp
from app.routes.resume_api import resume_bp
from app.routes.job_api import job_bp

__all__ = ["web_bp", "api_bp", "resume_bp", "job_bp"]
