FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /uvx /bin/

COPY pyproject.toml README.md ./
RUN uv sync --no-dev --no-install-project

COPY app ./app

RUN useradd --create-home --shell /bin/bash tally && chown -R tally:tally /app
USER tally

EXPOSE 8000

CMD ["uv", "run", "--no-dev", "gunicorn", "app:create_app()", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-"]
