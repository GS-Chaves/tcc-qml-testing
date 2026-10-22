# syntax=docker/dockerfile:1
FROM python:3.13-slim-trixie@sha256:57b29a7c050c4e679e4bea572e14b3965cf4b5839de2da49d55e49ffc4024f39

COPY --from=ghcr.io/astral-sh/uv:0.13.1@sha256:4a1f3666816dafadd20ceb71eac9a7d56d7ef30279f7d64048519ab901ada336 /uv /usr/local/bin/uv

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
COPY configs/ ./configs/
ARG SOURCE_COMMIT=unknown
RUN python -c 'import json,sys; open("source_revision.json", "w").write(json.dumps({"declared_commit":sys.argv[1]}))' "$SOURCE_COMMIT"
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --group dev

RUN mkdir -p experiments

CMD ["qualify-encoders", "--output", "experiments/encoder-qualification/docker-run"]
