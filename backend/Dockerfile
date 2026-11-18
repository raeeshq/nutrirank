# =============================================================================
# Builder: install dependencies with uv
# =============================================================================
FROM python:3.12-slim-trixie AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /bin/uv

# Copy (not link) packages so the venv is self-contained for the runtime stage.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# Dependencies first so code-only changes reuse the cached layer.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY . .
RUN uv sync --locked --no-dev

# =============================================================================
# Runtime: no build tools, non-root
# =============================================================================
# Must match the builder's base image: the venv links to its Python.
FROM python:3.12-slim-trixie AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

RUN groupadd --system --gid 1001 app \
    && useradd --system --uid 1001 --gid app --no-log-init --no-create-home app

WORKDIR /app
COPY --from=builder --chown=app:app /app /app
USER app

EXPOSE 8000
CMD ["fastapi", "run", "app/main.py", "--port", "8000"]
