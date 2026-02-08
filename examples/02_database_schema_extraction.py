"""
Example 2: Extract Ontology from Database Schema

This example demonstrates:
- Creating a sample SQLite database with a sales schema
- Using SchemaExtractor to inspect the database
- Generating an OWL ontology from the schema
- Viewing extracted entity information

Run:
    python examples/02_database_schema_extraction.py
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

from ontology_firewall.core.schema_extractor import SchemaExtractor
from ontology_firewall.utils.logging import setup_logging


def create_sample_database(db_url: str) -> None:
    """Create a sample sales database for demonstration."""
    engine = create_engine(db_url)
    metadata = MetaData()

    # Define tables
    Table(
        "customers",
        metadata,
        Column("customer_id", Integer, primary_key=True, autoincrement=True),
        Column("name", String(100), nullable=False),
        Column("email", String(200), nullable=True),
        Column("tier", String(20), default="standard"),
        Column("created_at", DateTime),
    )

    Table(
        "products",
        metadata,
        Column("product_id", Integer, primary_key=True, autoincrement=True),
        Column("name", String(200), nullable=False),
        Column("sku", String(50), nullable=False),
        Column("price", Float, nullable=False),
        Column("stock", Integer, default=0),
        Column("category", String(50)),
    )

    Table(
        "orders",
        metadata,
        Column("order_id", Integer, primary_key=True, autoincrement=True),
        Column("customer_id", Integer, ForeignKey("customers.customer_id")),
        Column("order_date", DateTime),
        Column("status", String(20), default="pending"),
        Column("total", Float),
    )

    Table(
        "order_items",
        metadata,
        Column("item_id", Integer, primary_key=True, autoincrement=True),
        Column("order_id", Integer, ForeignKey("orders.order_id")),
        Column("product_id", Integer, ForeignKey("products.product_id")),
        Column("quantity", Integer, nullable=False),
        Column("unit_price", Float, nullable=False),
        Column("discount", Float, default=0.0),
    )

    # Create tables
    metadata.create_all(engine)

    # Insert sample data
    with engine.connect() as conn:
        conn.execute(
            text("INSERT INTO customers (name, email, tier) VALUES (:n, :e, :t)"),
            [
                {"n": "Acme Corp", "e": "acme@example.com", "t": "premium"},
                {"n": "Globex Inc", "e": "globex@example.com", "t": "standard"},
            ],
        )
        conn.execute(
            text("INSERT INTO products (name, sku, price, stock, category) VALUES (:n, :s, :p, :st, :c)"),
            [
                {"n": "Widget A", "s": "WGT-001", "p": 29.99, "st": 100, "c": "widgets"},
                {"n": "Gadget B", "s": "GDG-001", "p": 149.99, "st": 50, "c": "gadgets"},
            ],
        )
        conn.commit()

    print("   Sample database created with 4 tables and sample data.")


def main() -> None:
    setup_logging(level="INFO")

    print("=" * 60)
    print("Example 2: Extract Ontology from Database Schema")
    print("=" * 60)

    # Step 1: Create sample database
    db_path = Path("examples/data/sample_sales.db")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_url = f"sqlite:///{db_path}"

    print("\n[1] Creating sample SQLite database...")
    create_sample_database(db_url)

    # Step 2: Extract schema
    print("\n[2] Extracting schema from database...")
    extractor = SchemaExtractor(db_url)
    schema = extractor.extract()

    print(f"   Found {len(schema.tables)} tables:")
    for table in schema.tables:
        col_names = [c.name for c in table.columns]
        pk_names = table.primary_keys
        fk_count = len(table.foreign_keys)
        print(f"\n   Table: {table.name}")
        print(f"     Columns: {col_names}")
        print(f"     Primary Keys: {pk_names}")
        print(f"     Foreign Keys: {fk_count}")
        for fk in table.foreign_keys:
            print(f"       {fk.from_table}.{fk.from_column} -> {fk.to_table}.{fk.to_column}")

    # Step 3: Convert to ontology
    print("\n[3] Generating OWL ontology from schema...")
    output_path = "ontologies/sales_extracted.owl"
    extractor.save_ontology(output_path, iri="http://example.com/sales_extracted.owl")
    print(f"   Ontology saved to: {output_path}")

    # Step 4: Load and inspect the generated ontology
    print("\n[4] Inspecting generated ontology...")
    from ontology_firewall import OntologyValidator

    validator = OntologyValidator(output_path)
    entities = validator.get_all_entities()

    print(f"   Entities ({len(entities)}):")
    for entity in entities:
        schema_info = validator.get_entity_schema(entity)
        props = [p["name"] for p in schema_info["properties"]]
        rels = [r["name"] for r in schema_info["relationships"]]
        print(f"   - {entity}: properties={props}")
        if rels:
            print(f"     relationships: {rels}")

    # Step 5: Show schema as dict
    print("\n[5] Schema summary (dict format):")
    summary = schema.to_dict()
    print(f"   Database: {summary['database_url']}")
    print(f"   Tables: {summary['table_count']}")
    for t in summary["tables"]:
        print(f"   - {t['name']}: {len(t['columns'])} columns, {len(t['foreign_keys'])} FKs")

    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
