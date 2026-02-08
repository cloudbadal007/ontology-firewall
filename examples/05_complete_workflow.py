"""
Example 5: Complete End-to-End Workflow

This example demonstrates the full ontology firewall pipeline:
1. Create a database with a realistic schema
2. Extract ontology from the database
3. Add business rules
4. Create validated agent
5. Process multiple requests through the firewall
6. Review audit trail and statistics

Run:
    python examples/05_complete_workflow.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    text,
)

from ontology_firewall import OntologyValidator, BusinessRules
from ontology_firewall.core.schema_extractor import SchemaExtractor
from ontology_firewall.core.validator import CommonValidators
from ontology_firewall.agents.base_agent import AgentAction
from ontology_firewall.agents.validated_agent import ValidatedAgent
from ontology_firewall.utils.logging import setup_logging


def create_ecommerce_database(db_url: str) -> None:
    """Create a realistic e-commerce database."""
    engine = create_engine(db_url)
    metadata = MetaData()

    Table(
        "customers",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("name", String(100), nullable=False),
        Column("email", String(200)),
        Column("tier", String(20), default="standard"),
        Column("credit_limit", Float, default=5000.0),
    )

    Table(
        "products",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("name", String(200), nullable=False),
        Column("sku", String(50)),
        Column("price", Float, nullable=False),
        Column("stock", Integer, default=0),
        Column("category", String(50)),
        Column("weight_kg", Float),
    )

    Table(
        "orders",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("customer_id", Integer, ForeignKey("customers.id")),
        Column("status", String(20), default="pending"),
        Column("total", Float),
        Column("shipping_cost", Float, default=0.0),
        Column("created_at", DateTime),
    )

    Table(
        "order_items",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("order_id", Integer, ForeignKey("orders.id")),
        Column("product_id", Integer, ForeignKey("products.id")),
        Column("quantity", Integer, nullable=False),
        Column("unit_price", Float, nullable=False),
        Column("discount", Float, default=0.0),
    )

    Table(
        "payments",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("order_id", Integer, ForeignKey("orders.id")),
        Column("amount", Float, nullable=False),
        Column("method", String(30)),
        Column("status", String(20), default="pending"),
    )

    metadata.create_all(engine)

    # Insert sample data
    with engine.connect() as conn:
        conn.execute(
            text("INSERT INTO customers (name, email, tier, credit_limit) VALUES (:n, :e, :t, :c)"),
            [
                {"n": "Acme Corp", "e": "acme@example.com", "t": "premium", "c": 50000.0},
                {"n": "Startup Inc", "e": "startup@example.com", "t": "standard", "c": 5000.0},
            ],
        )
        conn.execute(
            text("INSERT INTO products (name, sku, price, stock, category) VALUES (:n, :s, :p, :st, :c)"),
            [
                {"n": "Enterprise Widget", "s": "ENT-001", "p": 499.99, "st": 200, "c": "enterprise"},
                {"n": "Basic Gadget", "s": "BAS-001", "p": 29.99, "st": 1000, "c": "consumer"},
            ],
        )
        conn.commit()


def main() -> None:
    setup_logging(level="INFO")

    print("=" * 70)
    print("  Example 5: Complete End-to-End Workflow")
    print("  Schema Extraction -> Ontology -> Rules -> Validated Agent")
    print("=" * 70)

    # ============================================================
    # PHASE 1: Database Setup
    # ============================================================
    print("\n" + "=" * 40)
    print("PHASE 1: Database Setup")
    print("=" * 40)

    db_path = Path("examples/data/ecommerce.db")
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing DB if present
    if db_path.exists():
        db_path.unlink()

    db_url = f"sqlite:///{db_path}"
    create_ecommerce_database(db_url)
    print(f"   Created e-commerce database: {db_path}")

    # ============================================================
    # PHASE 2: Schema Extraction
    # ============================================================
    print("\n" + "=" * 40)
    print("PHASE 2: Schema Extraction")
    print("=" * 40)

    extractor = SchemaExtractor(db_url)
    schema = extractor.extract()

    print(f"   Extracted {len(schema.tables)} tables:")
    for table in schema.tables:
        cols = ", ".join(c.name for c in table.columns)
        print(f"   - {table.name}: [{cols}]")
        for fk in table.foreign_keys:
            print(f"     FK: {fk.from_column} -> {fk.to_table}.{fk.to_column}")

    # ============================================================
    # PHASE 3: Ontology Generation
    # ============================================================
    print("\n" + "=" * 40)
    print("PHASE 3: Ontology Generation")
    print("=" * 40)

    ontology_path = "ontologies/ecommerce.owl"
    extractor.save_ontology(ontology_path, iri="http://example.com/ecommerce.owl")
    print(f"   Ontology saved to: {ontology_path}")

    validator = OntologyValidator(ontology_path)
    entities = validator.get_all_entities()
    print(f"   Generated {len(entities)} entity classes: {entities}")

    # ============================================================
    # PHASE 4: Business Rules
    # ============================================================
    print("\n" + "=" * 40)
    print("PHASE 4: Business Rules Configuration")
    print("=" * 40)

    rules = BusinessRules()

    # Order Item rules
    rules.add_constraint("OrderItems", "quantity", CommonValidators.positive,
                         "Quantity must be positive")
    rules.add_constraint("OrderItems", "unit_price", CommonValidators.non_negative,
                         "Unit price cannot be negative")
    rules.add_constraint("OrderItems", "discount", CommonValidators.percentage,
                         "Discount must be between 0 and 1")

    # Order rules
    rules.add_constraint("Orders", "total", CommonValidators.non_negative,
                         "Order total cannot be negative")
    rules.add_constraint("Orders", "status",
                         CommonValidators.one_of(["pending", "confirmed", "shipped", "delivered", "cancelled"]),
                         "Invalid order status")
    rules.add_constraint("Orders", "shipping_cost", CommonValidators.non_negative,
                         "Shipping cost cannot be negative")

    # Product rules
    rules.add_constraint("Products", "price", CommonValidators.non_negative,
                         "Product price cannot be negative")
    rules.add_constraint("Products", "stock", CommonValidators.non_negative,
                         "Stock cannot be negative")

    # Payment rules
    rules.add_constraint("Payments", "amount", CommonValidators.positive,
                         "Payment amount must be positive")

    # Warning rules
    rules.add_constraint("OrderItems", "discount",
                         CommonValidators.in_range(0, 0.3),
                         "Discount above 30% requires approval",
                         severity="warning")

    print(f"   Configured {rules.rule_count()} business rules")
    for entity_type in rules.get_all_entity_types():
        entity_rules = rules.get_rules_for_entity(entity_type)
        errors = sum(1 for r in entity_rules if r.severity == "error")
        warnings = sum(1 for r in entity_rules if r.severity == "warning")
        print(f"   - {entity_type}: {errors} errors, {warnings} warnings")

    # ============================================================
    # PHASE 5: Validated Agent
    # ============================================================
    print("\n" + "=" * 40)
    print("PHASE 5: Validated Agent Processing")
    print("=" * 40)

    # Simulated AI-generated actions
    test_actions = [
        ("Valid order item", AgentAction(
            entity_type="OrderItems",
            operation="create",
            data={"quantity": 5, "unit_price": 499.99, "discount": 0.1},
        )),
        ("Negative quantity", AgentAction(
            entity_type="OrderItems",
            operation="create",
            data={"quantity": -3, "unit_price": 29.99, "discount": 0.0},
        )),
        ("Excessive discount", AgentAction(
            entity_type="OrderItems",
            operation="create",
            data={"quantity": 10, "unit_price": 99.99, "discount": 1.5},
        )),
        ("Valid order status", AgentAction(
            entity_type="Orders",
            operation="update",
            data={"status": "shipped", "total": 2500.0, "shipping_cost": 15.0},
        )),
        ("Invalid status", AgentAction(
            entity_type="Orders",
            operation="update",
            data={"status": "in_limbo", "total": 100.0, "shipping_cost": 0.0},
        )),
        ("Unknown entity", AgentAction(
            entity_type="Refund",
            operation="create",
            data={"amount": 50.0},
        )),
        ("Valid payment", AgentAction(
            entity_type="Payments",
            operation="create",
            data={"amount": 999.99, "method": "credit_card", "status": "pending"},
        )),
        ("Negative payment", AgentAction(
            entity_type="Payments",
            operation="create",
            data={"amount": -100.0, "method": "cash", "status": "pending"},
        )),
    ]

    agent = ValidatedAgent(
        name="ecommerce-agent",
        validator=validator,
        rules=rules,
        plan_fn=lambda req: next(a for desc, a in test_actions if desc == req),
        strict_mode=False,
    )

    results = []
    for description, action in test_actions:
        print(f"\n   >> {description}")
        result = agent.run(description)
        results.append((description, result))

        status = "ALLOWED" if result.success else "BLOCKED"
        print(f"      Status: {status}")
        if not result.success and result.error:
            error_short = result.error[:100]
            print(f"      Reason: {error_short}")

    # ============================================================
    # PHASE 6: Results & Audit
    # ============================================================
    print("\n" + "=" * 40)
    print("PHASE 6: Results & Audit Trail")
    print("=" * 40)

    stats = agent.get_validation_stats()
    print(f"\n   Validation Statistics:")
    print(f"   - Total actions processed: {stats['total']}")
    print(f"   - Allowed: {stats['passed']}")
    print(f"   - Blocked: {stats['failed']}")
    print(f"   - Pass rate: {stats['pass_rate']}%")

    print(f"\n   Action Audit Trail:")
    print(f"   {'Action':<25} {'Entity':<15} {'Operation':<10} {'Result':<10} {'Time':<10}")
    print(f"   {'-'*70}")

    for (description, result), history in zip(results, agent.get_history()):
        status = "PASS" if result.success else "FAIL"
        print(f"   {description:<25} {history['entity_type']:<15} {history['operation']:<10} "
              f"{status:<10} {history['execution_time_ms']:.1f}ms")

    print("\n" + "=" * 70)
    print("  Complete workflow finished successfully!")
    print("  The Ontology Firewall prevented all invalid actions while")
    print("  allowing legitimate operations through.")
    print("=" * 70)


if __name__ == "__main__":
    main()
