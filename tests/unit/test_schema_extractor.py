"""
Unit tests for SchemaExtractor.
"""

import pytest
from pathlib import Path

from ontology_firewall.core.schema_extractor import (
    SchemaExtractor,
    SchemaInfo,
    TableInfo,
    ColumnInfo,
    ForeignKeyInfo,
    _map_sql_type,
)


class TestSqlTypeMapping:
    """Tests for SQL type mapping."""

    def test_integer_types(self) -> None:
        assert _map_sql_type("INTEGER") == "integer"
        assert _map_sql_type("BIGINT") == "integer"
        assert _map_sql_type("SMALLINT") == "integer"

    def test_float_types(self) -> None:
        assert _map_sql_type("FLOAT") == "float"
        assert _map_sql_type("REAL") == "float"
        assert _map_sql_type("DOUBLE") == "float"

    def test_string_types(self) -> None:
        assert _map_sql_type("VARCHAR(255)") == "string"
        assert _map_sql_type("TEXT") == "string"
        assert _map_sql_type("CHAR(10)") == "string"

    def test_boolean_type(self) -> None:
        assert _map_sql_type("BOOLEAN") == "boolean"

    def test_date_types(self) -> None:
        assert _map_sql_type("DATE") == "date"
        assert _map_sql_type("DATETIME") == "datetime"
        assert _map_sql_type("TIMESTAMP") == "datetime"

    def test_unknown_type(self) -> None:
        assert _map_sql_type("CUSTOM_TYPE") == "string"


class TestSchemaExtractor:
    """Tests for SchemaExtractor."""

    def test_initialization(self, sample_database: str) -> None:
        """Test extractor initialization."""
        extractor = SchemaExtractor(sample_database)
        assert extractor.database_url == sample_database
        assert extractor.schema_info is None

    def test_extract(self, sample_database: str) -> None:
        """Test schema extraction."""
        extractor = SchemaExtractor(sample_database)
        schema = extractor.extract()

        assert isinstance(schema, SchemaInfo)
        assert len(schema.tables) == 4
        table_names = {t.name for t in schema.tables}
        assert "customers" in table_names
        assert "products" in table_names
        assert "orders" in table_names
        assert "order_items" in table_names

    def test_extract_columns(self, sample_database: str) -> None:
        """Test column extraction."""
        extractor = SchemaExtractor(sample_database)
        schema = extractor.extract()

        customers = next(t for t in schema.tables if t.name == "customers")
        col_names = {c.name for c in customers.columns}
        assert "customer_id" in col_names
        assert "name" in col_names
        assert "email" in col_names

    def test_extract_primary_keys(self, sample_database: str) -> None:
        """Test primary key detection."""
        extractor = SchemaExtractor(sample_database)
        schema = extractor.extract()

        customers = next(t for t in schema.tables if t.name == "customers")
        assert "customer_id" in customers.primary_keys

    def test_extract_foreign_keys(self, sample_database: str) -> None:
        """Test foreign key extraction."""
        extractor = SchemaExtractor(sample_database)
        schema = extractor.extract()

        orders = next(t for t in schema.tables if t.name == "orders")
        assert len(orders.foreign_keys) > 0
        fk = orders.foreign_keys[0]
        assert fk.to_table == "customers"

    def test_to_ontology_builder(self, sample_database: str) -> None:
        """Test conversion to OntologyBuilder."""
        extractor = SchemaExtractor(sample_database)
        extractor.extract()

        builder = extractor.to_ontology_builder("http://test.com/extracted.owl")
        classes = builder.get_classes()

        assert "Customers" in classes
        assert "Products" in classes
        assert "Orders" in classes
        assert "OrderItems" in classes

    def test_to_ontology_builder_without_extract(self, sample_database: str) -> None:
        """Test that to_ontology_builder raises error without extract."""
        extractor = SchemaExtractor(sample_database)
        with pytest.raises(RuntimeError, match="Call extract"):
            extractor.to_ontology_builder()

    def test_save_ontology(self, sample_database: str, tmp_path: Path) -> None:
        """Test saving extracted schema as ontology."""
        extractor = SchemaExtractor(sample_database)
        output_path = str(tmp_path / "extracted.owl")

        extractor.save_ontology(output_path)
        assert Path(output_path).exists()

    def test_schema_to_dict(self, sample_database: str) -> None:
        """Test schema serialization."""
        extractor = SchemaExtractor(sample_database)
        schema = extractor.extract()
        d = schema.to_dict()

        assert d["table_count"] == 4
        assert len(d["tables"]) == 4
        assert all("name" in t for t in d["tables"])
        assert all("columns" in t for t in d["tables"])

    def test_to_class_name(self) -> None:
        """Test table name to class name conversion."""
        assert SchemaExtractor._to_class_name("orders") == "Orders"
        assert SchemaExtractor._to_class_name("order_items") == "OrderItems"
        assert SchemaExtractor._to_class_name("my_table_name") == "MyTableName"
        assert SchemaExtractor._to_class_name("simple") == "Simple"


class TestDataClasses:
    """Tests for schema data classes."""

    def test_column_info(self) -> None:
        col = ColumnInfo(name="id", sql_type="INTEGER", ontology_type="integer", primary_key=True)
        assert col.name == "id"
        assert col.primary_key is True

    def test_foreign_key_info(self) -> None:
        fk = ForeignKeyInfo(
            name="has_customer",
            from_table="orders",
            from_column="customer_id",
            to_table="customers",
            to_column="id",
        )
        assert fk.from_table == "orders"
        assert fk.to_table == "customers"

    def test_table_info(self) -> None:
        table = TableInfo(name="orders")
        assert table.name == "orders"
        assert len(table.columns) == 0
        assert len(table.foreign_keys) == 0
