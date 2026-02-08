"""
Core ontology management for AI agent validation.

This module provides the foundational classes for creating, loading, and
managing ontologies that define business logic and constraints.

Example:
    >>> from ontology_firewall.core.ontology import OntologyValidator
    >>> validator = OntologyValidator("sales.owl")
    >>> result = validator.validate({"entity_type": "Order", "data": {"qty": 5}})
    >>> print(result.is_valid)
    True
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from owlready2 import (
    DataProperty,
    ObjectProperty,
    Thing,
    get_ontology,
)

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of ontology validation.

    Attributes:
        is_valid: Whether the validation passed.
        message: Human-readable summary of the result.
        violations: List of specific violation descriptions.
        metadata: Additional context about the validation.
    """

    is_valid: bool
    message: str
    violations: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "is_valid": self.is_valid,
            "message": self.message,
            "violations": self.violations,
            "metadata": self.metadata,
        }


class OntologyValidator:
    """
    Validates AI agent actions against business ontology.

    The validator loads an OWL ontology and checks that proposed actions
    conform to the entity types, relationships, and constraints defined
    in the ontology.

    Example:
        >>> validator = OntologyValidator("sales.owl")
        >>> result = validator.validate_action("create_order", {"qty": -5})
        >>> print(result.is_valid)  # False - negative quantity
    """

    def __init__(self, ontology_path: str) -> None:
        """
        Initialize validator with ontology file.

        Args:
            ontology_path: Path to OWL ontology file.

        Raises:
            FileNotFoundError: If ontology file does not exist.
            ValueError: If ontology cannot be loaded.
        """
        path = Path(ontology_path)
        if not path.exists():
            raise FileNotFoundError(f"Ontology file not found: {ontology_path}")

        try:
            self.ontology = get_ontology(path.as_uri()).load()
        except Exception as exc:
            raise ValueError(f"Failed to load ontology from {ontology_path}: {exc}") from exc

        self.rules: dict[str, list[dict[str, Any]]] = {}
        self._entity_cache: dict[str, dict[str, Any]] = {}
        logger.info("Loaded ontology from %s", ontology_path)

    def add_rule(
        self,
        entity_type: str,
        field_name: str,
        validator_func: Callable[[Any], bool],
        error_msg: str,
    ) -> None:
        """
        Add a validation rule for an entity field.

        Args:
            entity_type: Name of the entity class (e.g., "Order").
            field_name: Field to validate (e.g., "quantity").
            validator_func: Function that returns True if valid.
            error_msg: Error message if validation fails.
        """
        if entity_type not in self.rules:
            self.rules[entity_type] = []

        self.rules[entity_type].append(
            {
                "field": field_name,
                "validator": validator_func,
                "error": error_msg,
            }
        )
        logger.debug("Added rule for %s.%s", entity_type, field_name)

    def validate(self, action: dict[str, Any]) -> ValidationResult:
        """
        Validate an action against ontology rules.

        Args:
            action: Dictionary with keys:
                - entity_type (str): Name of the entity class.
                - operation (str): Operation type (create, update, delete).
                - data (dict): Field values for the action.

        Returns:
            ValidationResult with is_valid flag and any violations.
        """
        entity_type = action.get("entity_type")
        operation = action.get("operation", "unknown")
        data = action.get("data", {})
        violations: list[str] = []

        if not entity_type:
            return ValidationResult(
                is_valid=False,
                message="Missing entity_type in action",
                violations=["entity_type is required"],
            )

        # Check if entity exists in ontology
        if not self._entity_exists(entity_type):
            return ValidationResult(
                is_valid=False,
                message=f"Unknown entity type: {entity_type}",
                violations=[f"Entity '{entity_type}' not found in ontology"],
            )

        # Apply custom rules
        if entity_type in self.rules:
            for rule in self.rules[entity_type]:
                field_name = rule["field"]
                if field_name in data:
                    value = data[field_name]
                    try:
                        if not rule["validator"](value):
                            violations.append(f"{field_name}: {rule['error']} (got: {value})")
                    except Exception as exc:
                        logger.error("Error validating %s.%s: %s", entity_type, field_name, exc)
                        violations.append(
                            f"{field_name}: Validation error - {exc}"
                        )

        if violations:
            return ValidationResult(
                is_valid=False,
                message=f"Validation failed for {entity_type}.{operation}",
                violations=violations,
                metadata={"entity_type": entity_type, "operation": operation},
            )

        return ValidationResult(
            is_valid=True,
            message=f"Action on {entity_type} is valid",
            metadata={"entity_type": entity_type, "operation": operation},
        )

    def validate_batch(self, actions: list[dict[str, Any]]) -> list[ValidationResult]:
        """
        Validate multiple actions at once.

        Args:
            actions: List of action dictionaries.

        Returns:
            List of ValidationResult objects, one per action.
        """
        return [self.validate(action) for action in actions]

    def get_entity_schema(self, entity_type: str) -> dict[str, Any]:
        """
        Get the schema definition for an entity type.

        Args:
            entity_type: Name of the entity class.

        Returns:
            Dictionary describing entity properties and relationships.

        Raises:
            ValueError: If entity type is not found in ontology.
        """
        if entity_type in self._entity_cache:
            return self._entity_cache[entity_type]

        if not self._entity_exists(entity_type):
            raise ValueError(f"Entity type '{entity_type}' not found in ontology")

        entity_class = getattr(self.ontology, entity_type)
        schema: dict[str, Any] = {
            "name": entity_type,
            "properties": [],
            "relationships": [],
            "rules": [],
        }

        # Extract data properties
        for prop in entity_class.get_class_properties():
            if isinstance(prop, DataProperty):
                schema["properties"].append(
                    {
                        "name": prop.name,
                        "type": "data",
                        "range": str(prop.range) if prop.range else None,
                    }
                )
            elif isinstance(prop, ObjectProperty):
                schema["relationships"].append(
                    {
                        "name": prop.name,
                        "type": "object",
                        "range": str(prop.range) if prop.range else None,
                    }
                )

        # Include rule info
        if entity_type in self.rules:
            schema["rules"] = [
                {"field": r["field"], "description": r["error"]}
                for r in self.rules[entity_type]
            ]

        self._entity_cache[entity_type] = schema
        return schema

    def get_all_entities(self) -> list[str]:
        """
        Get all entity type names defined in the ontology.

        Returns:
            List of entity type names.
        """
        entities = []
        for cls in self.ontology.classes():
            if cls is not Thing:
                entities.append(cls.name)
        return sorted(entities)

    def _entity_exists(self, entity_type: str) -> bool:
        """Check if an entity type exists in the ontology."""
        return hasattr(self.ontology, entity_type) and entity_type in [
            cls.name for cls in self.ontology.classes()
        ]

    def clear_cache(self) -> None:
        """Clear the entity schema cache."""
        self._entity_cache.clear()
        logger.debug("Entity cache cleared")


class OntologyBuilder:
    """
    Helper class to build ontologies programmatically.

    Provides a fluent API for constructing OWL ontologies without
    dealing with OWL syntax directly.

    Example:
        >>> builder = OntologyBuilder("http://example.com/sales.owl")
        >>> builder.add_class("Order", ["quantity", "price", "discount"])
        >>> builder.add_class("Customer", ["customer_id", "name"])
        >>> builder.add_relationship("has_customer", "Order", "Customer")
        >>> builder.save("sales.owl")
    """

    def __init__(self, iri: str) -> None:
        """
        Initialize ontology builder.

        Args:
            iri: IRI (identifier) for the ontology.
        """
        self.iri = iri
        self.onto = get_ontology(iri)
        self._classes: dict[str, type] = {}
        self._properties: dict[str, type] = {}
        logger.info("Created ontology builder for %s", iri)

    def add_class(
        self,
        class_name: str,
        properties: list[str] | None = None,
        parent: str | None = None,
    ) -> "OntologyBuilder":
        """
        Add a class to the ontology.

        Args:
            class_name: Name of the class (e.g., "Customer").
            properties: List of data property names.
            parent: Optional parent class name for inheritance.

        Returns:
            Self for method chaining.
        """
        with self.onto:
            parent_class = Thing
            if parent and parent in self._classes:
                parent_class = self._classes[parent]

            new_class = type(class_name, (parent_class,), {})
            self._classes[class_name] = new_class

            if properties:
                for prop_name in properties:
                    prop_key = f"{class_name}_{prop_name}"
                    prop_type = type(prop_name, (DataProperty,), {"domain": [new_class]})
                    self._properties[prop_key] = prop_type

        logger.debug(
            "Added class '%s' with %d properties",
            class_name,
            len(properties or []),
        )
        return self

    def add_relationship(
        self,
        name: str,
        domain_class: str,
        range_class: str,
    ) -> "OntologyBuilder":
        """
        Add an object property (relationship) between classes.

        Args:
            name: Name of the relationship (e.g., "has_customer").
            domain_class: Source class name.
            range_class: Target class name.

        Returns:
            Self for method chaining.

        Raises:
            ValueError: If domain or range class not found.
        """
        if domain_class not in self._classes:
            raise ValueError(f"Domain class '{domain_class}' not found. Add it first.")
        if range_class not in self._classes:
            raise ValueError(f"Range class '{range_class}' not found. Add it first.")

        with self.onto:
            domain = self._classes[domain_class]
            range_cls = self._classes[range_class]

            rel = type(name, (ObjectProperty,), {"domain": [domain], "range": [range_cls]})
            self._properties[name] = rel

        logger.debug("Added relationship '%s': %s → %s", name, domain_class, range_class)
        return self

    def save(self, filepath: str, format: str = "rdfxml") -> None:
        """
        Save ontology to file.

        Args:
            filepath: Output file path.
            format: Serialization format (default: "rdfxml").
        """
        output_path = Path(filepath)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.onto.save(file=str(output_path), format=format)
        logger.info("Saved ontology to %s", filepath)

    def get_classes(self) -> list[str]:
        """Get list of all class names in the ontology."""
        return list(self._classes.keys())

    def get_properties(self) -> list[str]:
        """Get list of all property names in the ontology."""
        return list(self._properties.keys())
