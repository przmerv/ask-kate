.PHONY: setup test lint format db-up db-down

setup:
	uv sync --frozen
	uv run pre-commit install

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src tests

format:
	uv run ruff format .
	uv run ruff check --fix .

db-up:
	docker compose up -d

db-down:
	docker compose down