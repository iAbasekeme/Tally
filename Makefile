.PHONY: up down logs migrate test lint typecheck check

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

migrate:
	uv run flask --app "app:create_app()" db upgrade

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .

typecheck:
	uv run mypy app tests

check: lint typecheck test
