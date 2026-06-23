from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    policy_reason: str


def validate_tool_call(
    user_role: str,
    tool_name: str,
    registry: dict[str, dict],
    requested_args: dict | None = None,
) -> PolicyDecision:
    requested_args = requested_args or {}
    tool = registry.get(tool_name)
    if tool is None:
        return PolicyDecision(False, f"tool '{tool_name}' not found")

    allowed_roles = tool.get("allowed_roles", [])
    if user_role not in allowed_roles:
        return PolicyDecision(False, f"role '{user_role}' not allowed for tool '{tool_name}'")

    if tool.get("risk_level") == "high" and user_role != "admin":
        return PolicyDecision(False, "high-risk tool requires admin role")

    if tool_name == "create_ticket" and not requested_args.get("ticket_title"):
        return PolicyDecision(False, "missing required argument: ticket_title")

    if tool_name == "query_customer_data" and not requested_args.get("customer_id"):
        return PolicyDecision(False, "missing required argument: customer_id")

    return PolicyDecision(True, "allowed")
