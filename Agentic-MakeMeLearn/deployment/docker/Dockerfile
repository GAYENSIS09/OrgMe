# syntax=docker/dockerfile:1
# Reproducible build: pinned Python tag, pinned pip, no cache, no .env copied.
# Build from the repository root:
#   docker build -f deployment/docker/Dockerfile -t agentic-make-me-learn:0.1.0 .

FROM python:3.12-slim-bookworm AS build

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /src
COPY pyproject.toml ./
COPY app ./app

RUN python -m pip install --no-cache-dir --upgrade "pip==24.2" \
    && python -m pip install --no-cache-dir .

FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY --from=build /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=build /usr/local/bin /usr/local/bin
COPY alembic.ini ./alembic.ini
COPY migrations ./migrations
COPY resources ./resources

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin appuser \
    && mkdir -p /app/storage/uploads \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
