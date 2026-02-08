"""
Ontology-grounded validated agent.

Extends BaseAgent with ontology validation, ensuring all actions
are checked against business rules before execution.

Example:
    >>> agent = ValidatedAgent(
    ...     name="sales-agent",
    ...     validator=OntologyValidator("sales.owl"),
    ...     rules=my_rules,
    ... )
    >>> result = agent.run("Create order for 5 widgets at 10% discount")
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from ontology_firewall.agents.base_agent import AgentAction, AgentResult, BaseAgent
from ontology_firewall.core.ontology import OntologyValidator, ValidationResult
from ontology_firewall.core.validator import BusinessRules

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Raised when an action fails ontology validation."""

    def __init__(self, result: ValidationResult, rule_violations: list[str] | None = None) -> None:
        self.result = result
        self.rule_violations = rule_violations or []
        all_violations = result.violations + self.rule_violations
        super().__init__(f"Validation failed: {'; '.join(all_violations)}")


class ValidatedAgent(BaseAgent):
    """
    AI agent with ontology-grounded validation.

    Wraps any action execution with validation against the loaded
    ontology and business rules. Invalid actions are rejected before
    they can affect the system.

    The agent follows a plan → validate → execute lifecycle:
    1. Plan: Generate action from request (override plan_action)
    2. Validate: Check action against ontology + business rules
    3. Execute: Run the action (override execute_action)

    Example:
        >>> validator = OntologyValidator("sales.owl")
        >>> rules = BusinessRules()
        >>> rules.add_constraint("Order", "quantity", lambda x: x > 0, "Must be positive")
        >>>
        >>> agent = ValidatedAgent(
        ...     name="sales-agent",
        ...     validator=validator,
        ...     rules=rules,
        ... )
        >>> result = agent.run("Create order for 5 widgets")
    """

    def __init__(
        self,
        name: str,
        validator: OntologyValidator,
        rules: BusinessRules | None = None,
        plan_fn: Callable[[str], AgentAction] | None = None,
        execute_fn: Callable[[AgentAction], Any] | None = None,
        strict_mode: bool = True,
    ) -> None:
        """
        Initialize validated agent.

        Args:
            name: Human-readable agent name.
            validator: OntologyValidator instance for semantic validation.
            rules: Optional BusinessRules for constraint checking.
            plan_fn: Optional custom planning function.
            execute_fn: Optional custom execution function.
            strict_mode: If True, reject actions on any violation.
                If False, only reject on error-severity violations.
        """
        super().__init__(name=name)
        self.validator = validator
        self.rules = rules or BusinessRules()
        self._plan_fn = plan_fn
        self._execute_fn = execute_fn
        self.strict_mode = strict_mode
        self.validation_history: list[dict[str, Any]] = []
        logger.info(
            "ValidatedAgent '%s' initialized (strict_mode=%s)", name, strict_mode
        )

    def plan(self, request: str) -> AgentAction:
        """
        Plan an action from a natural language request.

        Uses the custom plan_fn if provided, otherwise creates
        a basic action from the request.

        Args:
            request: Natural language description.

        Returns:
            Planned AgentAction.
        """
        if self._plan_fn:
            return self._plan_fn(request)

        # Default: create a basic action (override for LLM integration)
        logger.warning(
            "[%s] Using default planner. Set plan_fn for LLM-based planning.",
            self.name,
        )
        return AgentAction(
            entity_type="Unknown",
            operation="unknown",
            data={"raw_request": request},
        )

    def execute(self, action: AgentAction) -> Any:
        """
        Validate and execute an action.

        Args:
            action: The action to validate and execute.

        Returns:
            Execution result.

        Raises:
            ValidationError: If the action fails validation.
        """
        # Step 1: Validate
        validation = self._validate_action(action)

        if not validation["is_valid"]:
            raise ValidationError(
                result=validation["ontology_result"],
                rule_violations=[v.message for v in validation["rule_violations"]],
            )

        # Log warnings even if valid
        if validation["warnings"]:
            for warning in validation["warnings"]:
                logger.warning("[%s] Validation warning: %s", self.name, warning.message)

        # Step 2: Execute
        if self._execute_fn:
            return self._execute_fn(action)

        # Default execution (override for real integration)
        logger.info("[%s] Action validated and ready for execution", self.name)
        return {
            "status": "validated",
            "action_id": action.action_id,
            "entity_type": action.entity_type,
            "operation": action.operation,
            "message": "Action passed validation (no execute_fn configured)",
        }

    def run(self, request: str) -> AgentResult:
        """
        Full lifecycle with validation: plan → validate → execute.

        Args:
            request: Natural language request.

        Returns:
            AgentResult with execution outcome.
        """
        return super().run(request)

    def validate_only(self, action: AgentAction) -> dict[str, Any]:
        """
        Validate an action without executing it.

        Useful for dry-run validation checks.

        Args:
            action: The action to validate.

        Returns:
            Validation result dictionary.
        """
        return self._validate_action(action)

    def _validate_action(self, action: AgentAction) -> dict[str, Any]:
        """
        Internal validation logic.

        Args:
            action: The action to validate.

        Returns:
            Dictionary with validation results.
        """
        action_dict = action.to_dict()

        # Ontology validation
        ontology_result = self.validator.validate(action_dict)

        # Business rules validation
        rule_violations = self.rules.validate(action.entity_type, action.data)

        # Separate errors from warnings
        errors = [v for v in rule_violations if v.rule.severity == "error"]
        warnings = [v for v in rule_violations if v.rule.severity == "warning"]

        is_valid = ontology_result.is_valid and len(errors) == 0

        if self.strict_mode:
            is_valid = is_valid and len(warnings) == 0

        # Record validation
        validation_record = {
            "action_id": action.action_id,
            "entity_type": action.entity_type,
            "operation": action.operation,
            "is_valid": is_valid,
            "ontology_valid": ontology_result.is_valid,
            "error_count": len(errors),
            "warning_count": len(warnings),
            "ontology_result": ontology_result,
            "rule_violations": errors,
            "warnings": warnings,
        }
        self.validation_history.append(validation_record)

        logger.info(
            "[%s] Validation for %s.%s: %s (errors=%d, warnings=%d)",
            self.name,
            action.entity_type,
            action.operation,
            "PASS" if is_valid else "FAIL",
            len(errors),
            len(warnings),
        )

        return validation_record

    def get_validation_stats(self) -> dict[str, Any]:
        """
        Get statistics about validation history.

        Returns:
            Dictionary with validation statistics.
        """
        total = len(self.validation_history)
        if total == 0:
            return {"total": 0, "passed": 0, "failed": 0, "pass_rate": 0.0}

        passed = sum(1 for v in self.validation_history if v["is_valid"])
        failed = total - passed

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": round(passed / total * 100, 1),
        }
