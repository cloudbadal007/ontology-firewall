"""
Request and response models for the MCP server.

Defines Pydantic models for all API endpoints, ensuring
type-safe request validation and response serialization.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ============================================================
# Request Models
# ============================================================


class ValidationRequest(BaseModel):
    """Request to validate an action against the ontology.

    Attributes:
        entity_type: Name of the entity class (e.g., "Order").
        operation: Type of operation (create, update, delete, read).
        data: Field values for the action.
    """

    entity_type: str = Field(
        ...,
        description="Entity class name from the ontology",
        examples=["Order", "Customer", "Product"],
    )
    operation: str = Field(
        default="create",
        description="Operation type",
        examples=["create", "update", "delete", "read"],
    )
    data: dict[str, Any] = Field(
        default_factory=dict,
        description="Field values for the action",
        examples=[{"quantity": 5, "discount": 0.1}],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "entity_type": "Order",
                    "operation": "create",
                    "data": {
                        "quantity": 5,
                        "discount": 0.1,
                        "customer_id": "C123",
                    },
                }
            ]
        }
    }


class SchemaExtractionRequest(BaseModel):
    """Request to extract ontology from a database schema.

    Attributes:
        database_url: SQLAlchemy-compatible database connection URL.
        ontology_iri: IRI for the generated ontology.
        output_path: Optional path to save the generated OWL file.
    """

    database_url: str = Field(
        ...,
        description="SQLAlchemy database URL",
        examples=["sqlite:///sales.db", "postgresql://user:pass@localhost/mydb"],
    )
    ontology_iri: str = Field(
        default="http://example.com/extracted.owl",
        description="IRI for the generated ontology",
    )
    output_path: str | None = Field(
        default=None,
        description="Optional output path for the OWL file",
    )


class RuleAddRequest(BaseModel):
    """Request to add a business rule.

    Attributes:
        entity_type: Entity class name.
        field_name: Field to validate.
        rule_type: Type of validation rule.
        parameters: Rule-specific parameters.
        error_message: Error message for violations.
        severity: Rule severity level.
    """

    entity_type: str
    field_name: str
    rule_type: str = Field(
        ...,
        description="Rule type",
        examples=["positive", "non_negative", "percentage", "range", "max_length"],
    )
    parameters: dict[str, Any] = Field(default_factory=dict)
    error_message: str
    severity: str = Field(default="error", pattern="^(error|warning|info)$")


# ============================================================
# Response Models
# ============================================================


class HealthResponse(BaseModel):
    """Health check response.

    Attributes:
        status: Server health status.
        ontology_loaded: Whether an ontology is currently loaded.
        version: Server version.
    """

    status: str
    ontology_loaded: bool
    version: str


class ValidationResponse(BaseModel):
    """Response from action validation.

    Attributes:
        is_valid: Whether the action passed all validations.
        message: Human-readable summary.
        violations: List of specific violation descriptions.
        entity_type: The entity type that was validated.
        operation: The operation that was validated.
    """

    is_valid: bool
    message: str
    violations: list[str] = Field(default_factory=list)
    entity_type: str
    operation: str

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "is_valid": False,
                    "message": "Validation failed for Order",
                    "violations": [
                        "quantity: Quantity must be positive (got: -5)",
                        "discount: Discount must be 0-100% (got: 1.5)",
                    ],
                    "entity_type": "Order",
                    "operation": "create",
                }
            ]
        }
    }


class EntityListResponse(BaseModel):
    """Response listing all entity types.

    Attributes:
        entities: List of entity type names.
        count: Total number of entities.
    """

    entities: list[str]
    count: int


class EntitySchemaResponse(BaseModel):
    """Response with entity schema details.

    Attributes:
        name: Entity type name.
        properties: List of data properties.
        relationships: List of object properties (relationships).
        rules: List of associated business rules.
    """

    name: str
    properties: list[dict[str, Any]]
    relationships: list[dict[str, Any]]
    rules: list[dict[str, Any]] = Field(default_factory=list)


class SchemaExtractionResponse(BaseModel):
    """Response from schema extraction.

    Attributes:
        success: Whether extraction was successful.
        table_count: Number of tables found.
        tables: List of table names.
        message: Human-readable summary.
    """

    success: bool
    table_count: int
    tables: list[str]
    message: str
