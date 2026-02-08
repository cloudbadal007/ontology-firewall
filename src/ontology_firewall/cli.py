"""
Command-line interface for Ontology Firewall.

Provides CLI commands for common operations like starting the
MCP server, validating actions, and extracting schemas.

Usage:
    ontology-firewall serve --port 8000
    ontology-firewall validate --ontology sales.owl --entity Order
    ontology-firewall extract --database sqlite:///sales.db --output sales.owl
"""

from __future__ import annotations

import json
import logging
import sys

import click

from ontology_firewall.utils.logging import setup_logging

logger = logging.getLogger(__name__)


@click.group()
@click.option("--log-level", default="INFO", help="Logging level")
@click.option("--json-logs", is_flag=True, help="Use JSON log format")
def main(log_level: str, json_logs: bool) -> None:
    """Ontology Firewall - AI Agent Validation Framework."""
    setup_logging(level=log_level, json_format=json_logs)


@main.command()
@click.option("--host", default="0.0.0.0", help="Server host")
@click.option("--port", default=8000, type=int, help="Server port")
@click.option("--reload", is_flag=True, help="Enable auto-reload")
@click.option("--workers", default=1, type=int, help="Number of workers")
def serve(host: str, port: int, reload: bool, workers: int) -> None:
    """Start the MCP server."""
    import uvicorn

    logger.info("Starting MCP server on %s:%d", host, port)
    uvicorn.run(
        "ontology_firewall.mcp.server:app",
        host=host,
        port=port,
        reload=reload,
        workers=workers,
    )


@main.command()
@click.option("--ontology", "-o", required=True, help="Path to ontology file")
@click.option("--entity", "-e", required=True, help="Entity type to validate")
@click.option("--data", "-d", required=True, help="JSON data to validate")
@click.option("--operation", default="create", help="Operation type")
def validate(ontology: str, entity: str, data: str, operation: str) -> None:
    """Validate an action against an ontology."""
    from ontology_firewall.core.ontology import OntologyValidator

    try:
        parsed_data = json.loads(data)
    except json.JSONDecodeError as exc:
        click.echo(f"Error: Invalid JSON data - {exc}", err=True)
        sys.exit(1)

    try:
        validator = OntologyValidator(ontology)
        action = {
            "entity_type": entity,
            "operation": operation,
            "data": parsed_data,
        }
        result = validator.validate(action)

        click.echo(json.dumps(result.to_dict(), indent=2))
        sys.exit(0 if result.is_valid else 1)
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)


@main.command()
@click.option("--database", "-db", required=True, help="Database URL")
@click.option("--output", "-o", required=True, help="Output OWL file path")
@click.option("--iri", default="http://example.com/extracted.owl", help="Ontology IRI")
def extract(database: str, output: str, iri: str) -> None:
    """Extract ontology from a database schema."""
    from ontology_firewall.core.schema_extractor import SchemaExtractor

    try:
        extractor = SchemaExtractor(database)
        schema = extractor.extract()

        click.echo(f"Found {len(schema.tables)} tables:")
        for table in schema.tables:
            fk_count = len(table.foreign_keys)
            click.echo(f"  - {table.name} ({len(table.columns)} columns, {fk_count} relationships)")

        extractor.save_ontology(output, iri)
        click.echo(f"\nOntology saved to: {output}")
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)


@main.command()
@click.option("--ontology", "-o", required=True, help="Path to ontology file")
def inspect_ontology(ontology: str) -> None:
    """Inspect an ontology and list its contents."""
    from ontology_firewall.core.ontology import OntologyValidator

    try:
        validator = OntologyValidator(ontology)
        entities = validator.get_all_entities()

        click.echo(f"Ontology: {ontology}")
        click.echo(f"Entities: {len(entities)}\n")

        for entity in entities:
            schema = validator.get_entity_schema(entity)
            click.echo(f"  {entity}:")
            click.echo(f"    Properties: {[p['name'] for p in schema['properties']]}")
            click.echo(f"    Relationships: {[r['name'] for r in schema['relationships']]}")
            click.echo()
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)


@main.command()
def version() -> None:
    """Show version information."""
    from ontology_firewall import __version__

    click.echo(f"ontology-firewall {__version__}")


if __name__ == "__main__":
    main()
