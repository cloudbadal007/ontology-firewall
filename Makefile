.PHONY: help install install-dev test test-cov lint format typecheck clean build docker run docs

help: ## Show this help message
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

install: ## Install dependencies
	pip install -r requirements.txt
	pip install -e .

install-dev: ## Install development dependencies
	pip install -r requirements-dev.txt
	pip install -e ".[dev]"
	pre-commit install

test: ## Run tests
	pytest tests/ -v

test-cov: ## Run tests with coverage report
	pytest tests/ --cov=src/ontology_firewall --cov-report=html --cov-report=term-missing

test-unit: ## Run unit tests only
	pytest tests/unit/ -v

test-integration: ## Run integration tests only
	pytest tests/integration/ -v

lint: ## Run linter
	ruff check src/ tests/

format: ## Format code
	ruff format src/ tests/
	ruff check --fix src/ tests/

typecheck: ## Run type checker
	mypy src/

clean: ## Clean build artifacts
	rm -rf build/ dist/ *.egg-info .pytest_cache .mypy_cache htmlcov .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build: ## Build package
	python -m build

docker: ## Build Docker image
	docker build -t ontology-firewall .

docker-run: ## Run Docker container
	docker run -p 8000:8000 ontology-firewall

run: ## Run MCP server locally
	uvicorn ontology_firewall.mcp.server:app --host 0.0.0.0 --port 8000 --reload

docs: ## Generate documentation
	@echo "Documentation is in docs/ directory"
	@echo "View README.md for getting started"

benchmark: ## Run benchmarks
	python benchmarks/performance_tests.py

all: format lint typecheck test ## Run all checks
