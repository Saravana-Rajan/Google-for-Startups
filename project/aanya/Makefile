.PHONY: install dev test lint frontend deploy help

help:
	@echo "HireJays - common commands"
	@echo "  make install   Install package + dev dependencies"
	@echo "  make dev       Run FastAPI backend with auto-reload on :8000"
	@echo "  make test      Run pytest test suite"
	@echo "  make lint      Run ruff and mypy"
	@echo "  make frontend  Run Next.js dev server"
	@echo "  make deploy    Deploy backend to Cloud Run (placeholder)"

install:
	pip install -e ".[dev]"

dev:
	uvicorn backend.main:app --reload --port 8000

test:
	pytest tests/ -v

lint:
	ruff check . && mypy .

frontend:
	cd frontend && npm run dev

deploy:
	@echo "Run gcloud run deploy aanya-backend --source . --region asia-south1 --project gemini-enterprise-475109 --allow-unauthenticated"
