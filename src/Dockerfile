# syntax=docker/dockerfile:1

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt


FROM base AS dev

RUN pip install "watchfiles>=1.0" "ruff>=0.6"

COPY config/rules.example.yaml ./config/rules.example.yaml
COPY src/ ./src/
COPY tests/ ./tests/

CMD ["python", "-m", "src.demo.cli"]


FROM base AS prod

RUN groupadd --gid 1000 appuser \
    && useradd --uid 1000 --gid appuser --create-home --shell /bin/bash appuser \
    && mkdir -p /app/config \
    && chown -R appuser:appuser /app

COPY --chown=appuser:appuser config/rules.example.yaml ./config/rules.example.yaml
COPY --chown=appuser:appuser src/ ./src/

USER appuser

CMD ["python", "-m", "src.demo.cli"]
