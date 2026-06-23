from __future__ import annotations

import db
from conftest import reset_database
from fastapi.testclient import TestClient
from main import app
from models import ToolCall
from sqlmodel import select


def client() -> TestClient:
    reset_database()
    return TestClient(app)


def test_agent_lifecycle_execute_trace_eval_and_promote() -> None:
    test_client = client()

    registered = test_client.post(
        "/agents/register",
        json={"name": "support_bot", "version": "1.0.0", "model": "mock-gpt", "owner": "platform"},
    )
    assert registered.status_code == 200
    agent_id = registered.json()["id"]

    deployed = test_client.post("/agents/deploy", json={"agent_id": agent_id})
    assert deployed.status_code == 200
    assert deployed.json()["status"] == "deployed"

    executed = test_client.post(
        f"/agents/{agent_id}/execute",
        json={
            "input_text": "Summarize incident",
            "user_role": "developer",
            "tool_calls": [{"tool_name": "search_docs", "args": {"query": "incident"}}],
        },
    )
    assert executed.status_code == 200
    run_id = executed.json()["run_id"]

    trace = test_client.get(f"/traces/{run_id}")
    assert trace.status_code == 200
    assert trace.json()["run_id"] == run_id

    replay = test_client.post("/traces/replay", json={"run_id": run_id, "user_role": "developer"})
    assert replay.status_code == 200
    assert replay.json()["run_id"] == run_id

    evaluated = test_client.post(
        "/evals/run",
        json={
            "agent_id": agent_id,
            "dataset_name": "incident_eval",
            "samples": [
                {
                    "expected_keywords": ["root cause", "latency", "tool failure"],
                    "output_text": "root cause latency tool failure",
                    "latency_ms": 100,
                }
            ],
        },
    )
    assert evaluated.status_code == 200
    assert evaluated.json()["score"] >= 0.85

    promoted = test_client.post("/agents/promote", json={"agent_id": agent_id, "reason": "eval passed"})
    assert promoted.status_code == 200
    assert promoted.json()["status"] == "promoted"


def test_tool_validation_audits_policy_decision() -> None:
    test_client = client()
    response = test_client.post(
        "/tools/validate",
        json={"user_role": "developer", "tool_name": "query_customer_data", "requested_args": {"customer_id": "1"}},
    )
    assert response.status_code == 200
    assert response.json()["allowed"] is False

    with db.get_session() as session:
        rows = list(session.exec(select(ToolCall)).all())
    assert len(rows) == 1
    assert rows[0].tool_name == "query_customer_data"
    assert rows[0].allowed is False


def test_health_and_tool_listing() -> None:
    test_client = client()
    assert test_client.get("/health").json()["status"] == "ok"
    tools = test_client.get("/tools")
    assert tools.status_code == 200
    assert {tool["name"] for tool in tools.json()} >= {"search_docs", "query_customer_data", "create_ticket"}
