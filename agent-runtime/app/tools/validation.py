from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class ToolPolicyError(ValueError):
    pass


@dataclass(frozen=True)
class ToolDecision:
    name: str
    risk: str
    requires_approval: bool


class ToolPolicy:
    _policy = {
        "knowledge_search": ToolDecision("knowledge_search", "low", False),
        "query_orders": ToolDecision("query_orders", "low", False),
        "create_ticket": ToolDecision("create_ticket", "high", True),
    }

    def inspect(self, name: str, arguments: dict[str, Any], actor_role: str | None = None) -> ToolDecision:
        if name not in self._policy:
            raise ToolPolicyError(f"tool is not allowlisted: {name}")
        decision = self._policy[name]
        if actor_role is not None and actor_role.upper() == "GUEST" and name in {"query_orders", "create_ticket"}:
            raise ToolPolicyError(f"role is not allowed to call business tool: {actor_role}")
        if decision.requires_approval and not arguments.get("idempotency_key"):
            raise ToolPolicyError("side-effect tool requires idempotency_key")
        return decision
