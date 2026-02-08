"""
Unit tests for OntologyBuilder and OntologyValidator.
"""

import pytest
from pathlib import Path

from ontology_firewall import OntologyBuilder, OntologyValidator, ValidationResult


class TestOntologyBuilder:
    """Tests for OntologyBuilder."""

    def test_create_builder(self) -> None:
        """Test creating an ontology builder."""
        builder = OntologyBuilder("http://test.com/test.owl")
        assert builder.iri == "http://test.com/test.owl"
        assert builder.get_classes() == []

    def test_add_class(self) -> None:
        """Test adding a class to the ontology."""
        builder = OntologyBuilder("http://test.com/test.owl")
        builder.add_class("Order", ["quantity", "price"])
        assert "Order" in builder.get_classes()

    def test_add_class_without_properties(self) -> None:
        """Test adding a class with no properties."""
        builder = OntologyBuilder("http://test.com/test.owl")
        builder.add_class("Customer")
        assert "Customer" in builder.get_classes()

    def test_add_multiple_classes(self) -> None:
        """Test adding multiple classes."""
        builder = OntologyBuilder("http://test.com/test.owl")
        builder.add_class("Order", ["quantity"])
        builder.add_class("Customer", ["name"])
        builder.add_class("Product", ["price"])
        assert len(builder.get_classes()) == 3

    def test_add_relationship(self) -> None:
        """Test adding a relationship between classes."""
        builder = OntologyBuilder("http://test.com/test.owl")
        builder.add_class("Order")
        builder.add_class("Customer")
        builder.add_relationship("has_customer", "Order", "Customer")
        assert "has_customer" in builder.get_properties()

    def test_add_relationship_missing_domain(self) -> None:
        """Test adding relationship with missing domain class raises error."""
        builder = OntologyBuilder("http://test.com/test.owl")
        builder.add_class("Customer")
        with pytest.raises(ValueError, match="Domain class"):
            builder.add_relationship("has_order", "Order", "Customer")

    def test_add_relationship_missing_range(self) -> None:
        """Test adding relationship with missing range class raises error."""
        builder = OntologyBuilder("http://test.com/test.owl")
        builder.add_class("Order")
        with pytest.raises(ValueError, match="Range class"):
            builder.add_relationship("has_customer", "Order", "Customer")

    def test_save_ontology(self, tmp_path: Path) -> None:
        """Test saving ontology to file."""
        builder = OntologyBuilder("http://test.com/test.owl")
        builder.add_class("Order", ["quantity"])

        output = tmp_path / "output.owl"
        builder.save(str(output))
        assert output.exists()
        assert output.stat().st_size > 0

    def test_save_creates_parent_dirs(self, tmp_path: Path) -> None:
        """Test that save creates parent directories if needed."""
        builder = OntologyBuilder("http://test.com/test.owl")
        builder.add_class("Order")

        output = tmp_path / "subdir" / "deep" / "output.owl"
        builder.save(str(output))
        assert output.exists()

    def test_method_chaining(self) -> None:
        """Test fluent API method chaining."""
        builder = OntologyBuilder("http://test.com/test.owl")
        result = (
            builder
            .add_class("Order", ["qty"])
            .add_class("Customer", ["name"])
            .add_relationship("has_customer", "Order", "Customer")
        )
        assert result is builder
        assert len(builder.get_classes()) == 2


class TestOntologyValidator:
    """Tests for OntologyValidator."""

    def test_initialization(self, sample_ontology: str) -> None:
        """Test validator can load ontology."""
        validator = OntologyValidator(sample_ontology)
        assert validator.ontology is not None

    def test_initialization_missing_file(self) -> None:
        """Test initialization with missing file raises error."""
        with pytest.raises(FileNotFoundError):
            OntologyValidator("nonexistent.owl")

    def test_validate_valid_action(self, validator: OntologyValidator) -> None:
        """Test validation of valid action passes."""
        action = {
            "entity_type": "Order",
            "operation": "create",
            "data": {"quantity": 5, "price": 100.0, "discount": 0.1},
        }
        result = validator.validate(action)
        assert result.is_valid is True
        assert len(result.violations) == 0

    def test_validate_unknown_entity(self, validator: OntologyValidator) -> None:
        """Test validation rejects unknown entity types."""
        action = {
            "entity_type": "UnknownEntity",
            "operation": "create",
            "data": {},
        }
        result = validator.validate(action)
        assert result.is_valid is False
        assert "Unknown entity type" in result.message

    def test_validate_missing_entity_type(self, validator: OntologyValidator) -> None:
        """Test validation rejects missing entity type."""
        action = {"operation": "create", "data": {}}
        result = validator.validate(action)
        assert result.is_valid is False
        assert "Missing entity_type" in result.message

    def test_validate_with_custom_rule(self, validator: OntologyValidator) -> None:
        """Test validation with custom rules."""
        validator.add_rule("Order", "quantity", lambda x: x > 0, "Must be positive")

        valid_action = {
            "entity_type": "Order",
            "operation": "create",
            "data": {"quantity": 5},
        }
        result = validator.validate(valid_action)
        assert result.is_valid is True

        invalid_action = {
            "entity_type": "Order",
            "operation": "create",
            "data": {"quantity": -5},
        }
        result = validator.validate(invalid_action)
        assert result.is_valid is False
        assert len(result.violations) == 1

    def test_validate_batch(self, validator: OntologyValidator) -> None:
        """Test batch validation."""
        actions = [
            {"entity_type": "Order", "operation": "create", "data": {}},
            {"entity_type": "Customer", "operation": "create", "data": {}},
            {"entity_type": "Unknown", "operation": "create", "data": {}},
        ]
        results = validator.validate_batch(actions)
        assert len(results) == 3
        assert results[0].is_valid is True
        assert results[1].is_valid is True
        assert results[2].is_valid is False

    def test_get_entity_schema(self, validator: OntologyValidator) -> None:
        """Test retrieving entity schema."""
        schema = validator.get_entity_schema("Order")
        assert schema["name"] == "Order"
        assert len(schema["properties"]) > 0
        assert any(p["name"] == "quantity" for p in schema["properties"])

    def test_get_entity_schema_includes_relationships(self, validator: OntologyValidator) -> None:
        """Test that schema includes relationships."""
        schema = validator.get_entity_schema("Order")
        assert len(schema["relationships"]) > 0
        rel_names = [r["name"] for r in schema["relationships"]]
        assert "has_customer" in rel_names

    def test_get_entity_schema_unknown_entity(self, validator: OntologyValidator) -> None:
        """Test schema retrieval for unknown entity raises error."""
        with pytest.raises(ValueError, match="not found"):
            validator.get_entity_schema("NonExistent")

    def test_get_all_entities(self, validator: OntologyValidator) -> None:
        """Test listing all entities."""
        entities = validator.get_all_entities()
        assert "Order" in entities
        assert "Customer" in entities
        assert "Product" in entities

    def test_validation_result_to_dict(self) -> None:
        """Test ValidationResult serialization."""
        result = ValidationResult(
            is_valid=False,
            message="Test failed",
            violations=["error 1", "error 2"],
        )
        d = result.to_dict()
        assert d["is_valid"] is False
        assert len(d["violations"]) == 2

    def test_cache_clearing(self, validator: OntologyValidator) -> None:
        """Test cache clearing."""
        # Populate cache
        validator.get_entity_schema("Order")
        assert "Order" in validator._entity_cache

        # Clear cache
        validator.clear_cache()
        assert len(validator._entity_cache) == 0
