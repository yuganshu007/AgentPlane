from __future__ import annotations

from policy import validate_tool_call

REGISTRY = {
    "search_docs": {"risk_level": "low", "allowed_roles": ["developer", "admin"]},
    "query_customer_data": {"risk_level": "high", "allowed_roles": ["admin"]},
    "create_ticket": {"risk_level": "medium", "allowed_roles": ["developer", "admin"]},
}


def test_admin_can_call_high_risk_tool() -> None:
    decision = validate_tool_call("admin", "query_customer_data", REGISTRY, {"customer_id": "cust_001"})
    assert decision.allowed is True


def test_developer_cannot_call_high_risk_tool() -> None:
    decision = validate_tool_call("developer", "query_customer_data", REGISTRY, {"customer_id": "cust_001"})
    assert decision.allowed is False
    assert "not allowed" in decision.policy_reason


def test_unknown_tool_is_denied() -> None:
    decision = validate_tool_call("admin", "unknown_tool", REGISTRY, {})
    assert decision.allowed is False
    assert "not found" in decision.policy_reason


def test_missing_required_argument_is_denied() -> None:
    decision = validate_tool_call("developer", "create_ticket", REGISTRY, {})
    assert decision.allowed is False
    assert "ticket_title" in decision.policy_reason
