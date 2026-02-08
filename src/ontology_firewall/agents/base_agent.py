"""
Base agent class for AI agents.

Provides the foundation for building AI agents that can propose
and execute actions. Subclasses add validation, LLM integration,
and other capabilities.

Example:
    >>> class MyAgent(BaseAgent):
    ...     def plan(self, request):
    ...         return {"entity_type": "Order", "operation": "create", "data": {...}}
    ...     def execute(self, action):
    ...         return database.insert(action["data"])
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)


@dataclass
class AgentAction:
    """Represents an action proposed by an agent.

    Attributes:
        action_id: Unique identifier for this action.
        entity_type: The entity type being acted upon.
        operation: Operation type (create, update, delete, read).
        data: Action payload data.
        timestamp: When the action was created.
        metadata: Additional context about the action.
    """

    entity_type: str
    operation: str
    data: dict[str, Any]
    action_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for validation."""
        return {
            "entity_type": self.entity_type,
            "operation": self.operation,
            "data": self.data,
        }


@dataclass
class AgentResult:
    """Result of an agent action execution.

    Attributes:
        success: Whether the action executed successfully.
        action: The action that was executed.
        result: The result data from execution.
        error: Error message if execution failed.
        execution_time_ms: How long execution took in milliseconds.
    """

    success: bool
    action: AgentAction
    result: Any = None
    error: str | None = None
    execution_time_ms: float = 0.0


class BaseAgent(ABC):
    """
    Abstract base class for AI agents.

    Provides the lifecycle hooks for planning and executing actions.
    Subclasses must implement `plan()` and `execute()` methods.

    Example:
        >>> agent = MyAgent(name="order-agent")
        >>> result = agent.run("Create an order for 5 widgets")
    """

    def __init__(self, name: str = "base-agent") -> None:
        """
        Initialize the agent.

        Args:
            name: Human-readable name for this agent.
        """
        self.name = name
        self.action_history: list[AgentAction] = []
        self.result_history: list[AgentResult] = []
        logger.info("Agent '%s' initialized", name)

    @abstractmethod
    def plan(self, request: str) -> AgentAction:
        """
        Plan an action based on a natural language request.

        Args:
            request: Natural language description of what to do.

        Returns:
            AgentAction describing the planned action.
        """
        ...

    @abstractmethod
    def execute(self, action: AgentAction) -> Any:
        """
        Execute a planned action.

        Args:
            action: The action to execute.

        Returns:
            Result of the execution.
        """
        ...

    def run(self, request: str) -> AgentResult:
        """
        Full agent lifecycle: plan → execute.

        Args:
            request: Natural language request.

        Returns:
            AgentResult with execution outcome.
        """
        import time

        logger.info("[%s] Processing request: %s", self.name, request[:100])

        # Plan
        try:
            action = self.plan(request)
            self.action_history.append(action)
        except Exception as exc:
            logger.error("[%s] Planning failed: %s", self.name, exc)
            dummy_action = AgentAction(
                entity_type="unknown",
                operation="unknown",
                data={},
                metadata={"error": str(exc)},
            )
            return AgentResult(
                success=False,
                action=dummy_action,
                error=f"Planning failed: {exc}",
            )

        # Execute
        start = time.perf_counter()
        try:
            result = self.execute(action)
            elapsed = (time.perf_counter() - start) * 1000

            agent_result = AgentResult(
                success=True,
                action=action,
                result=result,
                execution_time_ms=elapsed,
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("[%s] Execution failed: %s", self.name, exc)
            agent_result = AgentResult(
                success=False,
                action=action,
                error=f"Execution failed: {exc}",
                execution_time_ms=elapsed,
            )

        self.result_history.append(agent_result)
        logger.info(
            "[%s] Action %s: %s (%.1fms)",
            self.name,
            action.action_id[:8],
            "SUCCESS" if agent_result.success else "FAILED",
            elapsed,
        )
        return agent_result

    def get_history(self) -> list[dict[str, Any]]:
        """Get action history as list of dictionaries."""
        return [
            {
                "action_id": r.action.action_id,
                "entity_type": r.action.entity_type,
                "operation": r.action.operation,
                "success": r.success,
                "error": r.error,
                "execution_time_ms": r.execution_time_ms,
            }
            for r in self.result_history
        ]
