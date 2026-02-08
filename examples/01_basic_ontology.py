"""
Example 1: Basic Ontology Creation and Validation

This example demonstrates:
- Creating a simple business ontology programmatically
- Defining entities and relationships
- Adding validation rules
- Validating actions against the ontology

Run:
    python examples/01_basic_ontology.py
"""

import sys
from pathlib import Path

# Add src to path for running examples directly
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ontology_firewall import OntologyBuilder, OntologyValidator, BusinessRules
from ontology_firewall.core.validator import CommonValidators
from ontology_firewall.utils.logging import setup_logging


def main() -> None:
    setup_logging(level="INFO")

    print("=" * 60)
    print("Example 1: Basic Ontology Creation and Validation")
    print("=" * 60)

    # Step 1: Build ontology
    print("\n[1] Building sales domain ontology...")
    builder = OntologyBuilder("http://example.com/sales.owl")

    # Define entities
    builder.add_class("Customer", ["customer_id", "name", "email", "tier"])
    builder.add_class("Product", ["product_id", "name", "price", "stock"])
    builder.add_class("Order", ["order_id", "quantity", "discount", "total"])

    # Define relationships
    builder.add_relationship("has_customer", "Order", "Customer")
    builder.add_relationship("has_product", "Order", "Product")

    # Save ontology
    output_path = Path("ontologies/sales_basic.owl")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    builder.save(str(output_path))
    print(f"   Ontology saved to: {output_path}")

    # Step 2: Create validator
    print("\n[2] Setting up validator with business rules...")
    validator = OntologyValidator(str(output_path))

    # Add business rules
    rules = BusinessRules()
    rules.add_constraint(
        "Order", "quantity", CommonValidators.positive,
        "Quantity must be greater than 0"
    )
    rules.add_constraint(
        "Order", "discount", CommonValidators.percentage,
        "Discount must be between 0 and 1 (0-100%)"
    )
    rules.add_constraint(
        "Product", "price", CommonValidators.non_negative,
        "Price cannot be negative"
    )
    rules.add_constraint(
        "Product", "stock", CommonValidators.non_negative,
        "Stock cannot be negative"
    )
    print(f"   Added {rules.rule_count()} validation rules")

    # Step 3: Test valid action
    print("\n[3] Testing VALID order...")
    valid_action = {
        "entity_type": "Order",
        "operation": "create",
        "data": {
            "order_id": "ORD-001",
            "quantity": 5,
            "discount": 0.1,  # 10% discount
            "total": 450.00,
        },
    }

    result = validator.validate(valid_action)
    violations = rules.validate("Order", valid_action["data"])

    print(f"   Ontology validation: {'PASS' if result.is_valid else 'FAIL'}")
    print(f"   Business rules: {'PASS' if not violations else 'FAIL'}")

    # Step 4: Test invalid action (negative quantity)
    print("\n[4] Testing INVALID order (negative quantity)...")
    invalid_action = {
        "entity_type": "Order",
        "operation": "create",
        "data": {
            "order_id": "ORD-002",
            "quantity": -3,  # INVALID: negative quantity
            "discount": 0.15,
            "total": -180.00,
        },
    }

    result = validator.validate(invalid_action)
    violations = rules.validate("Order", invalid_action["data"])

    print(f"   Ontology validation: {'PASS' if result.is_valid else 'FAIL'}")
    print(f"   Business rules: {'PASS' if not violations else 'FAIL'}")

    if violations:
        print("\n   Violations detected:")
        for v in violations:
            print(f"   - {v.message}")

    # Step 5: Test invalid discount
    print("\n[5] Testing INVALID order (discount > 100%)...")
    invalid_discount = {
        "entity_type": "Order",
        "operation": "create",
        "data": {
            "order_id": "ORD-003",
            "quantity": 10,
            "discount": 1.5,  # INVALID: 150% discount
            "total": -250.00,
        },
    }

    violations = rules.validate("Order", invalid_discount["data"])

    if violations:
        print("   Validation failed:")
        for v in violations:
            print(f"   - {v.message}")

    # Step 6: Test unknown entity type
    print("\n[6] Testing UNKNOWN entity type...")
    unknown_action = {
        "entity_type": "Invoice",  # Not in ontology
        "operation": "create",
        "data": {"amount": 100},
    }

    result = validator.validate(unknown_action)
    print(f"   Result: {'PASS' if result.is_valid else 'FAIL'}")
    print(f"   Message: {result.message}")

    # Step 7: Show entity schema
    print("\n[7] Entity Schema for 'Order':")
    schema = validator.get_entity_schema("Order")
    print(f"   Properties: {[p['name'] for p in schema['properties']]}")
    print(f"   Relationships: {[r['name'] for r in schema['relationships']]}")

    # Step 8: List all entities
    print("\n[8] All entities in ontology:")
    for entity in validator.get_all_entities():
        print(f"   - {entity}")

    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
