"""
Integration tests for the validated agent workflow.
"""

import pytest
from pathlib import Path

from ontology_firewall import OntologyBuilder, OntologyValidator, BusinessRules
from ontology_firewall.core.validator import CommonValidators
from ontology_firewall.agents.base_agent import AgentAction
from ontology_firewall.agents.validated_agent import ValidatedAgent, ValidationError


@pytest.fixture
def workflow_ontology(tmp_path: Path) -> str:
    """Create ontology for workflow testing."""
    builder = OntologyBuilder("http://test.com/workflow.owl")
    builder.add_class("Order", ["quantity", "discount", "total", "status"])
    builder.add_class("Customer", ["name", "email"])
    builder.add_class("Product", ["name", "price", "stock"])
    builder.add_relationship("has_customer", "Order", "Customer")
    builder.add_relationship("has_product", "Order", "Product")

    path = str(tmp_path / "workflow.owl")
    builder.save(path)
    return path


@pytest.fixture
def workflow_rules() -> BusinessRules:
    """Create rules for workflow testing."""
    rules = BusinessRules()
    rules.add_constraint("Order", "quantity", CommonValidators.positive, "Quantity must be positive")
    rules.add_constraint("Order", "discount", CommonValidators.percentage, "Discount 0-100%")
    rules.add_constraint("Order", "total", CommonValidators.non_negative, "Total non-negative")
    rules.add_constraint(
        "Order", "status",
        CommonValidators.one_of(["pending", "confirmed", "shipped"]),
        "Invalid status",
    )
    return rules


@pytest.fixture
def agent(workflow_ontology: str, workflow_rules: BusinessRules) -> ValidatedAgent:
    """Create validated agent for testing."""
    validator = OntologyValidator(workflow_ontology)

    def mock_planner(request: str) -> AgentAction:
        """Parse simple request format: entity:operation:key=val,key=val"""
        parts = request.split(":")
        entity_type = parts[0] if len(parts) > 0 else "Order"
        operation = parts[1] if len(parts) > 1 else "create"
        data = {}
        if len(parts) > 2:
            for pair in parts[2].split(","):
                if "=" in pair:
                    k, v = pair.split("=", 1)
                    # Try to parse as number
                    try:
                        data[k] = int(v)
                    except ValueError:
                        try:
                            data[k] = float(v)
                        except ValueError:
                            data[k] = v

        return AgentAction(entity_type=entity_type, operation=operation, data=data)

    return ValidatedAgent(
        name="test-agent",
        validator=validator,
        rules=workflow_rules,
        plan_fn=mock_planner,
        strict_mode=False,
    )


class TestValidatedAgentWorkflow:
    """Integration tests for the complete agent workflow."""

    def test_valid_order_creation(self, agent: ValidatedAgent) -> None:
        """Test creating a valid order through the agent."""
        result = agent.run("Order:create:quantity=5,discount=0.1,total=100,status=pending")
        assert result.success is True

    def test_invalid_quantity_blocked(self, agent: ValidatedAgent) -> None:
        """Test that negative quantity is blocked."""
        result = agent.run("Order:create:quantity=-5,discount=0.1,total=100,status=pending")
        assert result.success is False
        assert "Validation failed" in result.error

    def test_invalid_discount_blocked(self, agent: ValidatedAgent) -> None:
        """Test that invalid discount is blocked."""
        result = agent.run("Order:create:quantity=5,discount=1.5,total=100,status=pending")
        assert result.success is False

    def test_invalid_status_blocked(self, agent: ValidatedAgent) -> None:
        """Test that invalid status value is blocked."""
        result = agent.run("Order:update:quantity=5,discount=0.1,total=100,status=invalid")
        assert result.success is False

    def test_unknown_entity_blocked(self, agent: ValidatedAgent) -> None:
        """Test that unknown entity type is blocked."""
        result = agent.run("Invoice:create:amount=500")
        assert result.success is False

    def test_multiple_actions_tracked(self, agent: ValidatedAgent) -> None:
        """Test that action history is maintained."""
        agent.run("Order:create:quantity=5,discount=0.1,total=100,status=pending")
        agent.run("Order:create:quantity=-3,discount=0.1,total=50,status=pending")
        agent.run("Order:update:quantity=10,discount=0.2,total=200,status=confirmed")

        history = agent.get_history()
        assert len(history) == 3
        assert history[0]["success"] is True
        assert history[1]["success"] is False
        assert history[2]["success"] is True

    def test_validation_statistics(self, agent: ValidatedAgent) -> None:
        """Test validation statistics tracking."""
        agent.run("Order:create:quantity=5,discount=0.1,total=100,status=pending")
        agent.run("Order:create:quantity=-3,discount=0.1,total=50,status=pending")

        stats = agent.get_validation_stats()
        assert stats["total"] == 2
        assert stats["passed"] == 1
        assert stats["failed"] == 1
        assert stats["pass_rate"] == 50.0

    def test_validate_only_dry_run(self, agent: ValidatedAgent) -> None:
        """Test dry-run validation without execution."""
        action = AgentAction(
            entity_type="Order",
            operation="create",
            data={"quantity": 5, "discount": 0.1, "total": 100, "status": "pending"},
        )
        result = agent.validate_only(action)
        assert result["is_valid"] is True
        assert result["ontology_valid"] is True

    def test_validate_only_invalid(self, agent: ValidatedAgent) -> None:
        """Test dry-run validation catches errors."""
        action = AgentAction(
            entity_type="Order",
            operation="create",
            data={"quantity": -5, "discount": 2.0, "total": -100},
        )
        result = agent.validate_only(action)
        assert result["is_valid"] is False
        assert result["error_count"] >= 2


class TestAgentStrictMode:
    """Tests for strict vs lenient validation modes."""

    def test_strict_mode_blocks_warnings(self, workflow_ontology: str) -> None:
        """Test that strict mode blocks on warnings."""
        validator = OntologyValidator(workflow_ontology)
        rules = BusinessRules()
        rules.add_constraint(
            "Order", "discount", lambda x: x < 0.5,
            "High discount warning", severity="warning"
        )

        agent = ValidatedAgent(
            name="strict-agent",
            validator=validator,
            rules=rules,
            plan_fn=lambda r: AgentAction(
                entity_type="Order",
                operation="create",
                data={"discount": 0.8},
            ),
            strict_mode=True,
        )

        result = agent.run("test")
        assert result.success is False

    def test_lenient_mode_allows_warnings(self, workflow_ontology: str) -> None:
        """Test that lenient mode allows warnings through."""
        validator = OntologyValidator(workflow_ontology)
        rules = BusinessRules()
        rules.add_constraint(
            "Order", "discount", lambda x: x < 0.5,
            "High discount warning", severity="warning"
        )

        agent = ValidatedAgent(
            name="lenient-agent",
            validator=validator,
            rules=rules,
            plan_fn=lambda r: AgentAction(
                entity_type="Order",
                operation="create",
                data={"discount": 0.8},
            ),
            strict_mode=False,
        )

        result = agent.run("test")
        assert result.success is True
