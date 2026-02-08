"""
Integration tests for the MCP server.
"""

import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from ontology_firewall import OntologyBuilder
from ontology_firewall.mcp.server import create_app, _state


@pytest.fixture
def mcp_ontology(tmp_path: Path) -> str:
    """Create ontology for MCP server testing."""
    builder = OntologyBuilder("http://test.com/mcp_test.owl")
    builder.add_class("Order", ["quantity", "price", "discount"])
    builder.add_class("Customer", ["customer_id", "name"])
    builder.add_class("Product", ["product_id", "name", "price"])
    builder.add_relationship("has_customer", "Order", "Customer")

    onto_path = str(tmp_path / "mcp_test.owl")
    builder.save(onto_path)
    return onto_path


@pytest.fixture
def client(mcp_ontology: str) -> TestClient:
    """Create test client with ontology loaded."""
    os.environ["ONTOLOGY_PATH"] = mcp_ontology
    app = create_app()
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_check(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestValidateEndpoint:
    """Tests for /validate endpoint."""

    def test_validate_valid_action(self, client: TestClient) -> None:
        response = client.post("/validate", json={
            "entity_type": "Order",
            "operation": "create",
            "data": {"quantity": 5, "price": 100.0},
        })
        assert response.status_code == 200
        data = response.json()
        assert data["is_valid"] is True

    def test_validate_unknown_entity(self, client: TestClient) -> None:
        response = client.post("/validate", json={
            "entity_type": "UnknownEntity",
            "operation": "create",
            "data": {},
        })
        assert response.status_code == 200
        data = response.json()
        assert data["is_valid"] is False
        assert len(data["violations"]) > 0

    def test_validate_with_missing_data(self, client: TestClient) -> None:
        response = client.post("/validate", json={
            "entity_type": "Order",
            "operation": "create",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["is_valid"] is True  # No data to violate


class TestEntitiesEndpoint:
    """Tests for /entities endpoint."""

    def test_list_entities(self, client: TestClient) -> None:
        response = client.get("/entities")
        assert response.status_code == 200
        data = response.json()
        assert "entities" in data
        assert "count" in data
        assert data["count"] > 0
        assert "Order" in data["entities"]


class TestSchemaEndpoint:
    """Tests for /schema/{entity_type} endpoint."""

    def test_get_schema(self, client: TestClient) -> None:
        response = client.get("/schema/Order")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Order"
        assert "properties" in data
        assert "relationships" in data

    def test_get_schema_unknown_entity(self, client: TestClient) -> None:
        response = client.get("/schema/NonExistent")
        assert response.status_code == 404


class TestAPIDocumentation:
    """Tests for API documentation endpoints."""

    def test_openapi_docs(self, client: TestClient) -> None:
        response = client.get("/docs")
        assert response.status_code == 200

    def test_redoc(self, client: TestClient) -> None:
        response = client.get("/redoc")
        assert response.status_code == 200

    def test_openapi_schema(self, client: TestClient) -> None:
        response = client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "paths" in data
        assert "/validate" in data["paths"]
        assert "/entities" in data["paths"]
