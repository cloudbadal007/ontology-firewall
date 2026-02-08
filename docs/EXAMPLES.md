# Examples & Tutorials

## Overview

This directory contains five progressive examples that demonstrate the full capabilities of the Ontology Firewall.

| Example | Description | Difficulty |
|---------|-------------|------------|
| [01_basic_ontology.py](../examples/01_basic_ontology.py) | Create and validate with ontology | Beginner |
| [02_database_schema_extraction.py](../examples/02_database_schema_extraction.py) | Extract ontology from database | Beginner |
| [03_validation_firewall.py](../examples/03_validation_firewall.py) | Complete validation firewall | Intermediate |
| [04_mcp_server_setup.py](../examples/04_mcp_server_setup.py) | MCP server for AI agents | Intermediate |
| [05_complete_workflow.py](../examples/05_complete_workflow.py) | End-to-end workflow | Advanced |

## Example 1: Basic Ontology

**What you'll learn:**
- Creating ontologies programmatically with `OntologyBuilder`
- Defining entities, properties, and relationships
- Adding business rules with `BusinessRules`
- Validating actions with `OntologyValidator`

```bash
python examples/01_basic_ontology.py
```

**Key concepts:**
```python
# Build ontology
builder = OntologyBuilder("http://example.com/sales.owl")
builder.add_class("Order", ["quantity", "price", "discount"])
builder.save("sales.owl")

# Validate
validator = OntologyValidator("sales.owl")
result = validator.validate({"entity_type": "Order", "data": {"quantity": 5}})
```

## Example 2: Database Schema Extraction

**What you'll learn:**
- Creating a sample database with SQLAlchemy
- Using `SchemaExtractor` to inspect database schemas
- Automatic ontology generation from SQL tables
- Mapping SQL types to ontology types

```bash
python examples/02_database_schema_extraction.py
```

**Key concepts:**
```python
extractor = SchemaExtractor("sqlite:///my_database.db")
schema = extractor.extract()  # Inspects all tables
extractor.save_ontology("extracted.owl")  # Saves as OWL
```

## Example 3: Validation Firewall

**What you'll learn:**
- The full validation firewall pattern
- Using `ValidatedAgent` for controlled AI actions
- Different violation types (entity errors, rule violations)
- Audit trail and statistics

```bash
python examples/03_validation_firewall.py
```

**Key concepts:**
```python
agent = ValidatedAgent(
    name="sales-agent",
    validator=validator,
    rules=rules,
    strict_mode=False,  # Warnings don't block
)
result = agent.run("create_order")
```

## Example 4: MCP Server

**What you'll learn:**
- Setting up the FastAPI-based MCP server
- Available API endpoints and their usage
- Programmatic interaction with the server
- Docker deployment options

```bash
python examples/04_mcp_server_setup.py
```

**Key concepts:**
```bash
# Start server
uvicorn ontology_firewall.mcp.server:app --port 8000

# Validate via API
curl -X POST http://localhost:8000/validate \
  -H "Content-Type: application/json" \
  -d '{"entity_type": "Order", "operation": "create", "data": {"quantity": 5}}'
```

## Example 5: Complete Workflow

**What you'll learn:**
- Full end-to-end pipeline
- Database → Schema Extraction → Ontology → Rules → Validated Agent
- Processing multiple actions through the firewall
- Reviewing audit trails and statistics

```bash
python examples/05_complete_workflow.py
```

## Sample Data

The `examples/data/` directory contains:

- **sample_sales_schema.sql** — SQL schema for a sales database
- **sample_data.csv** — Sample order data
- **business_rules.yaml** — Business rules configuration in YAML

## Tutorial Notebook

For an interactive tutorial, see the Jupyter notebook:

```bash
jupyter notebook notebooks/Tutorial_Ontology_Firewall.ipynb
```
