from pathlib import Path

import yaml


def load_tool_registry(path: str) -> dict[str, dict]:
    raw = Path(path).read_text()
    parsed = yaml.safe_load(raw) or {}
    tools = parsed.get("tools", [])
    return {tool["name"]: tool for tool in tools}


def serialize_roles(roles: list[str]) -> str:
    return ",".join(sorted(set(roles)))


def deserialize_roles(raw: str) -> list[str]:
    if not raw:
        return []
    return [role.strip() for role in raw.split(",") if role.strip()]
