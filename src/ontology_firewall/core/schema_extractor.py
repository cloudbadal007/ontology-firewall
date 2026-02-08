"""
Extract ontology definitions from database schemas.

This module inspects existing database schemas (via SQLAlchemy) and
generates OWL ontology definitions that mirror the database structure,
including tables, columns, and foreign key relationships.

Example:
    >>> from ontology_firewall.core.schema_extractor import SchemaExtractor
    >>> extractor = SchemaExtractor("sqlite:///sales.db")
    >>> extractor.extract()
    >>> extractor.save_ontology("sales_extracted.owl")
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import MetaData, create_engine, inspect

from ontology_firewall.core.ontology import OntologyBuilder

logger = logging.getLogger(__name__)


# Mapping from SQL types to human-readable ontology types
SQL_TYPE_MAP: dict[str, str] = {
    "INTEGER": "integer",
    "BIGINT": "integer",
    "SMALLINT": "integer",
    "FLOAT": "float",
    "REAL": "float",
    "DOUBLE": "float",
    "NUMERIC": "decimal",
    "DECIMAL": "decimal",
    "VARCHAR": "string",
    "CHAR": "string",
    "TEXT": "string",
    "NVARCHAR": "string",
    "BOOLEAN": "boolean",
    "DATE": "date",
    "DATETIME": "datetime",
    "TIMESTAMP": "datetime",
    "BLOB": "binary",
    "JSON": "json",
}


@dataclass
class ColumnInfo:
    """Information about a database column.

    Attributes:
        name: Column name.
        sql_type: Original SQL type string.
        ontology_type: Mapped ontology type.
        nullable: Whether the column allows NULL values.
        primary_key: Whether this is a primary key column.
        default: Default value expression, if any.
    """

    name: str
    sql_type: str
    ontology_type: str
    nullable: bool = True
    primary_key: bool = False
    default: str | None = None


@dataclass
class ForeignKeyInfo:
    """Information about a foreign key relationship.

    Attributes:
        name: Relationship name (derived from FK constraint).
        from_table: Source table name.
        from_column: Source column name.
        to_table: Target table name.
        to_column: Target column name.
    """

    name: str
    from_table: str
    from_column: str
    to_table: str
    to_column: str


@dataclass
class TableInfo:
    """Information about a database table.

    Attributes:
        name: Table name.
        columns: List of column information.
        primary_keys: List of primary key column names.
        foreign_keys: List of foreign key relationships.
    """

    name: str
    columns: list[ColumnInfo] = field(default_factory=list)
    primary_keys: list[str] = field(default_factory=list)
    foreign_keys: list[ForeignKeyInfo] = field(default_factory=list)


@dataclass
class SchemaInfo:
    """Complete database schema information.

    Attributes:
        tables: List of table information.
        database_url: The database URL that was inspected.
    """

    tables: list[TableInfo] = field(default_factory=list)
    database_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert schema to dictionary representation."""
        return {
            "database_url": self.database_url,
            "table_count": len(self.tables),
            "tables": [
                {
                    "name": t.name,
                    "columns": [
                        {
                            "name": c.name,
                            "type": c.ontology_type,
                            "nullable": c.nullable,
                            "primary_key": c.primary_key,
                        }
                        for c in t.columns
                    ],
                    "foreign_keys": [
                        {
                            "name": fk.name,
                            "from": f"{fk.from_table}.{fk.from_column}",
                            "to": f"{fk.to_table}.{fk.to_column}",
                        }
                        for fk in t.foreign_keys
                    ],
                }
                for t in self.tables
            ],
        }


def _map_sql_type(sql_type_str: str) -> str:
    """Map a SQL type string to an ontology type.

    Args:
        sql_type_str: SQL type name (e.g., "VARCHAR(255)").

    Returns:
        Ontology type string.
    """
    base_type = sql_type_str.split("(")[0].upper().strip()
    return SQL_TYPE_MAP.get(base_type, "string")


class SchemaExtractor:
    """
    Extracts ontology definitions from database schemas.

    Connects to a database via SQLAlchemy, inspects the schema,
    and generates an OWL ontology that mirrors the database structure.

    Example:
        >>> extractor = SchemaExtractor("sqlite:///sales.db")
        >>> schema = extractor.extract()
        >>> print(f"Found {len(schema.tables)} tables")
        >>> extractor.save_ontology("sales.owl")
    """

    def __init__(self, database_url: str) -> None:
        """
        Initialize schema extractor.

        Args:
            database_url: SQLAlchemy database URL.
        """
        self.database_url = database_url
        self.engine = create_engine(database_url)
        self.metadata = MetaData()
        self.schema_info: SchemaInfo | None = None
        logger.info("Schema extractor initialized for %s", database_url)

    def extract(self) -> SchemaInfo:
        """
        Extract schema information from the database.

        Returns:
            SchemaInfo containing all tables, columns, and relationships.
        """
        self.metadata.reflect(bind=self.engine)
        inspector = inspect(self.engine)

        schema = SchemaInfo(database_url=self.database_url)

        for table_name in inspector.get_table_names():
            table_info = self._extract_table(inspector, table_name)
            schema.tables.append(table_info)
            logger.debug("Extracted table: %s (%d columns)", table_name, len(table_info.columns))

        self.schema_info = schema
        logger.info(
            "Extracted schema: %d tables, %d total columns",
            len(schema.tables),
            sum(len(t.columns) for t in schema.tables),
        )
        return schema

    def _extract_table(self, inspector: Any, table_name: str) -> TableInfo:
        """Extract information about a single table.

        Args:
            inspector: SQLAlchemy inspector object.
            table_name: Name of the table to inspect.

        Returns:
            TableInfo with column and relationship details.
        """
        columns = []
        primary_keys = [pk for pk in inspector.get_pk_constraint(table_name).get("constrained_columns", [])]

        for col in inspector.get_columns(table_name):
            col_type_str = str(col["type"])
            columns.append(
                ColumnInfo(
                    name=col["name"],
                    sql_type=col_type_str,
                    ontology_type=_map_sql_type(col_type_str),
                    nullable=col.get("nullable", True),
                    primary_key=col["name"] in primary_keys,
                    default=str(col.get("default")) if col.get("default") else None,
                )
            )

        foreign_keys = []
        for fk in inspector.get_foreign_keys(table_name):
            referred_table = fk["referred_table"]
            for local_col, remote_col in zip(
                fk["constrained_columns"], fk["referred_columns"]
            ):
                fk_name = f"has_{referred_table.lower()}"
                foreign_keys.append(
                    ForeignKeyInfo(
                        name=fk_name,
                        from_table=table_name,
                        from_column=local_col,
                        to_table=referred_table,
                        to_column=remote_col,
                    )
                )

        return TableInfo(
            name=table_name,
            columns=columns,
            primary_keys=primary_keys,
            foreign_keys=foreign_keys,
        )

    def to_ontology_builder(
        self,
        iri: str = "http://example.com/extracted.owl",
    ) -> OntologyBuilder:
        """
        Convert extracted schema to an OntologyBuilder.

        Args:
            iri: IRI for the generated ontology.

        Returns:
            OntologyBuilder populated with schema information.

        Raises:
            RuntimeError: If extract() has not been called yet.
        """
        if self.schema_info is None:
            raise RuntimeError("Call extract() before converting to ontology")

        builder = OntologyBuilder(iri)

        # Add classes for each table
        for table in self.schema_info.tables:
            class_name = self._to_class_name(table.name)
            properties = [col.name for col in table.columns]
            builder.add_class(class_name, properties)

        # Add relationships from foreign keys
        added_relationships: set[str] = set()
        for table in self.schema_info.tables:
            for fk in table.foreign_keys:
                domain = self._to_class_name(fk.from_table)
                range_cls = self._to_class_name(fk.to_table)
                rel_key = f"{domain}_{fk.name}_{range_cls}"

                if rel_key not in added_relationships:
                    try:
                        builder.add_relationship(fk.name, domain, range_cls)
                        added_relationships.add(rel_key)
                    except ValueError as exc:
                        logger.warning("Could not add relationship: %s", exc)

        logger.info("Built ontology with %d classes", len(self.schema_info.tables))
        return builder

    def save_ontology(
        self,
        filepath: str,
        iri: str = "http://example.com/extracted.owl",
    ) -> None:
        """
        Extract schema and save as OWL ontology file.

        Args:
            filepath: Output file path.
            iri: IRI for the generated ontology.
        """
        if self.schema_info is None:
            self.extract()

        builder = self.to_ontology_builder(iri)
        builder.save(filepath)
        logger.info("Saved extracted ontology to %s", filepath)

    @staticmethod
    def _to_class_name(table_name: str) -> str:
        """Convert table name to ontology class name (PascalCase).

        Args:
            table_name: Database table name (e.g., "order_items").

        Returns:
            PascalCase class name (e.g., "OrderItems").
        """
        return "".join(word.capitalize() for word in table_name.replace("-", "_").split("_"))
