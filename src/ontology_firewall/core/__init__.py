"""Core ontology management and validation components."""

from ontology_firewall.core.ontology import (
    OntologyBuilder,
    OntologyValidator,
    ValidationResult,
)
from ontology_firewall.core.validator import (
    BusinessRule,
    BusinessRules,
    CommonValidators,
    RuleViolation,
)
from ontology_firewall.core.schema_extractor import SchemaExtractor

__all__ = [
    "OntologyValidator",
    "OntologyBuilder",
    "ValidationResult",
    "BusinessRules",
    "BusinessRule",
    "RuleViolation",
    "CommonValidators",
    "SchemaExtractor",
]
