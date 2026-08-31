import pytest
from app.tools.validation import ToolPolicy, ToolPolicyError


def test_read_tool_can_execute_without_approval():
    policy = ToolPolicy()
    decision = policy.inspect("query_orders", {"user_id": "u-1"})
    assert decision.requires_approval is False
    assert decision.risk == "low"


def test_ticket_write_requires_explicit_approval():
    policy = ToolPolicy()
    decision = policy.inspect("create_ticket", {"title": "VPN 故障", "idempotency_key": "k-1"})
    assert decision.requires_approval is True
    assert decision.risk == "high"


def test_unknown_tool_is_denied():
    with pytest.raises(ToolPolicyError):
        ToolPolicy().inspect("drop_database", {})


def test_guest_role_cannot_use_business_tools():
    with pytest.raises(ToolPolicyError):
        ToolPolicy().inspect("query_orders", {"user_id": "u-1"}, actor_role="GUEST")
