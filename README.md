# ResumeAI — AI-Powered Resume Analyzer & Job Matching Platform

ResumeAI is a privacy-first Flask web application that extracts text from PDF resumes **strictly in memory**, parses structured resume information, performs AI-powered resume reviews powered by Groq, and runs deterministic resume-to-job description matching with transparent scoring.

---

## Features

- **In-Memory PDF Upload & Extraction (`PyMuPDF`)** — Drag-and-drop PDF upload with 5 MB limit, `%PDF-` signature check, multi-page extraction, and encrypted/corrupted/scanned PDF handling. Resumes are never permanently stored on disk.
- **Rule-Based Resume Information Extraction** — Extracts personal info, education, categorized technical skills, soft skills, fresher status, work experience, and projects using Python regex and keyword matching with uncertainty flags.
- **AI-Powered Resume Analysis (`Groq API`)** — Generates structured feedback covering professional summary, strengths, weaknesses, missing sections, and actionable suggestions, paired with a transparent rule-based ATS-style heuristic score.
- **Deterministic Job Description Matching** — Compares extracted resume skills and content against any pasted job description to report match percentage, matching/missing skills, matched/missing keywords, and actionable suggestions without requiring AI API credits.
- **Clean Responsive SaaS UI** — Built with HTML5, CSS3, Vanilla JavaScript, and a custom geometric SVG favicon. Includes a live workspace status card (no fabricated scores), standard HTTP security headers, and XSS-safe DOM rendering.

---

## Tech Stack

- **Backend:** Python, Flask (Application Factory + Blueprints), Gunicorn
- **PDF Processing:** PyMuPDF (`pymupdf`)
- **AI Integration:** Official Groq Python SDK (`groq`)
- **Frontend:** HTML5 (Jinja2), CSS3, Vanilla JavaScript
- **Testing:** Python `unittest`
- **Configuration:** `python-dotenv`

---

## Project Structure

```text
Resume/
├── app/
│   ├── __init__.py                # Flask app factory & security headers
│   ├── errors.py                  # Centralized 404, 413, and 500 handlers
│   ├── routes/
│   │   ├── web.py                 # Landing page (/) & legacy /health
│   │   ├── api.py                 # Health-check API (/api/health)
│   │   ├── resume_api.py          # /api/resume/{upload,extract,analyze}
│   │   └── job_api.py             # /api/jobs/match
│   ├── services/
│   │   ├── pdf_service.py         # In-memory PyMuPDF extraction
│   │   ├── resume_service.py      # Rule-based resume parser & skill catalogs
│   │   ├── ai_service.py          # Groq API & ATS heuristic scorer
│   │   └── job_match_service.py   # Deterministic job description matcher
│   ├── templates/
│   │   ├── index.html             # Main SaaS landing & workspace UI
│   │   └── errors/                # 404.html & 500.html error pages
│   └── static/
│       ├── css/style.css          # Responsive design system
│       ├── js/script.js           # Frontend interactivity & fetch integration
│       └── images/favicon.svg     # Custom geometric brand favicon
├── tests/
│   └── test_app.py                # Automated test suite (mocked Groq)
├── uploads/                       # Empty folder kept via .gitkeep (uploads ignored)
├── config.py                      # Development & Production config classes
├── run.py                         # App entry point (run:app)
├── Procfile                       # Production Gunicorn command
├── render.yaml                    # Render deployment blueprint
├── requirements.txt               # Production & app dependencies
├── .env.example                   # Environment variable template
└── .gitignore                     # Secret & artifact exclusions
```

---

## Environment Variables

Copy `.env.example` to `.env` locally (never commit `.env` to Git):

| Variable | Required | Description |
|---|---|---|
| `FLASK_ENV` | Recommended | `development` locally, `production` on Render |
| `SECRET_KEY` | Yes (in production) | Strong random secret used by Flask |
| `GROQ_API_KEY` | For AI analysis | Your Groq API key (server-side only) |
| `GROQ_MODEL` | For AI analysis | Supported Groq model ID (e.g., `openai/gpt-oss-120b`) |
| `GROQ_TIMEOUT_SECONDS` | Optional | Timeout in seconds for Groq requests (default: `60`) |
| `GROQ_MAX_RETRIES` | Optional | Bounded retries for transient errors, max `2` (default: `2`) |
| `FLASK_DEBUG` | Optional | Local development only (`True`/`False`; forced `False` in production) |
| `FLASK_HOST` | Optional | Local dev host (default: `127.0.0.1`) |
| `FLASK_PORT` | Optional | Local dev port (default: `5000`) |
| `UPLOAD_FOLDER` | Optional | Directory path ensured on startup (default: `uploads`) |

---

## Local Setup

### Windows PowerShell
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and add your SECRET_KEY, GROQ_API_KEY, and GROQ_MODEL
python run.py
```

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your SECRET_KEY, GROQ_API_KEY, and GROQ_MODEL
python run.py
```

Open `http://127.0.0.1:5000` in your browser. Health check is available at `http://127.0.0.1:5000/api/health`.

---

## Running Tests

The automated test suite mocks Groq API calls (no API credits consumed):

```powershell
python -m unittest discover -s tests -v
```

---

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Render ResumeAI web interface |
| `GET` | `/api/health` | JSON health check (environment, status, timestamp) |
| `POST` | `/api/resume/upload` | Validate & extract text from a PDF in memory (max 5 MB) |
| `POST` | `/api/resume/extract` | Rule-based structured info & skills extraction |
| `POST` | `/api/resume/analyze` | Groq AI review + deterministic heuristic score |
| `POST` | `/api/jobs/match` | Deterministic resume-to-job description match |

---

## Live Workspace Flow

1. Upload a text-based PDF resume (max 5 MB) and click **Extract PDF Text** to read it strictly in memory via PyMuPDF.
2. Click **Extract Structured Info** for rule-based contact, education, experience, project, and skill extraction.
3. Click **Analyze Resume** for Groq AI feedback plus a transparent 100-point heuristic ATS estimate.
4. Paste a job description (at least 30 characters) and click **Match My Resume** for deterministic skill/keyword matching without using AI API credits.

---

## Deploying to Render

This repository includes both `Procfile` and `render.yaml` ready for Render:

1. Push the repository to a **public GitHub repository** (confirm `.env` is NOT committed).
2. In [Render](https://render.com), click **New +** → **Web Service** (or **Blueprint** to use `render.yaml`).
3. Connect your GitHub repository and confirm these settings:
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn run:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
   - **Health Check Path:** `/api/health`
4. Set environment variables in the Render dashboard:
   - `FLASK_ENV` = `production`
   - `SECRET_KEY` = *(auto-generated or strong random value)*
   - `GROQ_API_KEY` = *(your Groq API key)*
   - `GROQ_MODEL` = *(your supported Groq model ID)*
   - `GROQ_TIMEOUT_SECONDS` = `60`
   - `GROQ_MAX_RETRIES` = `2`
5. Click **Create Web Service** and verify `https://<your-app>.onrender.com/api/health` returns HTTP `200`.

---

## Privacy & Security

- Uploaded PDFs are processed strictly in RAM and are never saved to disk.
- Resume text, personal details, job descriptions, and API keys are never written to application logs.
- `GROQ_API_KEY` is never exposed to frontend JavaScript.
- Production mode disables `DEBUG`, enforces `SECRET_KEY`, and enables `SESSION_COOKIE_SECURE`.
- Standard security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`) are attached to all responses.
- Heuristic ATS and job-match scores are transparent rule-based estimates and do not guarantee employer ATS results.

---

## License

Student project built for educational purposes. Add a license (e.g., MIT) before external reuse.
