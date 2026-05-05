# syntax=docker/dockerfile:1.7

# ----------------------------------------------------------------------
# Stage 1: build dependencies into a virtualenv
# ----------------------------------------------------------------------
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Create an isolated venv we can copy into the runtime image
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install dependencies first (better layer caching)
COPY pyproject.toml README.md ./
RUN pip install --upgrade pip setuptools wheel \
 && pip install .

# ----------------------------------------------------------------------
# Stage 2: slim runtime image
# ----------------------------------------------------------------------
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8080

# Create non-root user
RUN groupadd --system aanya \
 && useradd --system --gid aanya --home /app aanya

WORKDIR /app

# Bring the prebuilt venv across
COPY --from=builder /opt/venv /opt/venv

# Copy application source
COPY --chown=aanya:aanya backend ./backend
COPY --chown=aanya:aanya agents ./agents
COPY --chown=aanya:aanya pyproject.toml README.md ./

USER aanya

EXPOSE 8080

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8080"]
