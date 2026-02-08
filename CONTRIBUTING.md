# Contributing to Ontology Firewall

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Getting Started

### Prerequisites

- Python 3.11+
- Git
- A GitHub account

### Development Setup

```bash
# Fork and clone the repository
git clone https://github.com/YOUR_USERNAME/ontology-firewall.git
cd ontology-firewall

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install development dependencies
pip install -r requirements-dev.txt
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Verify setup
pytest
```

## How to Contribute

### Reporting Bugs

1. Check existing [issues](https://github.com/cloudbadal007/ontology-firewall/issues) first
2. Use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.md)
3. Include:
   - Steps to reproduce
   - Expected vs actual behavior
   - Python version and OS
   - Minimal code example

### Suggesting Features

1. Use the [feature request template](.github/ISSUE_TEMPLATE/feature_request.md)
2. Explain the use case and motivation
3. Provide example usage code

### Submitting Pull Requests

1. **Fork** the repository
2. **Create a branch** from `develop`:
   ```bash
   git checkout -b feature/my-feature develop
   ```
3. **Make your changes** following the coding standards below
4. **Write tests** for your changes
5. **Run the test suite**:
   ```bash
   make all  # or: ruff check src/ tests/ && mypy src/ && pytest
   ```
6. **Commit** with a descriptive message
7. **Push** and create a Pull Request to `develop`

## Coding Standards

### Style

- Follow PEP 8 (enforced by ruff)
- Maximum line length: 100 characters
- Use type hints for all function signatures
- Use Google-style docstrings

### Docstrings

```python
def validate(self, action: dict[str, Any]) -> ValidationResult:
    """
    Validate an action against ontology rules.

    Args:
        action: Dictionary with entity_type, operation, and data.

    Returns:
        ValidationResult with is_valid flag and violations.

    Raises:
        ValueError: If action format is invalid.
    """
```

### Testing

- Write tests for all new functionality
- Place unit tests in `tests/unit/`
- Place integration tests in `tests/integration/`
- Aim for >90% code coverage
- Use pytest fixtures for common setup

### Commit Messages

Use descriptive commit messages:

```
Add batch validation support for OntologyValidator

- Implement validate_batch() method
- Add unit tests for batch validation
- Update API documentation
```

## Project Structure

```
src/ontology_firewall/
├── core/          # Core validation logic
├── mcp/           # MCP server
├── agents/        # Agent implementations
└── utils/         # Utilities

tests/
├── unit/          # Unit tests
├── integration/   # Integration tests
└── fixtures/      # Test data
```

## Code Review Process

1. All PRs require at least one review
2. CI must pass (tests, linting, type checking)
3. Documentation must be updated for API changes
4. CHANGELOG.md should be updated for notable changes

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Questions?

- Open an [issue](https://github.com/cloudbadal007/ontology-firewall/issues)
- Contact the maintainer via the channels listed in the README

Thank you for contributing!
