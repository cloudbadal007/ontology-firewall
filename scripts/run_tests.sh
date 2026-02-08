#!/bin/bash
# Run test suite with coverage reporting

set -e

echo "Running Ontology Firewall test suite..."

# Run linter
echo ""
echo "=== Linting ==="
ruff check src/ tests/ || true

# Run type checker
echo ""
echo "=== Type Checking ==="
mypy src/ || true

# Run tests with coverage
echo ""
echo "=== Tests ==="
pytest tests/ \
    --cov=src/ontology_firewall \
    --cov-report=term-missing \
    --cov-report=html \
    -v

echo ""
echo "Coverage report generated: htmlcov/index.html"
