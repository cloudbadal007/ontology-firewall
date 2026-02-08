"""
Example 4: MCP Server Setup

This example demonstrates:
- Starting the FastAPI-based MCP server
- Available API endpoints
- How to interact with the server programmatically

Run:
    # Option 1: Start server and test
    python examples/04_mcp_server_setup.py

    # Option 2: Start server directly
    uvicorn ontology_firewall.mcp.server:app --port 8000 --reload
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ontology_firewall.utils.logging import setup_logging


def demonstrate_api_usage() -> None:
    """Show how to interact with the MCP server API."""
    print("\n[2] API Endpoint Reference:")
    print("   " + "-" * 50)

    endpoints = [
        ("GET", "/health", "Health check"),
        ("POST", "/validate", "Validate an action"),
        ("GET", "/entities", "List all entity types"),
        ("GET", "/schema/{entity_type}", "Get entity schema"),
        ("POST", "/extract-schema", "Extract from database"),
        ("GET", "/docs", "Interactive API docs (Swagger)"),
        ("GET", "/redoc", "Alternative API docs (ReDoc)"),
    ]

    for method, path, description in endpoints:
        print(f"   {method:6s} {path:30s} {description}")

    print("\n[3] Example API Requests:")
    print("   " + "-" * 50)

    print("""
   # Health check
   curl http://localhost:8000/health

   # Validate an order
   curl -X POST http://localhost:8000/validate \\
     -H "Content-Type: application/json" \\
     -d '{
       "entity_type": "Order",
       "operation": "create",
       "data": {"quantity": 5, "discount": 0.1}
     }'

   # List entities
   curl http://localhost:8000/entities

   # Get entity schema
   curl http://localhost:8000/schema/Order

   # Extract from database
   curl -X POST http://localhost:8000/extract-schema \\
     -H "Content-Type: application/json" \\
     -d '{"database_url": "sqlite:///sales.db"}'
""")

    print("[4] Python Client Example:")
    print("   " + "-" * 50)
    print("""
   import httpx

   client = httpx.Client(base_url="http://localhost:8000")

   # Check health
   health = client.get("/health").json()
   print(f"Server status: {health['status']}")

   # Validate action
   response = client.post("/validate", json={
       "entity_type": "Order",
       "operation": "create",
       "data": {"quantity": 5, "discount": 0.1}
   })
   result = response.json()
   print(f"Valid: {result['is_valid']}")
""")


def main() -> None:
    setup_logging(level="INFO")

    print("=" * 60)
    print("Example 4: MCP Server Setup")
    print("=" * 60)

    # Create a sample ontology first
    print("\n[1] Setting up ontology for MCP server...")
    from ontology_firewall import OntologyBuilder

    builder = OntologyBuilder("http://example.com/mcp_demo.owl")
    builder.add_class("Customer", ["customer_id", "name", "email"])
    builder.add_class("Product", ["product_id", "name", "price"])
    builder.add_class("Order", ["order_id", "quantity", "discount", "total"])
    builder.add_relationship("has_customer", "Order", "Customer")
    builder.add_relationship("has_product", "Order", "Product")

    ontology_path = "ontologies/mcp_demo.owl"
    Path(ontology_path).parent.mkdir(parents=True, exist_ok=True)
    builder.save(ontology_path)
    print(f"   Ontology saved to: {ontology_path}")

    # Show API documentation
    demonstrate_api_usage()

    print("[5] Starting MCP Server:")
    print("   " + "-" * 50)
    print(f"""
   To start the server, run:

   # Set the ontology path
   export ONTOLOGY_PATH={ontology_path}

   # Start with uvicorn
   uvicorn ontology_firewall.mcp.server:app --host 0.0.0.0 --port 8000 --reload

   # Or use the CLI
   ontology-firewall serve --port 8000

   # Or use Docker
   docker run -p 8000:8000 -e ONTOLOGY_PATH={ontology_path} ontology-firewall

   Then open http://localhost:8000/docs for interactive API documentation.
""")

    # Test the app creation (without starting server)
    print("[6] Verifying MCP app creation...")
    import os
    os.environ["ONTOLOGY_PATH"] = ontology_path
    from ontology_firewall.mcp.server import create_app
    app = create_app()
    print(f"   App title: {app.title}")
    print(f"   App version: {app.version}")
    print(f"   Routes: {len(app.routes)}")

    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
