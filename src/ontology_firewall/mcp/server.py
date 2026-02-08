"""
MCP Server implementation for Ontology Firewall.

Exposes ontology validation capabilities via a FastAPI REST API,
allowing AI agents to validate actions against business ontologies
through the Model Context Protocol.

Usage:
    uvicorn ontology_firewall.mcp.server:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from ontology_firewall.mcp.handlers import (
    EntityListResponse,
    EntitySchemaResponse,
    HealthResponse,
    ValidationRequest,
    ValidationResponse,
    SchemaExtractionRequest,
    SchemaExtractionResponse,
)
from ontology_firewall.core.ontology import OntologyValidator
from ontology_firewall.core.validator import BusinessRules

logger = logging.getLogger(__name__)

# Global state for the loaded validator and rules
_state: dict[str, Any] = {
    "validator": None,
    "rules": None,
}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler - loads ontology on startup."""
    ontology_path = os.getenv("ONTOLOGY_PATH", "ontologies/sales_domain.owl")

    if os.path.exists(ontology_path):
        try:
            _state["validator"] = OntologyValidator(ontology_path)
            _state["rules"] = BusinessRules()
            logger.info("Loaded ontology from %s", ontology_path)
        except Exception as exc:
            logger.warning("Could not load ontology on startup: %s", exc)
    else:
        logger.warning("Ontology file not found: %s (server will start without ontology)", ontology_path)

    _state["rules"] = _state.get("rules") or BusinessRules()

    yield

    # Cleanup
    _state.clear()
    logger.info("MCP server shutting down")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI app instance.
    """
    app = FastAPI(
        title="Ontology Firewall MCP Server",
        description=(
            "Model Context Protocol server that exposes ontology validation "
            "capabilities to AI agents, preventing hallucinations in enterprise systems."
        ),
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routes
    _register_routes(app)

    return app


def _get_validator() -> OntologyValidator:
    """Get the current validator instance or raise HTTP error."""
    validator = _state.get("validator")
    if validator is None:
        raise HTTPException(
            status_code=503,
            detail="Ontology not loaded. Set ONTOLOGY_PATH environment variable.",
        )
    return validator


def _get_rules() -> BusinessRules:
    """Get the current business rules instance."""
    return _state.get("rules") or BusinessRules()


def _register_routes(app: FastAPI) -> None:
    """Register all API routes."""

    @app.get("/health", response_model=HealthResponse, tags=["System"])
    async def health_check() -> HealthResponse:
        """Health check endpoint."""
        return HealthResponse(
            status="healthy",
            ontology_loaded=_state.get("validator") is not None,
            version="0.1.0",
        )

    @app.post("/validate", response_model=ValidationResponse, tags=["Validation"])
    async def validate_action(request: ValidationRequest) -> ValidationResponse:
        """
        Validate an action against the loaded ontology.

        The validator checks:
        1. Entity type exists in ontology
        2. All business rules are satisfied
        3. Relationships are valid
        """
        validator = _get_validator()
        rules = _get_rules()

        action = {
            "entity_type": request.entity_type,
            "operation": request.operation,
            "data": request.data,
        }

        # Ontology validation
        result = validator.validate(action)

        # Business rules validation
        rule_violations = rules.validate(request.entity_type, request.data)

        all_violations = result.violations + [v.message for v in rule_violations]
        is_valid = result.is_valid and len(rule_violations) == 0

        return ValidationResponse(
            is_valid=is_valid,
            message=result.message if is_valid else f"Validation failed for {request.entity_type}",
            violations=all_violations,
            entity_type=request.entity_type,
            operation=request.operation,
        )

    @app.get("/entities", response_model=EntityListResponse, tags=["Schema"])
    async def list_entities() -> EntityListResponse:
        """List all entity types defined in the ontology."""
        validator = _get_validator()
        entities = validator.get_all_entities()
        return EntityListResponse(entities=entities, count=len(entities))

    @app.get(
        "/schema/{entity_type}",
        response_model=EntitySchemaResponse,
        tags=["Schema"],
    )
    async def get_entity_schema(entity_type: str) -> EntitySchemaResponse:
        """Get the schema definition for a specific entity type."""
        validator = _get_validator()

        try:
            schema = validator.get_entity_schema(entity_type)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        return EntitySchemaResponse(
            name=schema["name"],
            properties=schema["properties"],
            relationships=schema["relationships"],
            rules=schema.get("rules", []),
        )

    @app.post(
        "/extract-schema",
        response_model=SchemaExtractionResponse,
        tags=["Schema"],
    )
    async def extract_schema(request: SchemaExtractionRequest) -> SchemaExtractionResponse:
        """Extract ontology from a database schema."""
        from ontology_firewall.core.schema_extractor import SchemaExtractor

        try:
            extractor = SchemaExtractor(request.database_url)
            schema_info = extractor.extract()

            return SchemaExtractionResponse(
                success=True,
                table_count=len(schema_info.tables),
                tables=[t.name for t in schema_info.tables],
                message=f"Extracted {len(schema_info.tables)} tables from database",
            )
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Schema extraction failed: {exc}",
            ) from exc


# Create the default app instance
app = create_app()
