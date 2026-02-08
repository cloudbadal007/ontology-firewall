"""
Ontology Firewall for AI Agents.

Production-ready implementation of ontology-grounded AI agent architecture
that prevents hallucinations in enterprise systems.

Usage:
    >>> from ontology_firewall import OntologyValidator, BusinessRules
    >>> validator = OntologyValidator("sales.owl")
    >>> result = validator.validate(action)
"""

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

__version__ = "0.1.0"
__author__ = "Pankaj Kumar"
__email__ = "cloudbadal007@gmail.com"

__all__ = [
    "OntologyValidator",
    "OntologyBuilder",
    "ValidationResult",
    "BusinessRules",
    "BusinessRule",
    "RuleViolation",
    "CommonValidators",
]
