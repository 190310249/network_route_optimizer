# ── Stage 1: Builder ──────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps into a virtual env for clean copying
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt


# ── Stage 2: Production Image ─────────────────────────────────────────────────
FROM python:3.12-slim AS production

# Security: run as non-root user
RUN groupadd --gid 1001 appgroup && \
    useradd --uid 1001 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

# Runtime system dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual env from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy project source
COPY --chown=appuser:appgroup . .

# ── Collect static files ──────────────────────────────────────────────────────
# collectstatic only needs DJANGO_SETTINGS_MODULE and a valid SECRET_KEY.
# We use a throwaway build-time value here — the real SECRET_KEY is injected
# at runtime via docker-compose env_file and never baked into the image.
# DATABASE_URL / REDIS_URL are not required during collectstatic so we stub them.
ENV DJANGO_SETTINGS_MODULE=config.settings.production
RUN SECRET_KEY="build-time-placeholder-not-used-at-runtime" \
    DATABASE_URL="sqlite:////tmp/build.db" \
    REDIS_URL="redis://localhost:6379/1" \
    ALLOWED_HOSTS="localhost" \
    JWT_SECRET_KEY="build-time-placeholder-not-used-at-runtime" \
    python manage.py collectstatic --noinput --clear

USER appuser

EXPOSE 8000

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/api/schema/ || exit 1

# Gunicorn: 2 workers per CPU core + 1 (tune via GUNICORN_WORKERS env var)
CMD ["sh", "-c", \
    "gunicorn config.wsgi:application \
     --bind 0.0.0.0:8000 \
     --workers ${GUNICORN_WORKERS:-3} \
     --worker-class sync \
     --worker-tmp-dir /dev/shm \
     --timeout 30 \
     --graceful-timeout 30 \
     --keep-alive 5 \
     --max-requests 1000 \
     --max-requests-jitter 100 \
     --log-level info \
     --access-logfile - \
     --error-logfile -"]
