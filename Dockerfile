FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml README.md ./
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./

RUN uv pip install --system -e ".[dev]"

FROM base AS gateway
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS mock-service
COPY mock_services ./mock_services
EXPOSE 8001
CMD ["sh", "-c", "uvicorn mock_services.main:app --host 0.0.0.0 --port ${PORT:-8001}"]
