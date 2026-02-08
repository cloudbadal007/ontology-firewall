# Getting Started Guide

## Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- Git

## Installation

### From Source

```bash
# Clone the repository
git clone https://github.com/cloudbadal007/ontology-firewall.git
cd ontology-firewall

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

### Development Setup

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Set up pre-commit hooks
pre-commit install

# Run tests to verify installation
pytest
```

## Quick Start

### Step 1: Create an Ontology

```python
from ontology_firewall import OntologyBuilder

# Build ontology programmatically
builder = OntologyBuilder("http://mycompany.com/sales.owl")
builder.add_class("Customer", ["customer_id", "name", "email"])
builder.add_class("Product", ["product_id", "name", "price"])
builder.add_class("Order", ["order_id", "quantity", "discount"])
builder.add_relationship("has_customer", "Order", "Customer")
builder.add_relationship("has_product", "Order", "Product")
builder.save("my_ontology.owl")
```

### Step 2: Add Business Rules

```python
from ontology_firewall import BusinessRules
from ontology_firewall.core.validator import CommonValidators

rules = BusinessRules()
rules.add_constraint("Order", "quantity", CommonValidators.positive,
                     "Quantity must be greater than 0")
rules.add_constraint("Order", "discount", CommonValidators.percentage,
                     "Discount must be between 0-100%")
rules.add_constraint("Product", "price", CommonValidators.non_negative,
                     "Price cannot be negative")
```

### Step 3: Validate Actions

```python
from ontology_firewall import OntologyValidator

validator = OntologyValidator("my_ontology.owl")

# Valid action
result = validator.validate({
    "entity_type": "Order",
    "operation": "create",
    "data": {"quantity": 5, "discount": 0.1}
})
print(result.is_valid)  # True

# Invalid action
result = validator.validate({
    "entity_type": "Order",
    "operation": "create",
    "data": {"quantity": -5, "discount": 1.5}
})
print(result.is_valid)  # False
print(result.violations)  # ["quantity: Must be positive"]
```

### Step 4: Extract from Database (Optional)

```python
from ontology_firewall.core.schema_extractor import SchemaExtractor

extractor = SchemaExtractor("sqlite:///my_database.db")
schema = extractor.extract()
extractor.save_ontology("extracted_ontology.owl")
```

### Step 5: Start MCP Server (Optional)

```bash
# Set ontology path
export ONTOLOGY_PATH=my_ontology.owl

# Start server
uvicorn ontology_firewall.mcp.server:app --port 8000

# Or use CLI
ontology-firewall serve --port 8000
```

## Running Examples

```bash
# Basic ontology creation
python examples/01_basic_ontology.py

# Database schema extraction
python examples/02_database_schema_extraction.py

# Validation firewall
python examples/03_validation_firewall.py

# MCP server setup
python examples/04_mcp_server_setup.py

# Complete workflow
python examples/05_complete_workflow.py
```

## Configuration

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Key configuration options:

| Variable | Default | Description |
|----------|---------|-------------|
| `ONTOLOGY_PATH` | `ontologies/sales_domain.owl` | Path to ontology file |
| `MCP_PORT` | `8000` | MCP server port |
| `LOG_LEVEL` | `INFO` | Logging level |
| `ENABLE_CACHING` | `true` | Enable schema caching |

## Next Steps

- Read the [Architecture Guide](ARCHITECTURE.md) for design details
- Check the [API Reference](API_REFERENCE.md) for all available methods
- See [Examples](EXAMPLES.md) for more use cases
- Review [Deployment Guide](DEPLOYMENT.md) for production setup
