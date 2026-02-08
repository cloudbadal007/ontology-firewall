"""
Pytest configuration and shared fixtures.

Provides reusable test fixtures for ontology creation,
validators, and business rules.
"""

import pytest
from pathlib import Path
from sqlalchemy import (
    Column,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
)

from ontology_firewall import OntologyBuilder, OntologyValidator, BusinessRules
from ontology_firewall.core.validator import CommonValidators


@pytest.fixture
def sample_ontology(tmp_path: Path) -> str:
    """Create a sample sales ontology for testing.

    Returns:
        Path to the generated OWL file.
    """
    onto_file = tmp_path / "test_sales.owl"

    builder = OntologyBuilder("http://test.com/sales.owl")
    builder.add_class("Order", ["quantity", "price", "discount", "total", "status"])
    builder.add_class("Customer", ["customer_id", "name", "email"])
    builder.add_class("Product", ["product_id", "name", "price", "stock"])
    builder.add_relationship("has_customer", "Order", "Customer")
    builder.add_relationship("has_product", "Order", "Product")
    builder.save(str(onto_file))

    return str(onto_file)


@pytest.fixture
def validator(sample_ontology: str) -> OntologyValidator:
    """Create validator with sample ontology."""
    return OntologyValidator(sample_ontology)


@pytest.fixture
def business_rules() -> BusinessRules:
    """Create standard business rules for testing."""
    rules = BusinessRules()
    rules.add_constraint(
        "Order", "quantity", CommonValidators.positive,
        "Quantity must be positive"
    )
    rules.add_constraint(
        "Order", "discount", CommonValidators.percentage,
        "Discount must be between 0 and 1"
    )
    rules.add_constraint(
        "Order", "price", CommonValidators.non_negative,
        "Price cannot be negative"
    )
    rules.add_constraint(
        "Product", "price", CommonValidators.non_negative,
        "Product price cannot be negative"
    )
    rules.add_constraint(
        "Product", "stock", CommonValidators.non_negative,
        "Stock cannot be negative"
    )
    return rules


@pytest.fixture
def sample_database(tmp_path: Path) -> str:
    """Create a sample SQLite database for testing.

    Returns:
        SQLAlchemy database URL.
    """
    db_path = tmp_path / "test_sales.db"
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url)
    metadata = MetaData()

    Table(
        "customers",
        metadata,
        Column("customer_id", Integer, primary_key=True),
        Column("name", String(100)),
        Column("email", String(200)),
    )

    Table(
        "products",
        metadata,
        Column("product_id", Integer, primary_key=True),
        Column("name", String(200)),
        Column("price", Float),
        Column("stock", Integer),
    )

    Table(
        "orders",
        metadata,
        Column("order_id", Integer, primary_key=True),
        Column("customer_id", Integer, ForeignKey("customers.customer_id")),
        Column("total", Float),
        Column("status", String(20)),
    )

    Table(
        "order_items",
        metadata,
        Column("item_id", Integer, primary_key=True),
        Column("order_id", Integer, ForeignKey("orders.order_id")),
        Column("product_id", Integer, ForeignKey("products.product_id")),
        Column("quantity", Integer),
        Column("unit_price", Float),
    )

    metadata.create_all(engine)
    return db_url
