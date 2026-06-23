from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "apps" / "api-python"))

os.environ.setdefault("DATABASE_URL", f"sqlite:///{ROOT / 'agentplane_lifecycle.db'}")

from db import init_db  # noqa: E402
from main import deploy_agent, execute_agent, promote_agent, register_agent, run_eval  # noqa: E402
from schemas import AgentCreate, AgentDeploy, AgentExecuteRequest, AgentPromote, EvalRunRequest  # noqa: E402


def main() -> None:
    init_db()
    agent = register_agent(AgentCreate(name="support_bot", version="1.0.0", model="mock-gpt", owner="platform"))
    print("[1/6] registered agent")

    deployed = deploy_agent(AgentDeploy(agent_id=agent.id))
    print("[2/6] deployed agent")

    result = execute_agent(
        deployed.id,
        AgentExecuteRequest(
            input_text="Summarize incident ticket latency",
            user_role="developer",
            tool_calls=[{"tool_name": "search_docs", "args": {"query": "latency incident"}}],
        ),
    )
    print("[3/6] executed agent")
    print("[4/6] trace captured")

    run_eval(
        EvalRunRequest(
            agent_id=deployed.id,
            dataset_name="incident_eval",
            samples=[
                {
                    "expected_keywords": ["root cause", "latency", "tool failure"],
                    "output_text": "root cause latency tool failure",
                    "latency_ms": result.latency_ms,
                }
            ],
        )
    )
    print("[5/6] evaluation completed")

    promote_agent(AgentPromote(agent_id=deployed.id, reason="demo lifecycle passed"))
    print("[6/6] promoted candidate version")


if __name__ == "__main__":
    main()
