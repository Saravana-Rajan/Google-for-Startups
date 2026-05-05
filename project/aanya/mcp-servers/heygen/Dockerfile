# syntax=docker/dockerfile:1.7

# ---------- builder ----------
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# Install build deps
RUN pip install --upgrade pip wheel build

# Copy package sources and build a wheel
COPY pyproject.toml requirements.txt README.md ./
COPY src ./src
RUN python -m build --wheel --outdir /wheels


# ---------- runtime ----------
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=9001

WORKDIR /app

COPY --from=builder /wheels /wheels
COPY requirements.txt ./

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir /wheels/*.whl \
    && rm -rf /wheels

# Non-root user
RUN useradd --create-home --uid 1001 mcp
USER mcp

EXPOSE 9001

CMD ["python", "-m", "hirejays_mcp_heygen", "--transport", "http", "--host", "0.0.0.0", "--port", "9001"]
