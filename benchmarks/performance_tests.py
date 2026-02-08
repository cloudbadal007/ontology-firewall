"""
Performance benchmarks for Ontology Firewall.

Measures the performance of core operations:
- Ontology loading
- Single validation
- Batch validation
- Schema extraction
- Rule evaluation

Run:
    python benchmarks/performance_tests.py
"""

from __future__ import annotations

import sys
import time
import statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ontology_firewall import OntologyBuilder, OntologyValidator, BusinessRules
from ontology_firewall.core.validator import CommonValidators


def benchmark(func, iterations: int = 100, label: str = "") -> dict:
    """Run a function multiple times and measure performance."""
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        func()
        elapsed = (time.perf_counter() - start) * 1000  # ms
        times.append(elapsed)

    return {
        "label": label,
        "iterations": iterations,
        "mean_ms": round(statistics.mean(times), 3),
        "median_ms": round(statistics.median(times), 3),
        "min_ms": round(min(times), 3),
        "max_ms": round(max(times), 3),
        "stdev_ms": round(statistics.stdev(times), 3) if len(times) > 1 else 0,
    }


def setup_test_ontology(tmp_dir: Path) -> tuple[str, OntologyValidator, BusinessRules]:
    """Create test ontology and validator."""
    builder = OntologyBuilder("http://benchmark.com/sales.owl")

    # Create a moderately complex ontology
    entities = [
        ("Customer", ["customer_id", "name", "email", "phone", "tier"]),
        ("Product", ["product_id", "name", "sku", "price", "stock", "category"]),
        ("Order", ["order_id", "quantity", "discount", "total", "status"]),
        ("Payment", ["payment_id", "amount", "method", "status"]),
        ("Shipment", ["shipment_id", "tracking", "carrier", "status"]),
    ]

    for name, props in entities:
        builder.add_class(name, props)

    builder.add_relationship("has_customer", "Order", "Customer")
    builder.add_relationship("has_product", "Order", "Product")
    builder.add_relationship("has_payment", "Order", "Payment")
    builder.add_relationship("has_shipment", "Order", "Shipment")

    path = str(tmp_dir / "benchmark.owl")
    builder.save(path)

    validator = OntologyValidator(path)

    rules = BusinessRules()
    rules.add_constraint("Order", "quantity", CommonValidators.positive, "Must be positive")
    rules.add_constraint("Order", "discount", CommonValidators.percentage, "Must be 0-1")
    rules.add_constraint("Order", "total", CommonValidators.non_negative, "Must be non-negative")
    rules.add_constraint("Order", "status",
                         CommonValidators.one_of(["pending", "confirmed", "shipped"]),
                         "Invalid status")
    rules.add_constraint("Product", "price", CommonValidators.non_negative, "Non-negative")
    rules.add_constraint("Product", "stock", CommonValidators.non_negative, "Non-negative")

    return path, validator, rules


def main() -> None:
    print("=" * 70)
    print("  Ontology Firewall Performance Benchmarks")
    print("=" * 70)

    tmp_dir = Path("benchmarks/_tmp")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    path, validator, rules = setup_test_ontology(tmp_dir)

    results = []

    # Benchmark 1: Ontology Loading
    print("\nRunning benchmarks...")

    result = benchmark(
        lambda: OntologyValidator(path),
        iterations=50,
        label="Ontology Loading",
    )
    results.append(result)

    # Benchmark 2: Single Validation (valid)
    valid_action = {
        "entity_type": "Order",
        "operation": "create",
        "data": {"quantity": 5, "discount": 0.1, "total": 100, "status": "pending"},
    }

    result = benchmark(
        lambda: validator.validate(valid_action),
        iterations=1000,
        label="Single Validation (valid)",
    )
    results.append(result)

    # Benchmark 3: Single Validation (invalid)
    invalid_action = {
        "entity_type": "Order",
        "operation": "create",
        "data": {"quantity": -5, "discount": 1.5, "total": -100, "status": "bad"},
    }

    result = benchmark(
        lambda: validator.validate(invalid_action),
        iterations=1000,
        label="Single Validation (invalid)",
    )
    results.append(result)

    # Benchmark 4: Business Rule Validation
    result = benchmark(
        lambda: rules.validate("Order", valid_action["data"]),
        iterations=1000,
        label="Business Rule Check",
    )
    results.append(result)

    # Benchmark 5: Entity Schema Lookup (cached)
    validator.get_entity_schema("Order")  # Prime cache
    result = benchmark(
        lambda: validator.get_entity_schema("Order"),
        iterations=1000,
        label="Schema Lookup (cached)",
    )
    results.append(result)

    # Benchmark 6: Entity Schema Lookup (uncached)
    result = benchmark(
        lambda: (validator.clear_cache(), validator.get_entity_schema("Order")),
        iterations=500,
        label="Schema Lookup (uncached)",
    )
    results.append(result)

    # Benchmark 7: Batch Validation
    batch = [valid_action] * 100
    result = benchmark(
        lambda: validator.validate_batch(batch),
        iterations=50,
        label="Batch Validation (100 items)",
    )
    results.append(result)

    # Benchmark 8: Entity Listing
    result = benchmark(
        lambda: validator.get_all_entities(),
        iterations=1000,
        label="List All Entities",
    )
    results.append(result)

    # Print results table
    print("\n" + "=" * 70)
    print(f"  {'Benchmark':<35} {'Mean':>8} {'Median':>8} {'Min':>8} {'Max':>8} {'StDev':>8}")
    print(f"  {'':35} {'(ms)':>8} {'(ms)':>8} {'(ms)':>8} {'(ms)':>8} {'(ms)':>8}")
    print("  " + "-" * 68)

    for r in results:
        print(
            f"  {r['label']:<35} "
            f"{r['mean_ms']:>8.3f} "
            f"{r['median_ms']:>8.3f} "
            f"{r['min_ms']:>8.3f} "
            f"{r['max_ms']:>8.3f} "
            f"{r['stdev_ms']:>8.3f}"
        )

    print("=" * 70)

    # Throughput estimate
    single_val_ms = next(r for r in results if "valid)" in r["label"])["mean_ms"]
    throughput = int(1000 / single_val_ms) if single_val_ms > 0 else 0
    print(f"\n  Estimated throughput: ~{throughput:,} validations/second")

    # Cleanup
    import shutil
    shutil.rmtree(tmp_dir, ignore_errors=True)

    print("\n  Benchmarks complete!")


if __name__ == "__main__":
    main()
