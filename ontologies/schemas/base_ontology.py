"""
Base ontology schema definitions.

Provides helper functions to create common domain ontologies
with standard entity types and relationships.
"""

from __future__ import annotations

from ontology_firewall.core.ontology import OntologyBuilder


def create_sales_ontology(iri: str = "http://example.com/sales.owl") -> OntologyBuilder:
    """
    Create a standard sales domain ontology.

    Includes: Customer, Product, Order, OrderItem, Payment

    Args:
        iri: IRI for the ontology.

    Returns:
        Configured OntologyBuilder.
    """
    builder = OntologyBuilder(iri)

    # Entities
    builder.add_class("Customer", [
        "customer_id", "name", "email", "phone", "tier", "credit_limit",
    ])
    builder.add_class("Product", [
        "product_id", "name", "sku", "price", "cost", "stock", "category",
    ])
    builder.add_class("Order", [
        "order_id", "order_date", "status", "subtotal", "tax",
        "shipping_cost", "discount_total", "total",
    ])
    builder.add_class("OrderItem", [
        "item_id", "quantity", "unit_price", "discount", "line_total",
    ])
    builder.add_class("Payment", [
        "payment_id", "amount", "method", "status", "transaction_id",
    ])

    # Relationships
    builder.add_relationship("has_customer", "Order", "Customer")
    builder.add_relationship("has_items", "Order", "OrderItem")
    builder.add_relationship("has_product", "OrderItem", "Product")
    builder.add_relationship("has_payment", "Order", "Payment")

    return builder


def create_finance_ontology(iri: str = "http://example.com/finance.owl") -> OntologyBuilder:
    """
    Create a standard finance domain ontology.

    Includes: Account, Transaction, Budget, Report

    Args:
        iri: IRI for the ontology.

    Returns:
        Configured OntologyBuilder.
    """
    builder = OntologyBuilder(iri)

    builder.add_class("Account", [
        "account_id", "name", "type", "balance", "currency",
    ])
    builder.add_class("Transaction", [
        "transaction_id", "amount", "type", "date", "description", "status",
    ])
    builder.add_class("Budget", [
        "budget_id", "name", "amount", "period", "spent",
    ])
    builder.add_class("Report", [
        "report_id", "name", "type", "period_start", "period_end",
    ])

    builder.add_relationship("has_transactions", "Account", "Transaction")
    builder.add_relationship("has_budget", "Account", "Budget")

    return builder


if __name__ == "__main__":
    # Generate default ontology files
    sales = create_sales_ontology()
    sales.save("ontologies/sales_domain.owl")
    print("Created: ontologies/sales_domain.owl")

    finance = create_finance_ontology()
    finance.save("ontologies/finance_domain.owl")
    print("Created: ontologies/finance_domain.owl")
