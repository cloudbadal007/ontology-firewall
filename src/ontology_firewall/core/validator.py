"""
Business rule validation for ontology-grounded agents.

This module provides a flexible business rules engine that can define
and enforce domain-specific constraints on entity data.

Example:
    >>> from ontology_firewall.core.validator import BusinessRules, CommonValidators
    >>> rules = BusinessRules()
    >>> rules.add_constraint("Order", "quantity", CommonValidators.positive, "Must be > 0")
    >>> violations = rules.validate("Order", {"quantity": -5})
    >>> print(violations[0].message)
    'quantity: Must be > 0 (got: -5)'
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable

logger = logging.getLogger(__name__)


@dataclass
class BusinessRule:
    """Represents a single business rule constraint.

    Attributes:
        entity_type: The entity this rule applies to.
        field_name: The specific field being constrained.
        validator: Callable that returns True if value is valid.
        error_message: Human-readable error for violations.
        severity: Severity level - "error", "warning", or "info".
    """

    entity_type: str
    field_name: str
    validator: Callable[[Any], bool]
    error_message: str
    severity: str = "error"

    def check(self, value: Any) -> bool:
        """
        Check if a value satisfies this rule.

        Args:
            value: The value to validate.

        Returns:
            True if the value passes validation.
        """
        try:
            return self.validator(value)
        except Exception as exc:
            logger.error("Rule check failed for %s.%s: %s", self.entity_type, self.field_name, exc)
            return False


@dataclass
class RuleViolation:
    """Represents a violation of a business rule.

    Attributes:
        rule: The BusinessRule that was violated.
        actual_value: The value that caused the violation.
        message: Human-readable violation description.
    """

    rule: BusinessRule
    actual_value: Any
    message: str

    def to_dict(self) -> dict[str, Any]:
        """Convert violation to dictionary."""
        return {
            "entity_type": self.rule.entity_type,
            "field": self.rule.field_name,
            "severity": self.rule.severity,
            "message": self.message,
            "actual_value": str(self.actual_value),
        }


@dataclass
class ValidationSummary:
    """Summary of all validation results.

    Attributes:
        entity_type: The entity type that was validated.
        is_valid: Whether all rules passed.
        violations: List of rule violations found.
        warnings: List of warning-level violations.
        rules_checked: Total number of rules checked.
    """

    entity_type: str
    is_valid: bool
    violations: list[RuleViolation] = field(default_factory=list)
    warnings: list[RuleViolation] = field(default_factory=list)
    rules_checked: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert summary to dictionary."""
        return {
            "entity_type": self.entity_type,
            "is_valid": self.is_valid,
            "rules_checked": self.rules_checked,
            "error_count": len(self.violations),
            "warning_count": len(self.warnings),
            "violations": [v.to_dict() for v in self.violations],
            "warnings": [w.to_dict() for w in self.warnings],
        }


class BusinessRules:
    """
    Manages collection of business rules for validation.

    Provides a registry of validation rules organized by entity type,
    with support for different severity levels and batch validation.

    Example:
        >>> rules = BusinessRules()
        >>> rules.add_constraint("Order", "quantity", lambda x: x > 0, "Quantity must be positive")
        >>> violations = rules.validate("Order", {"quantity": -5})
        >>> assert len(violations) == 1
    """

    def __init__(self) -> None:
        """Initialize empty business rules collection."""
        self.rules: dict[str, list[BusinessRule]] = {}

    def add_constraint(
        self,
        entity_type: str,
        field_name: str,
        validator: Callable[[Any], bool],
        error_msg: str,
        severity: str = "error",
    ) -> "BusinessRules":
        """
        Add a validation constraint.

        Args:
            entity_type: Entity class name.
            field_name: Field to validate.
            validator: Function that returns True if valid.
            error_msg: Error message for violations.
            severity: "error", "warning", or "info".

        Returns:
            Self for method chaining.
        """
        if entity_type not in self.rules:
            self.rules[entity_type] = []

        rule = BusinessRule(
            entity_type=entity_type,
            field_name=field_name,
            validator=validator,
            error_message=error_msg,
            severity=severity,
        )

        self.rules[entity_type].append(rule)
        logger.debug("Added %s rule: %s.%s", severity, entity_type, field_name)
        return self

    def validate(self, entity_type: str, data: dict[str, Any]) -> list[RuleViolation]:
        """
        Validate data against all rules for entity type.

        Args:
            entity_type: Type of entity being validated.
            data: Dictionary of field values.

        Returns:
            List of violations (empty if all valid).
        """
        violations: list[RuleViolation] = []

        if entity_type not in self.rules:
            return violations

        for rule in self.rules[entity_type]:
            if rule.field_name in data:
                value = data[rule.field_name]

                try:
                    if not rule.validator(value):
                        violation = RuleViolation(
                            rule=rule,
                            actual_value=value,
                            message=f"{rule.field_name}: {rule.error_message} (got: {value})",
                        )
                        violations.append(violation)
                        logger.warning("Rule violation: %s", violation.message)
                except Exception as exc:
                    logger.error("Error validating %s: %s", rule.field_name, exc)
                    violations.append(
                        RuleViolation(
                            rule=rule,
                            actual_value=value,
                            message=f"{rule.field_name}: Validation error - {exc}",
                        )
                    )

        return violations

    def validate_full(self, entity_type: str, data: dict[str, Any]) -> ValidationSummary:
        """
        Validate data and return a full summary with errors and warnings.

        Args:
            entity_type: Type of entity being validated.
            data: Dictionary of field values.

        Returns:
            ValidationSummary with errors, warnings, and metadata.
        """
        all_violations = self.validate(entity_type, data)

        errors = [v for v in all_violations if v.rule.severity == "error"]
        warnings = [v for v in all_violations if v.rule.severity == "warning"]

        rules_checked = 0
        if entity_type in self.rules:
            rules_checked = sum(1 for r in self.rules[entity_type] if r.field_name in data)

        return ValidationSummary(
            entity_type=entity_type,
            is_valid=len(errors) == 0,
            violations=errors,
            warnings=warnings,
            rules_checked=rules_checked,
        )

    def get_rules_for_entity(self, entity_type: str) -> list[BusinessRule]:
        """Get all rules for a specific entity type."""
        return self.rules.get(entity_type, [])

    def get_all_entity_types(self) -> list[str]:
        """Get all entity types that have rules defined."""
        return sorted(self.rules.keys())

    def rule_count(self) -> int:
        """Get total number of rules across all entity types."""
        return sum(len(rules) for rules in self.rules.values())

    def clear(self) -> None:
        """Remove all rules."""
        self.rules.clear()
        logger.debug("All business rules cleared")


class CommonValidators:
    """Collection of reusable validator functions.

    Provides static methods and factory functions for common
    validation patterns like range checks, string validation, etc.

    Example:
        >>> rules = BusinessRules()
        >>> rules.add_constraint("Product", "price", CommonValidators.non_negative, "No negatives")
    """

    @staticmethod
    def positive(x: Any) -> bool:
        """Value must be positive (> 0)."""
        return x > 0

    @staticmethod
    def non_negative(x: Any) -> bool:
        """Value must be non-negative (>= 0)."""
        return x >= 0

    @staticmethod
    def percentage(x: Any) -> bool:
        """Value must be between 0 and 1 (inclusive)."""
        return 0 <= x <= 1

    @staticmethod
    def not_empty(x: Any) -> bool:
        """String must not be empty or whitespace-only."""
        return bool(x and str(x).strip())

    @staticmethod
    def is_positive_integer(x: Any) -> bool:
        """Value must be a positive integer."""
        return isinstance(x, int) and x > 0

    @staticmethod
    def max_length(n: int) -> Callable[[Any], bool]:
        """Returns validator that checks max string length.

        Args:
            n: Maximum allowed length.

        Returns:
            Validator function.
        """
        return lambda x: len(str(x)) <= n

    @staticmethod
    def min_length(n: int) -> Callable[[Any], bool]:
        """Returns validator that checks min string length.

        Args:
            n: Minimum required length.

        Returns:
            Validator function.
        """
        return lambda x: len(str(x)) >= n

    @staticmethod
    def in_range(min_val: float, max_val: float) -> Callable[[Any], bool]:
        """Returns validator for numeric range (inclusive).

        Args:
            min_val: Minimum allowed value.
            max_val: Maximum allowed value.

        Returns:
            Validator function.
        """
        return lambda x: min_val <= x <= max_val

    @staticmethod
    def one_of(allowed_values: list[Any]) -> Callable[[Any], bool]:
        """Returns validator that checks if value is in allowed set.

        Args:
            allowed_values: List of acceptable values.

        Returns:
            Validator function.
        """
        return lambda x: x in allowed_values

    @staticmethod
    def matches_pattern(pattern: str) -> Callable[[Any], bool]:
        """Returns validator that checks regex pattern match.

        Args:
            pattern: Regular expression pattern.

        Returns:
            Validator function.
        """
        import re

        compiled = re.compile(pattern)
        return lambda x: bool(compiled.match(str(x)))
