"""
Focused Phase 9 automated test suite for ResumeAI (uses stdlib unittest).

Covers PDF upload & validation, structured extraction, AI analysis (mocked —
never calls OpenAI or spends API credits), deterministic job matching,
error handlers, security headers, privacy checks, favicon, and frontend integrity.

Run with:
    python -m unittest discover -s tests -v
"""

import io
import json
import os
import pathlib
import re
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import MagicMock, patch

import httpx
import pymupdf
from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    RateLimitError,
)

from app import create_app
from app.services.ai_service import (
    AIAnalysisError,
    compute_ats_heuristic_score,
    validate_ai_analysis_payload,
)
from app.services.resume_service import parse_resume_text
from config import DevelopmentConfig, ProductionConfig

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent

FRESHER_RESUME = """Riya Patel
Bengaluru, Karnataka
riya.patel@example.com | +91 98765 11223
linkedin.com/in/riya-patel

SUMMARY
Fresher BCA (AI & DS) student seeking entry-level opportunities in Python backend development.

EDUCATION
BCA in Artificial Intelligence & Data Science
Example University, Bengaluru (2023 - 2026) | 2026

TECHNICAL SKILLS
Python, python, SQL, HTML5, CSS3, Flask, MySQL, Git, REST API

SOFT SKILLS
Communication, Problem Solving, Teamwork

WORK EXPERIENCE
Fresher
Looking for entry-level opportunities and internships.

PROJECTS
ResumeAI | Python, Flask, PyMuPDF
• Built an in-memory PDF resume analyzer and REST API endpoints.
• Reduced manual review time by 40% during testing.
"""

SAMPLE_JD = """Python Backend Developer Intern
Looking for a Python Backend Developer Intern to build REST API endpoints with Flask and MySQL.
Required skills: Python, Flask, SQL, MySQL, Git, REST API, Docker.
Soft skills: Communication, Problem Solving, Teamwork.
Responsibilities: Build backend services, testing, and debugging API responses.
"""


def _make_text_pdf(pages):
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((40, 40), text, fontsize=9)
    data = doc.tobytes()
    doc.close()
    return data


def _make_encrypted_pdf(text):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((40, 40), text, fontsize=9)
    data = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner-test-pw",
        user_pw="user-test-pw",
    )
    doc.close()
    return data


class TestResumeAI(unittest.TestCase):
    def setUp(self):
        self.app = create_app(DevelopmentConfig)
        self.client = self.app.test_client()
        self.uploads_dir = pathlib.Path(self.app.config["UPLOAD_FOLDER"])

    # ---------- 1. PDF Upload & Validation ----------
    def test_valid_single_and_multipage_pdf_not_stored(self):
        before = set(os.listdir(self.uploads_dir))

        pdf = _make_text_pdf([FRESHER_RESUME])
        resp = self.client.post(
            "/api/resume/upload",
            data={"resume": (io.BytesIO(pdf), "resume.pdf", "application/pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["metadata"]["page_count"], 1)
        self.assertEqual(data["metadata"]["size_bytes"], len(pdf))
        self.assertIn("Python", data["extracted_text"])

        multi = _make_text_pdf(["Page One content", "Page Two content", "Page Three content"])
        resp2 = self.client.post(
            "/api/resume/upload",
            data={"file": (io.BytesIO(multi), "multi.pdf", "application/pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(resp2.get_json()["metadata"]["page_count"], 3)

        after = set(os.listdir(self.uploads_dir))
        self.assertEqual(before, after, "Uploaded PDFs must not be saved to disk")

    def test_pdf_error_cases(self):
        cases = [
            ("missing", {}, "MISSING_FILE", 400),
            (
                "invalid_ext",
                {"resume": (io.BytesIO(b"hello"), "notes.txt", "text/plain")},
                "INVALID_EXTENSION",
                400,
            ),
            (
                "disguised_pdf",
                {"resume": (io.BytesIO(b"not a pdf"), "fake.pdf", "application/pdf")},
                "INVALID_PDF_CONTENT",
                400,
            ),
            (
                "empty_file",
                {"resume": (io.BytesIO(b""), "empty.pdf", "application/pdf")},
                "EMPTY_FILE",
                400,
            ),
            (
                "corrupted_pdf",
                {"resume": (io.BytesIO(b"%PDF-1.4\ngarbage"), "broken.pdf", "application/pdf")},
                "CORRUPTED_PDF",
                400,
            ),
            (
                "oversized",
                {
                    "resume": (
                        io.BytesIO(b"%PDF-1.4\n" + b"A" * (5 * 1024 * 1024 + 100)),
                        "big.pdf",
                        "application/pdf",
                    )
                },
                "FILE_TOO_LARGE",
                413,
            ),
            (
                "encrypted",
                {
                    "resume": (
                        io.BytesIO(_make_encrypted_pdf("Secret text")),
                        "locked.pdf",
                        "application/pdf",
                    )
                },
                "ENCRYPTED_PDF",
                422,
            ),
            (
                "scanned_blank",
                {"resume": (io.BytesIO(_make_text_pdf([""])), "scan.pdf", "application/pdf")},
                "SCANNED_PDF",
                422,
            ),
        ]
        for label, payload, expected_code, expected_status in cases:
            with self.subTest(case=label):
                resp = self.client.post(
                    "/api/resume/upload",
                    data=payload,
                    content_type="multipart/form-data",
                )
                self.assertEqual(resp.status_code, expected_status)
                self.assertTrue(resp.is_json)
                self.assertEqual(resp.get_json()["error_code"], expected_code)
                raw = json.dumps(resp.get_json()).lower()
                self.assertNotIn("c:\\users", raw)

    # ---------- 2. Structured Extraction ----------
    def test_structured_extraction_accuracy(self):
        resp = self.client.post("/api/resume/extract", json={"text": FRESHER_RESUME})
        self.assertEqual(resp.status_code, 200)
        d = resp.get_json()["data"]
        self.assertEqual(d["personal_info"]["name"], "Riya Patel")
        self.assertEqual(d["personal_info"]["email"], "riya.patel@example.com")
        self.assertTrue(d["fresher_status"]["is_fresher"])
        self.assertEqual(d["work_experience"], [])
        self.assertEqual(d["education"][0]["graduation_year"], "2026")
        self.assertNotIn("2026", d["education"][0]["institution"])
        self.assertEqual(d["technical_skills"]["programming_languages"].count("Python"), 1)
        self.assertEqual(len(d["projects"]), 1)

        self.assertEqual(
            self.client.post("/api/resume/extract", json={"text": "   "}).status_code, 400
        )

    # ---------- 3. AI Analysis (Mocked Only — No External API Calls) ----------
    def test_ai_analysis_missing_and_error_states(self):
        # Input validation
        self.assertEqual(
            self.client.post("/api/resume/analyze", json={"text": ""}).status_code, 400
        )
        self.assertEqual(
            self.client.post("/api/resume/analyze", json={"text": "x" * 200_005}).status_code,
            413,
        )

        # Missing & placeholder key
        for bad_key in (None, "", "your-openai-api-key-here"):
            self.app.config["OPENAI_API_KEY"] = bad_key
            r = self.client.post("/api/resume/analyze", json={"text": FRESHER_RESUME})
            self.assertEqual(r.status_code, 503)
            self.assertEqual(r.get_json()["error_code"], "MISSING_API_KEY")

        self.app.config["OPENAI_API_KEY"] = "sk-test-unit-only-key"
        req = httpx.Request("POST", "https://api.openai.com/v1/responses")
        failures = [
            (
                AuthenticationError("bad", response=httpx.Response(401, request=req), body=None),
                401,
                "INVALID_API_KEY",
            ),
            (
                RateLimitError(
                    "quota",
                    response=httpx.Response(429, request=req),
                    body={"error": {"code": "insufficient_quota"}},
                ),
                402,
                "INSUFFICIENT_CREDITS",
            ),
            (
                RateLimitError(
                    "rate",
                    response=httpx.Response(429, request=req),
                    body={"error": {"code": "rate_limit_exceeded"}},
                ),
                429,
                "RATE_LIMITED",
            ),
            (APITimeoutError(request=req), 504, "API_TIMEOUT"),
            (APIConnectionError(request=req), 502, "API_CONNECTION_ERROR"),
            (
                BadRequestError("bad", response=httpx.Response(400, request=req), body=None),
                400,
                "AI_BAD_REQUEST",
            ),
        ]
        for exc, status, code in failures:
            with self.subTest(error_code=code):
                with patch("app.services.ai_service.OpenAI") as mock_openai:
                    mock_openai.return_value.responses.create.side_effect = exc
                    r = self.client.post("/api/resume/analyze", json={"text": FRESHER_RESUME})
                    self.assertEqual(r.status_code, status)
                    self.assertEqual(r.get_json()["error_code"], code)
                    self.assertNotIn("sk-test-unit-only-key", json.dumps(r.get_json()))

        # Malformed JSON & missing field
        with patch("app.services.ai_service.OpenAI") as mock_openai:
            mock_resp = MagicMock()
            mock_resp.output_text = "{invalid"
            mock_resp.model = "mock-model"
            mock_openai.return_value.responses.create.return_value = mock_resp
            r = self.client.post("/api/resume/analyze", json={"text": FRESHER_RESUME})
            self.assertEqual(r.status_code, 502)
            self.assertEqual(r.get_json()["error_code"], "MALFORMED_RESPONSE")

        with self.assertRaises(AIAnalysisError):
            validate_ai_analysis_payload(json.dumps({"professional_summary": "Only summary"}))

        # Heuristic score integrity
        parsed = parse_resume_text(FRESHER_RESUME)
        ats = compute_ats_heuristic_score(FRESHER_RESUME, parsed)
        self.assertEqual(ats["score"], sum(b["score"] for b in ats["breakdown"]))
        self.assertEqual(sum(b["max_score"] for b in ats["breakdown"]), 100)

    # ---------- 4. Job Matching (Independent of OpenAI) ----------
    def test_job_matching_works_without_openai(self):
        self.app.config["OPENAI_API_KEY"] = None
        r = self.client.post(
            "/api/jobs/match",
            json={"resume_text": FRESHER_RESUME, "job_description": SAMPLE_JD},
        )
        self.assertEqual(r.status_code, 200)
        d = r.get_json()["data"]
        self.assertEqual(d["matching_method"], "deterministic_rule_based")
        self.assertIn("Python", d["matching_skills"]["technical"])
        self.assertIn("Docker", d["missing_skills"]["technical"])
        self.assertGreaterEqual(d["match_percentage"], 60)
        self.assertAlmostEqual(
            sum(v["weight"] for v in d["score_breakdown"].values()), 100.0, delta=0.2
        )

        # Validation errors
        self.assertEqual(
            self.client.post("/api/jobs/match", json={"job_description": SAMPLE_JD}).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/jobs/match", json={"resume_text": FRESHER_RESUME, "job_description": ""}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/jobs/match", json={"resume_text": FRESHER_RESUME, "job_description": "short"}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/jobs/match",
                json={"resume_text": FRESHER_RESUME, "job_description": "a" * 20_005},
            ).status_code,
            413,
        )

    # ---------- 5. Security, Routes, Config, Favicon & Frontend ----------
    def test_routes_error_handlers_and_security_headers(self):
        for path in ("/", "/api/health", "/health", "/static/css/style.css", "/static/js/script.js"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.headers.get("X-Content-Type-Options"), "nosniff")
            self.assertEqual(r.headers.get("X-Frame-Options"), "DENY")
            self.assertEqual(
                r.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin"
            )

        self.assertEqual(self.client.get("/nope").status_code, 404)
        api_404 = self.client.get("/api/nope")
        self.assertEqual(api_404.status_code, 404)
        self.assertTrue(api_404.is_json)

        # Production config rejects missing SECRET_KEY
        class NoSecretProd(ProductionConfig):
            SECRET_KEY = None

        with self.assertRaises(ValueError):
            create_app(NoSecretProd)

    def test_favicon_and_frontend_integrity(self):
        svg_path = PROJECT_ROOT / "app" / "static" / "images" / "favicon.svg"
        self.assertTrue(svg_path.exists())
        ET.parse(svg_path)

        r_svg = self.client.get("/static/images/favicon.svg")
        self.assertEqual(r_svg.status_code, 200)
        self.assertIn("image/svg+xml", r_svg.content_type)

        html = (PROJECT_ROOT / "app" / "templates" / "index.html").read_text(encoding="utf-8")
        css = (PROJECT_ROOT / "app" / "static" / "css" / "style.css").read_text(encoding="utf-8")
        js = (PROJECT_ROOT / "app" / "static" / "js" / "script.js").read_text(encoding="utf-8")

        self.assertIn("url_for('static', filename='images/favicon.svg')", html)
        self.assertIn(b'href="/static/images/favicon.svg"', self.client.get("/").data)

        html_ids = set(re.findall(r'id="([^"]+)"', html))
        js_ids = set(re.findall(r'getElementById\("([^"]+)"\)', js))
        self.assertEqual(js_ids - html_ids, set())
        self.assertEqual(css.count("{"), css.count("}"))

        # No unsafe DOM sinks or secrets in frontend assets
        for sink in (r"\binnerHTML\b", r"\bouterHTML\b", r"\bdocument\.write\b", r"\beval\s*\("):
            self.assertIsNone(re.search(sink, js))
        for text in (html, css, js):
            self.assertIsNone(re.search(r"\bsk-[A-Za-z0-9_\-]{12,}", text))


if __name__ == "__main__":
    unittest.main()
