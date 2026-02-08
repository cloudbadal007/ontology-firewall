"""
Example 3: Validation Firewall Pattern

This example demonstrates:
- The complete validation firewall pattern
- How the firewall catches different types of invalid actions
- Audit logging of all validation decisions
- Integration with the ValidatedAgent

Run:
    python examples/03_validation_firewall.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ontology_firewall import OntologyBuilder, OntologyValidator, BusinessRules
from ontology_firewall.core.validator import CommonValidators
from ontology_firewall.agents.base_agent import AgentAction
from ontology_firewall.agents.validated_agent import ValidatedAgent, ValidationError
from ontology_firewall.utils.logging import setup_logging


def build_sales_ontology() -> str:
    """Build and save a sales ontology, returning the file path."""
    builder = OntologyBuilder("http://example.com/sales_firewall.owl")

    builder.add_class("Customer", ["customer_id", "name", "email", "tier"])
    builder.add_class("Product", ["product_id", "name", "price", "stock", "category"])
    builder.add_class("Order", ["order_id", "quantity", "discount", "total", "status"])
    builder.add_class("Payment", ["payment_id", "amount", "method", "status"])

    builder.add_relationship("has_customer", "Order", "Customer")
    builder.add_relationship("has_product", "Order", "Product")
    builder.add_relationship("has_payment", "Order", "Payment")

    path = "ontologies/sales_firewall.owl"
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    builder.save(path)
    return path


def build_rules() -> BusinessRules:
    """Create comprehensive business rules."""
    rules = BusinessRules()

    # Order rules
    rules.add_constraint("Order", "quantity", CommonValidators.positive,
                         "Quantity must be greater than 0")
    rules.add_constraint("Order", "discount", CommonValidators.percentage,
                         "Discount must be between 0% and 100%")
    rules.add_constraint("Order", "total", CommonValidators.non_negative,
                         "Order total cannot be negative")
    rules.add_constraint("Order", "status",
                         CommonValidators.one_of(["pending", "confirmed", "shipped", "delivered", "cancelled"]),
                         "Invalid order status")

    # Product rules
    rules.add_constraint("Product", "price", CommonValidators.non_negative,
                         "Price cannot be negative")
    rules.add_constraint("Product", "stock", CommonValidators.non_negative,
                         "Stock cannot be negative")
    rules.add_constraint("Product", "name", CommonValidators.not_empty,
                         "Product name cannot be empty")

    # Payment rules
    rules.add_constraint("Payment", "amount", CommonValidators.positive,
                         "Payment amount must be positive")
    rules.add_constraint("Payment", "method",
                         CommonValidators.one_of(["credit_card", "debit_card", "bank_transfer", "paypal"]),
                         "Invalid payment method")

    # Warnings (non-critical)
    rules.add_constraint("Order", "discount",
                         CommonValidators.in_range(0, 0.5),
                         "Discount above 50% requires manager approval",
                         severity="warning")

    return rules


def main() -> None:
    setup_logging(level="INFO")

    print("=" * 60)
    print("Example 3: Validation Firewall Pattern")
    print("=" * 60)

    # Setup
    print("\n[1] Setting up ontology and rules...")
    ontology_path = build_sales_ontology()
    validator = OntologyValidator(ontology_path)
    rules = build_rules()
    print(f"   Ontology: {ontology_path}")
    print(f"   Rules: {rules.rule_count()} constraints loaded")

    # Create a custom planner that simulates AI-generated actions
    def mock_planner(request: str) -> AgentAction:
        """Simulate AI generating an action from natural language."""
        actions_map = {
            "valid_order": AgentAction(
                entity_type="Order",
                operation="create",
                data={"quantity": 10, "discount": 0.15, "total": 850.0, "status": "pending"},
            ),
            "negative_qty": AgentAction(
                entity_type="Order",
                operation="create",
                data={"quantity": -5, "discount": 0.1, "total": -450.0, "status": "pending"},
            ),
            "bad_discount": AgentAction(
                entity_type="Order",
                operation="create",
                data={"quantity": 3, "discount": 2.5, "total": 150.0, "status": "pending"},
            ),
            "unknown_entity": AgentAction(
                entity_type="Invoice",  # Not in ontology
                operation="create",
                data={"amount": 500},
            ),
            "bad_status": AgentAction(
                entity_type="Order",
                operation="update",
                data={"quantity": 5, "discount": 0.1, "total": 200.0, "status": "invalid_status"},
            ),
            "bad_payment": AgentAction(
                entity_type="Payment",
                operation="create",
                data={"amount": -100, "method": "bitcoin", "status": "pending"},
            ),
        }
        return actions_map.get(request, actions_map["valid_order"])

    # Create validated agent (strict mode = warnings also block)
    agent = ValidatedAgent(
        name="sales-firewall-agent",
        validator=validator,
        rules=rules,
        plan_fn=mock_planner,
        strict_mode=False,  # Only block on errors, not warnings
    )

    # Test scenarios
    test_cases = [
        ("valid_order", "Valid order (should PASS)"),
        ("negative_qty", "Negative quantity (should FAIL)"),
        ("bad_discount", "Invalid discount > 100% (should FAIL)"),
        ("unknown_entity", "Unknown entity type (should FAIL)"),
        ("bad_status", "Invalid status value (should FAIL)"),
        ("bad_payment", "Invalid payment (should FAIL)"),
    ]

    print("\n" + "-" * 60)
    print("Running Validation Firewall Tests")
    print("-" * 60)

    for i, (request_key, description) in enumerate(test_cases, 1):
        print(f"\n[{i + 1}] {description}")
        result = agent.run(request_key)

        if result.success:
            print(f"   Result: ALLOWED")
            print(f"   Response: {result.result}")
        else:
            print(f"   Result: BLOCKED")
            print(f"   Reason: {result.error}")

    # Show validation statistics
    print("\n" + "-" * 60)
    print("Validation Statistics")
    print("-" * 60)
    stats = agent.get_validation_stats()
    print(f"   Total validations: {stats['total']}")
    print(f"   Passed: {stats['passed']}")
    print(f"   Failed: {stats['failed']}")
    print(f"   Pass rate: {stats['pass_rate']}%")

    # Show audit trail
    print("\n" + "-" * 60)
    print("Audit Trail")
    print("-" * 60)
    for record in agent.get_history():
        status = "PASS" if record["success"] else "FAIL"
        print(f"   [{status}] {record['entity_type']}.{record['operation']} "
              f"(action: {record['action_id'][:8]}..., time: {record['execution_time_ms']:.1f}ms)")
        if record.get("error"):
            error_short = record["error"][:80] + "..." if len(record["error"]) > 80 else record["error"]
            print(f"         Error: {error_short}")

    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
