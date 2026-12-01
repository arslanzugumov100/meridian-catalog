# syntax=docker/dockerfile:1.7

ARG PYTHON_VERSION=3.14.4
ARG UV_VERSION=0.13.10

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv
FROM python:${PYTHON_VERSION}-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_PREFERENCE=only-system \
    PATH="/workspace/service/.venv/bin:$PATH"

COPY --from=uv /uv /uvx /bin/
WORKDIR /workspace/service

COPY . /workspace/service
# Sibling checkout: the local path source in pyproject.toml points here.
COPY --from=platform / /workspace/meridian-platform

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

RUN useradd --create-home --uid 10001 meridian \
    && chown -R meridian:meridian /workspace
USER meridian

EXPOSE 8000
CMD ["uvicorn", "meridian_catalog.main:app", "--host", "0.0.0.0", "--port", "8000"]
