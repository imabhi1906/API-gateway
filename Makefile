.PHONY: install dev run migrate test lint format docker-up docker-down

install:
	uv sync --all-extras

dev:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

migrate:
	uv run alembic upgrade head

migration:
	uv run alembic revision --autogenerate -m "$(msg)"

test:
	uv run pytest -v --cov=app --cov-report=term-missing

lint:
	uv run ruff check app mock_services
	uv run ruff format --check app mock_services

format:
	uv run ruff check --fix app mock_services
	uv run ruff format app mock_services

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down -v

mock-auth:
	SERVICE_NAME=auth PORT=8001 uv run uvicorn mock_services.main:app --port 8001

mock-users:
	SERVICE_NAME=users PORT=8002 uv run uvicorn mock_services.main:app --port 8002
