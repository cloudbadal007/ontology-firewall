# API Reference

## Core Classes

### OntologyValidator

Main class for validating actions against an OWL ontology.

```python
from ontology_firewall import OntologyValidator

validator = OntologyValidator(ontology_path: str)
```

**Parameters:**
- `ontology_path` (str): Path to an OWL ontology file.

**Methods:**

#### `validate(action: dict) -> ValidationResult`

Validate an action against the ontology.

```python
result = validator.validate({
    "entity_type": "Order",
    "operation": "create",
    "data": {"quantity": 5, "discount": 0.1}
})
```

**Parameters:**
- `action` (dict): Dictionary with keys `entity_type`, `operation`, `data`.

**Returns:** `ValidationResult`

#### `validate_batch(actions: list[dict]) -> list[ValidationResult]`

Validate multiple actions at once.

```python
results = validator.validate_batch([action1, action2, action3])
```

#### `add_rule(entity_type, field_name, validator_func, error_msg)`

Add a custom validation rule.

```python
validator.add_rule("Order", "quantity", lambda x: x > 0, "Must be positive")
```

#### `get_entity_schema(entity_type: str) -> dict`

Get the schema for an entity type.

```python
schema = validator.get_entity_schema("Order")
# {"name": "Order", "properties": [...], "relationships": [...]}
```

#### `get_all_entities() -> list[str]`

List all entity types in the ontology.

```python
entities = validator.get_all_entities()
# ["Customer", "Order", "Product"]
```

#### `clear_cache()`

Clear the entity schema cache.

---

### OntologyBuilder

Build ontologies programmatically.

```python
from ontology_firewall import OntologyBuilder

builder = OntologyBuilder(iri: str)
```

**Methods:**

#### `add_class(class_name, properties=None, parent=None) -> self`

Add a class with optional properties and parent class.

```python
builder.add_class("Order", ["quantity", "price"])
builder.add_class("PremiumOrder", ["priority"], parent="Order")
```

#### `add_relationship(name, domain_class, range_class) -> self`

Add a relationship between classes.

```python
builder.add_relationship("has_customer", "Order", "Customer")
```

#### `save(filepath, format="rdfxml")`

Save the ontology to a file.

```python
builder.save("output.owl")
```

#### `get_classes() -> list[str]`

List all classes added to the ontology.

#### `get_properties() -> list[str]`

List all properties added to the ontology.

---

### BusinessRules

Manage business rule constraints.

```python
from ontology_firewall import BusinessRules

rules = BusinessRules()
```

**Methods:**

#### `add_constraint(entity_type, field, validator, error_msg, severity="error") -> self`

Add a validation constraint.

```python
rules.add_constraint("Order", "quantity", lambda x: x > 0, "Must be positive")
rules.add_constraint("Order", "discount", lambda x: x < 0.5, "High discount", severity="warning")
```

**Parameters:**
- `entity_type` (str): Entity class name.
- `field` (str): Field to validate.
- `validator` (callable): Function returning True if valid.
- `error_msg` (str): Error message for violations.
- `severity` (str): "error", "warning", or "info".

#### `validate(entity_type, data) -> list[RuleViolation]`

Validate data against rules.

```python
violations = rules.validate("Order", {"quantity": -5})
```

#### `validate_full(entity_type, data) -> ValidationSummary`

Full validation with errors, warnings, and metadata.

```python
summary = rules.validate_full("Order", {"quantity": -5, "discount": 0.8})
print(summary.is_valid)      # False
print(summary.violations)    # [error violations]
print(summary.warnings)      # [warning violations]
```

#### `get_rules_for_entity(entity_type) -> list[BusinessRule]`

Get all rules for an entity type.

#### `get_all_entity_types() -> list[str]`

List entity types with rules.

#### `rule_count() -> int`

Total number of rules.

#### `clear()`

Remove all rules.

---

### CommonValidators

Pre-built validator functions.

```python
from ontology_firewall.core.validator import CommonValidators
```

| Validator | Description | Example |
|-----------|-------------|---------|
| `positive(x)` | x > 0 | `CommonValidators.positive` |
| `non_negative(x)` | x >= 0 | `CommonValidators.non_negative` |
| `percentage(x)` | 0 <= x <= 1 | `CommonValidators.percentage` |
| `not_empty(x)` | Non-empty string | `CommonValidators.not_empty` |
| `is_positive_integer(x)` | Positive int | `CommonValidators.is_positive_integer` |
| `max_length(n)` | len(x) <= n | `CommonValidators.max_length(50)` |
| `min_length(n)` | len(x) >= n | `CommonValidators.min_length(3)` |
| `in_range(min, max)` | min <= x <= max | `CommonValidators.in_range(0, 100)` |
| `one_of(values)` | x in values | `CommonValidators.one_of(["a", "b"])` |
| `matches_pattern(regex)` | Regex match | `CommonValidators.matches_pattern(r"^\d+$")` |

---

### SchemaExtractor

Extract ontology from database schema.

```python
from ontology_firewall.core.schema_extractor import SchemaExtractor

extractor = SchemaExtractor(database_url: str)
```

**Methods:**

#### `extract() -> SchemaInfo`

Extract schema information from the database.

#### `to_ontology_builder(iri) -> OntologyBuilder`

Convert schema to an OntologyBuilder.

#### `save_ontology(filepath, iri)`

Extract and save as OWL file in one step.

---

### ValidatedAgent

AI agent with ontology validation.

```python
from ontology_firewall.agents.validated_agent import ValidatedAgent

agent = ValidatedAgent(
    name="my-agent",
    validator=validator,
    rules=rules,
    plan_fn=my_planner,
    execute_fn=my_executor,
    strict_mode=True,
)
```

**Methods:**

#### `run(request: str) -> AgentResult`

Full lifecycle: plan → validate → execute.

#### `validate_only(action) -> dict`

Dry-run validation without execution.

#### `get_validation_stats() -> dict`

Get validation statistics.

#### `get_history() -> list[dict]`

Get action history.

---

## REST API (MCP Server)

### `GET /health`

Health check endpoint.

**Response:**
```json
{"status": "healthy", "ontology_loaded": true, "version": "0.1.0"}
```

### `POST /validate`

Validate an action.

**Request:**
```json
{
    "entity_type": "Order",
    "operation": "create",
    "data": {"quantity": 5}
}
```

**Response:**
```json
{
    "is_valid": true,
    "message": "Action on Order is valid",
    "violations": [],
    "entity_type": "Order",
    "operation": "create"
}
```

### `GET /entities`

List all entity types.

**Response:**
```json
{"entities": ["Customer", "Order", "Product"], "count": 3}
```

### `GET /schema/{entity_type}`

Get entity schema.

**Response:**
```json
{
    "name": "Order",
    "properties": [{"name": "quantity", "type": "data", "range": null}],
    "relationships": [{"name": "has_customer", "type": "object", "range": "[Customer]"}],
    "rules": []
}
```

### `POST /extract-schema`

Extract ontology from database.

**Request:**
```json
{"database_url": "sqlite:///sales.db"}
```

**Response:**
```json
{
    "success": true,
    "table_count": 4,
    "tables": ["customers", "products", "orders", "order_items"],
    "message": "Extracted 4 tables from database"
}
```

---

## Data Classes

### ValidationResult
```python
@dataclass
class ValidationResult:
    is_valid: bool
    message: str
    violations: list[str]
    metadata: dict[str, Any]
```

### BusinessRule
```python
@dataclass
class BusinessRule:
    entity_type: str
    field_name: str
    validator: Callable[[Any], bool]
    error_message: str
    severity: str  # "error" | "warning" | "info"
```

### RuleViolation
```python
@dataclass
class RuleViolation:
    rule: BusinessRule
    actual_value: Any
    message: str
```

### AgentAction
```python
@dataclass
class AgentAction:
    entity_type: str
    operation: str
    data: dict[str, Any]
    action_id: str
    timestamp: str
    metadata: dict[str, Any]
```

### AgentResult
```python
@dataclass
class AgentResult:
    success: bool
    action: AgentAction
    result: Any
    error: str | None
    execution_time_ms: float
```
