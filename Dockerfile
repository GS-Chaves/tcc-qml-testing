# syntax=docker/dockerfile:1
FROM python:3.13-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.13.1 /uv /usr/local/bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Reutiliza a camada de dependências quando apenas o código muda.
COPY pyproject.toml uv.lock .python-version README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --group dev --no-install-project

COPY src/ ./src/
COPY tests/ ./tests/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --group dev

RUN mkdir -p experiments

CMD ["qualify-encoders", "--output", "experiments/encoder-qualification/docker-run"]
