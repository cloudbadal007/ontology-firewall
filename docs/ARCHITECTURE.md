# Architecture Deep Dive

## System Overview

The Ontology Firewall implements a three-layer architecture that sits between AI agents and execution systems, providing deterministic validation of all agent-proposed actions.

```
┌─────────────────────────────────────────────────────┐
│                  AI Agent Layer                      │
│  (LLM: GPT-4, Claude, Gemini, etc.)                │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│              Ontology Firewall                       │
│  ┌──────────────────────────────────────────────┐   │
│  │  1. Semantic Validator                       │   │
│  │     - Entity type checking                   │   │
│  │     - Relationship validation                │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │  2. Business Rules Engine                    │   │
│  │     - Constraint checking                    │   │
│  │     - Custom validators                      │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │  3. Audit & Logging                          │   │
│  │     - Action history                         │   │
│  │     - Violation tracking                     │   │
│  └──────────────────────────────────────────────┘   │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│                Execution Layer                       │
│  (Database, APIs, External Systems)                 │
└─────────────────────────────────────────────────────┘
```

## Core Components

### 1. OntologyValidator

**Purpose:** Validates actions against formal OWL ontology definitions.

**Key Methods:**
- `validate(action)` — Main validation entry point
- `get_entity_schema(entity_type)` — Retrieve entity structure
- `add_rule(entity, field, validator, msg)` — Add custom rules
- `get_all_entities()` — List all defined entity types
- `validate_batch(actions)` — Validate multiple actions at once

**Validation Flow:**
```
action = {"entity_type": "Order", "data": {...}}
   ↓
1. Check entity exists in ontology
   ↓
2. Validate field types match schema
   ↓
3. Check relationships are valid
   ↓
4. Apply custom business rules
   ↓
Return: ValidationResult(is_valid, violations)
```

### 2. BusinessRules

**Purpose:** Define and enforce domain-specific constraints.

**Common Patterns:**
```python
# Range constraint
rules.add_constraint("Product", "price",
    CommonValidators.in_range(0, 10000),
    "Price must be between $0-$10,000")

# Enumeration constraint
rules.add_constraint("Order", "status",
    CommonValidators.one_of(["pending", "confirmed", "shipped"]),
    "Invalid order status")

# Pattern constraint
rules.add_constraint("Product", "sku",
    CommonValidators.matches_pattern(r"^[A-Z]{3}-\d{3}$"),
    "SKU must follow format ABC-123")
```

### 3. SchemaExtractor

**Purpose:** Automatically generate ontologies from existing database schemas.

**Process:**
```
Database → SQLAlchemy Inspector → TableInfo/ColumnInfo → OntologyBuilder → OWL File
```

### 4. MCP Server

**Purpose:** Expose ontology to AI agents via standardized REST API.

**Endpoints:**
| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/validate` | Validate action |
| `GET` | `/entities` | List entity types |
| `GET` | `/schema/{entity}` | Get entity schema |
| `POST` | `/extract-schema` | Generate ontology from DB |

**Request Format:**
```json
{
  "entity_type": "Order",
  "operation": "create",
  "data": {
    "quantity": 5,
    "discount": 0.1
  }
}
```

**Response Format:**
```json
{
  "is_valid": false,
  "violations": [
    "quantity: Quantity must be positive (got: -5)",
    "discount: Discount must be 0-100% (got: 1.5)"
  ],
  "message": "Validation failed for Order",
  "entity_type": "Order",
  "operation": "create"
}
```

### 5. ValidatedAgent

**Purpose:** AI agent with built-in ontology validation.

**Lifecycle:**
```
Request → Plan (LLM) → Validate (Ontology) → Execute → Result
                              ↓ (if invalid)
                         Reject + Log
```

## Design Patterns

### Pattern 1: Validation Firewall

**Use Case:** Prevent invalid actions before execution.

```python
agent = ValidatedAgent(
    name="sales-agent",
    validator=OntologyValidator("sales.owl"),
    rules=business_rules,
)
result = agent.run("Create order for 5 widgets")
# Action is validated BEFORE execution
```

### Pattern 2: Schema Extraction → Ontology

**Use Case:** Generate ontology from existing databases.

```python
extractor = SchemaExtractor("postgresql://localhost/mydb")
schema = extractor.extract()
extractor.save_ontology("generated.owl")
```

### Pattern 3: Self-Healing Schema

**Use Case:** Adapt when schemas change.

```python
# Monitor for schema changes
current = extract_current_schema()
previous = load_existing_ontology()

diff = compare(current, previous)
if diff.has_changes:
    update_ontology(diff)
    notify_agents("schema_updated")
```

## Performance Considerations

### Caching
- Entity schema lookups are cached in memory
- Use `validator.clear_cache()` to refresh after ontology changes

### Async Support
- MCP server is fully async (FastAPI)
- Agent validation runs synchronously (ontology loading is I/O-bound)

## Deployment Patterns

### 1. Sidecar
```
Agent Container ←→ Validator Container
```

### 2. Centralized Gateway
```
Agent 1 ──┐
Agent 2 ──┼──→ Ontology Gateway ──→ Database
Agent 3 ──┘
```

### 3. Embedded Library
```python
from ontology_firewall import OntologyValidator
validator = OntologyValidator("embedded.owl")  # In-process
```

## Further Reading

- [Getting Started Guide](GETTING_STARTED.md)
- [API Reference](API_REFERENCE.md)
- [Deployment Guide](DEPLOYMENT.md)
- [Examples](EXAMPLES.md)
