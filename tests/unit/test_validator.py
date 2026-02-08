"""
Unit tests for BusinessRules and CommonValidators.
"""

import pytest

from ontology_firewall import BusinessRules, BusinessRule, RuleViolation
from ontology_firewall.core.validator import CommonValidators, ValidationSummary


class TestBusinessRules:
    """Tests for BusinessRules engine."""

    def test_create_empty_rules(self) -> None:
        """Test creating empty rules collection."""
        rules = BusinessRules()
        assert rules.rule_count() == 0

    def test_add_constraint(self) -> None:
        """Test adding a constraint."""
        rules = BusinessRules()
        rules.add_constraint("Order", "quantity", lambda x: x > 0, "Must be positive")
        assert rules.rule_count() == 1

    def test_add_multiple_constraints(self) -> None:
        """Test adding multiple constraints."""
        rules = BusinessRules()
        rules.add_constraint("Order", "quantity", lambda x: x > 0, "Positive")
        rules.add_constraint("Order", "discount", lambda x: 0 <= x <= 1, "Percentage")
        rules.add_constraint("Product", "price", lambda x: x >= 0, "Non-negative")
        assert rules.rule_count() == 3

    def test_method_chaining(self) -> None:
        """Test fluent API chaining."""
        rules = BusinessRules()
        result = (
            rules
            .add_constraint("Order", "qty", lambda x: x > 0, "Positive")
            .add_constraint("Order", "disc", lambda x: x >= 0, "Non-neg")
        )
        assert result is rules
        assert rules.rule_count() == 2

    def test_validate_valid_data(self, business_rules: BusinessRules) -> None:
        """Test validation of valid data returns no violations."""
        violations = business_rules.validate("Order", {"quantity": 10, "discount": 0.2, "price": 50.0})
        assert len(violations) == 0

    def test_validate_invalid_quantity(self, business_rules: BusinessRules) -> None:
        """Test negative quantity is caught."""
        violations = business_rules.validate("Order", {"quantity": -5, "discount": 0.2})
        assert len(violations) == 1
        assert "positive" in violations[0].message.lower()

    def test_validate_invalid_discount(self, business_rules: BusinessRules) -> None:
        """Test invalid discount range is caught."""
        violations = business_rules.validate("Order", {"quantity": 10, "discount": 1.5})
        assert len(violations) == 1
        assert "discount" in violations[0].message.lower()

    def test_validate_multiple_violations(self, business_rules: BusinessRules) -> None:
        """Test detection of multiple violations."""
        violations = business_rules.validate("Order", {"quantity": -10, "discount": 2.0})
        assert len(violations) == 2

    def test_validate_unknown_entity(self, business_rules: BusinessRules) -> None:
        """Test validation of unknown entity returns no violations."""
        violations = business_rules.validate("UnknownEntity", {"field": "value"})
        assert len(violations) == 0

    def test_validate_missing_field(self, business_rules: BusinessRules) -> None:
        """Test that missing fields are not validated (no false positives)."""
        violations = business_rules.validate("Order", {"other_field": "value"})
        assert len(violations) == 0

    def test_validate_full_summary(self) -> None:
        """Test full validation summary."""
        rules = BusinessRules()
        rules.add_constraint("Order", "qty", lambda x: x > 0, "Positive", severity="error")
        rules.add_constraint("Order", "disc", lambda x: x < 0.5, "Too high", severity="warning")

        summary = rules.validate_full("Order", {"qty": -1, "disc": 0.8})
        assert isinstance(summary, ValidationSummary)
        assert summary.is_valid is False
        assert len(summary.violations) == 1  # Only error
        assert len(summary.warnings) == 1
        assert summary.rules_checked == 2

    def test_validate_full_valid(self) -> None:
        """Test full validation summary for valid data."""
        rules = BusinessRules()
        rules.add_constraint("Order", "qty", lambda x: x > 0, "Positive")

        summary = rules.validate_full("Order", {"qty": 5})
        assert summary.is_valid is True
        assert len(summary.violations) == 0

    def test_get_rules_for_entity(self, business_rules: BusinessRules) -> None:
        """Test getting rules for specific entity."""
        order_rules = business_rules.get_rules_for_entity("Order")
        assert len(order_rules) == 3  # quantity, discount, price

        product_rules = business_rules.get_rules_for_entity("Product")
        assert len(product_rules) == 2  # price, stock

        unknown_rules = business_rules.get_rules_for_entity("Unknown")
        assert len(unknown_rules) == 0

    def test_get_all_entity_types(self, business_rules: BusinessRules) -> None:
        """Test listing all entity types."""
        types = business_rules.get_all_entity_types()
        assert "Order" in types
        assert "Product" in types

    def test_clear_rules(self, business_rules: BusinessRules) -> None:
        """Test clearing all rules."""
        assert business_rules.rule_count() > 0
        business_rules.clear()
        assert business_rules.rule_count() == 0

    def test_severity_levels(self) -> None:
        """Test different severity levels."""
        rules = BusinessRules()
        rules.add_constraint("Order", "qty", lambda x: x > 0, "Error", severity="error")
        rules.add_constraint("Order", "disc", lambda x: x < 0.5, "Warning", severity="warning")
        rules.add_constraint("Order", "note", lambda x: len(x) < 100, "Info", severity="info")

        order_rules = rules.get_rules_for_entity("Order")
        severities = {r.severity for r in order_rules}
        assert severities == {"error", "warning", "info"}

    def test_validator_exception_handling(self) -> None:
        """Test that validator exceptions are handled gracefully."""
        rules = BusinessRules()
        rules.add_constraint("Order", "data", lambda x: x["key"] > 0, "Check nested")

        # Pass invalid data that will cause the validator to throw
        violations = rules.validate("Order", {"data": "not a dict"})
        assert len(violations) == 1
        assert "error" in violations[0].message.lower() or "Error" in violations[0].message


class TestRuleViolation:
    """Tests for RuleViolation."""

    def test_violation_to_dict(self) -> None:
        """Test violation serialization."""
        rule = BusinessRule(
            entity_type="Order",
            field_name="quantity",
            validator=lambda x: x > 0,
            error_message="Must be positive",
        )
        violation = RuleViolation(
            rule=rule,
            actual_value=-5,
            message="quantity: Must be positive (got: -5)",
        )
        d = violation.to_dict()
        assert d["entity_type"] == "Order"
        assert d["field"] == "quantity"
        assert d["severity"] == "error"
        assert "-5" in d["actual_value"]


class TestBusinessRule:
    """Tests for BusinessRule dataclass."""

    def test_check_valid(self) -> None:
        """Test rule check with valid value."""
        rule = BusinessRule(
            entity_type="Order",
            field_name="quantity",
            validator=lambda x: x > 0,
            error_message="Must be positive",
        )
        assert rule.check(5) is True

    def test_check_invalid(self) -> None:
        """Test rule check with invalid value."""
        rule = BusinessRule(
            entity_type="Order",
            field_name="quantity",
            validator=lambda x: x > 0,
            error_message="Must be positive",
        )
        assert rule.check(-5) is False

    def test_check_exception(self) -> None:
        """Test rule check with exception returns False."""
        rule = BusinessRule(
            entity_type="Order",
            field_name="data",
            validator=lambda x: x["key"] > 0,
            error_message="Check nested",
        )
        assert rule.check("not a dict") is False


class TestCommonValidators:
    """Tests for CommonValidators."""

    def test_positive(self) -> None:
        assert CommonValidators.positive(5) is True
        assert CommonValidators.positive(0.1) is True
        assert CommonValidators.positive(0) is False
        assert CommonValidators.positive(-1) is False

    def test_non_negative(self) -> None:
        assert CommonValidators.non_negative(5) is True
        assert CommonValidators.non_negative(0) is True
        assert CommonValidators.non_negative(-1) is False

    def test_percentage(self) -> None:
        assert CommonValidators.percentage(0) is True
        assert CommonValidators.percentage(0.5) is True
        assert CommonValidators.percentage(1) is True
        assert CommonValidators.percentage(-0.1) is False
        assert CommonValidators.percentage(1.1) is False

    def test_not_empty(self) -> None:
        assert CommonValidators.not_empty("hello") is True
        assert CommonValidators.not_empty("") is False
        assert CommonValidators.not_empty("   ") is False
        assert CommonValidators.not_empty(None) is False

    def test_is_positive_integer(self) -> None:
        assert CommonValidators.is_positive_integer(1) is True
        assert CommonValidators.is_positive_integer(100) is True
        assert CommonValidators.is_positive_integer(0) is False
        assert CommonValidators.is_positive_integer(-1) is False
        assert CommonValidators.is_positive_integer(1.5) is False

    def test_max_length(self) -> None:
        validator = CommonValidators.max_length(5)
        assert validator("abc") is True
        assert validator("abcde") is True
        assert validator("abcdef") is False

    def test_min_length(self) -> None:
        validator = CommonValidators.min_length(3)
        assert validator("abc") is True
        assert validator("abcd") is True
        assert validator("ab") is False

    def test_in_range(self) -> None:
        validator = CommonValidators.in_range(0, 100)
        assert validator(0) is True
        assert validator(50) is True
        assert validator(100) is True
        assert validator(-1) is False
        assert validator(101) is False

    def test_one_of(self) -> None:
        validator = CommonValidators.one_of(["a", "b", "c"])
        assert validator("a") is True
        assert validator("b") is True
        assert validator("d") is False

    def test_matches_pattern(self) -> None:
        validator = CommonValidators.matches_pattern(r"^[A-Z]{3}-\d{3}$")
        assert validator("ABC-123") is True
        assert validator("XYZ-999") is True
        assert validator("abc-123") is False
        assert validator("AB-12") is False


class TestValidationSummary:
    """Tests for ValidationSummary."""

    def test_to_dict(self) -> None:
        """Test summary serialization."""
        summary = ValidationSummary(
            entity_type="Order",
            is_valid=True,
            rules_checked=5,
        )
        d = summary.to_dict()
        assert d["entity_type"] == "Order"
        assert d["is_valid"] is True
        assert d["rules_checked"] == 5
        assert d["error_count"] == 0
