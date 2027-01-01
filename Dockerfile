FROM python:3.12-slim

# Runtime defaults for Python, pip, and Flask production mode
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FLASK_ENV=production

WORKDIR /app

# Create a dedicated non-root user and group
RUN groupadd --system appgroup && useradd --system --gid appgroup --create-home appuser

# Install dependencies first for better Docker layer caching
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy only the runtime application files (excludes secrets, .git, venv via .dockerignore)
COPY config.py run.py ./
COPY app ./app

# Ensure the uploads directory exists and is writable by the non-root user
RUN mkdir -p /app/uploads && chown appuser:appgroup /app/uploads

USER appuser

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=4)" || exit 1

CMD ["gunicorn", "run:app", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "120"]
