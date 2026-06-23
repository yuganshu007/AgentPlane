from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from sqlmodel import select

CURRENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURRENT_DIR.parents[1]
sys.path.append(str(CURRENT_DIR))
sys.path.append(str(ROOT_DIR / "packages" / "policy-engine"))
sys.path.append(str(ROOT_DIR / "packages" / "tool-router"))
sys.path.append(str(ROOT_DIR / "packages" / "eval-runner"))
sys.path.append(str(ROOT_DIR / "packages" / "reliability"))

from azure_openai import AzureOpenAIConfig, AzureOpenAIEvaluator  # noqa: E402
from db import check_database, get_session, init_db  # noqa: E402
from evaluator import evaluate_sample, score_evaluation  # noqa: E402
from models import Agent, AgentEvent, AgentRun, EvalRun, Tool, ToolCall, TraceRecord  # noqa: E402
from policy import validate_tool_call  # noqa: E402
from registry import deserialize_roles, load_tool_registry, serialize_roles  # noqa: E402
from schemas import (  # noqa: E402
    AgentCreate,
    AgentDeploy,
    AgentExecuteRequest,
    AgentExecuteResponse,
    AgentPromote,
    AgentResponse,
    AgentStatus,
    EvalRunRequest,
    EvalRunResponse,
    HealthResponse,
    ToolCreate,
    ToolResponse,
    ToolValidationRequest,
    ToolValidationResponse,
    TraceIngestRequest,
    TraceReplayRequest,
    TraceReplayResponse,
)

app = FastAPI(
    title="AgentPlane API",
    description="Foundry-style local agent runtime with governed tool access.",
    version="0.1.0",
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def registry_path() -> str:
    return str(CURRENT_DIR / "tool_registry.yaml")


def event(session, agent_id: int, stage: AgentStatus | str, metadata: dict[str, Any]) -> None:
    value = stage.value if isinstance(stage, AgentStatus) else stage
    session.add(AgentEvent(agent_id=agent_id, stage=value, metadata_json=json.dumps(metadata, sort_keys=True)))


def hash_input(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def deterministic_agent_output(input_text: str, decisions: list[ToolValidationResponse] | None = None) -> str:
    allowed_tools = [decision.tool_name for decision in decisions or [] if decision.allowed]
    tool_summary = ", ".join(allowed_tools) if allowed_tools else "no governed tools"
    return f"AgentPlane response: summarized request '{input_text[:120]}'. Used {tool_summary}."


def tool_response(tool: Tool) -> ToolResponse:
    return ToolResponse(
        id=tool.id,
        name=tool.name,
        risk_level=tool.risk_level,
        auth_type=tool.auth_type,
        allowed_roles=deserialize_roles(tool.allowed_roles),
        created_at=tool.created_at,
    )


@app.post("/agents/register", response_model=AgentResponse)
def register_agent(payload: AgentCreate) -> Agent:
    with get_session() as session:
        agent = Agent(
            name=payload.name,
            version=payload.version,
            model=payload.model,
            owner=payload.owner,
            status=AgentStatus.REGISTERED.value,
        )
        session.add(agent)
        session.commit()
        session.refresh(agent)
        event(session, agent.id, AgentStatus.REGISTERED, {"name": agent.name, "version": agent.version})
        session.commit()
        session.refresh(agent)
        return agent


@app.post("/agents/deploy", response_model=AgentResponse)
def deploy_agent(payload: AgentDeploy) -> Agent:
    with get_session() as session:
        agent = session.get(Agent, payload.agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="agent not found")
        agent.status = AgentStatus.DEPLOYED.value
        event(session, agent.id, AgentStatus.DEPLOYED, {"version": agent.version})
        session.add(agent)
        session.commit()
        session.refresh(agent)
        return agent


@app.post("/agents/promote", response_model=AgentResponse)
def promote_agent(payload: AgentPromote) -> Agent:
    with get_session() as session:
        agent = session.get(Agent, payload.agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="agent not found")
        agent.status = AgentStatus.PROMOTED.value
        event(session, agent.id, AgentStatus.PROMOTED, {"reason": payload.reason or "manual promotion"})
        session.add(agent)
        session.commit()
        session.refresh(agent)
        return agent


@app.post("/agents/{agent_id}/execute", response_model=AgentExecuteResponse)
def execute_agent(agent_id: int, payload: AgentExecuteRequest) -> AgentExecuteResponse:
    started = time.perf_counter()
    run_id = f"run_{uuid4().hex}"
    registry = load_tool_registry(registry_path())
    decisions: list[ToolValidationResponse] = []

    with get_session() as session:
        agent = session.get(Agent, agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="agent not found")
        if agent.status not in {AgentStatus.DEPLOYED.value, AgentStatus.PROMOTED.value}:
            raise HTTPException(status_code=409, detail="agent must be deployed before execution")

        event(session, agent.id, AgentStatus.EXECUTING, {"run_id": run_id})
        for requested_call in payload.tool_calls:
            tool_name = requested_call.get("tool_name", "")
            requested_args = requested_call.get("args", {})
            call_started = time.perf_counter()
            decision = validate_tool_call(payload.user_role, tool_name, registry, requested_args)
            call_latency_ms = int((time.perf_counter() - call_started) * 1000)
            response = ToolValidationResponse(
                tool_name=tool_name,
                allowed=decision.allowed,
                policy_reason=decision.policy_reason,
            )
            decisions.append(response)
            session.add(
                ToolCall(
                    run_id=run_id,
                    tool_name=tool_name,
                    allowed=decision.allowed,
                    policy_reason=decision.policy_reason,
                    latency_ms=call_latency_ms,
                )
            )

        output_text = deterministic_agent_output(payload.input_text, decisions)
        latency_ms = int((time.perf_counter() - started) * 1000)
        session.add(
            AgentRun(
                run_id=run_id,
                agent_id=agent.id,
                input_hash=hash_input(payload.input_text),
                output_text=output_text,
                latency_ms=latency_ms,
                status="success",
            )
        )
        session.add(
            TraceRecord(
                run_id=run_id,
                agent_id=agent.id,
                input_text=payload.input_text,
                output_text=output_text,
                tool_calls=json.dumps([item.model_dump() for item in decisions]),
                latency_ms=latency_ms,
                status="success",
            )
        )
        event(session, agent.id, "trace", {"run_id": run_id, "latency_ms": latency_ms})
        session.commit()

    return AgentExecuteResponse(
        run_id=run_id,
        agent_id=agent_id,
        output_text=output_text,
        status="success",
        latency_ms=latency_ms,
        policy_decisions=decisions,
    )


@app.get("/agents/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: int) -> Agent:
    with get_session() as session:
        agent = session.get(Agent, agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="agent not found")
        return agent


@app.get("/agents", response_model=list[AgentResponse])
def list_agents() -> list[Agent]:
    with get_session() as session:
        return list(session.exec(select(Agent).order_by(Agent.created_at.desc())).all())


@app.post("/tools/register", response_model=ToolResponse)
def register_tool(payload: ToolCreate) -> ToolResponse:
    with get_session() as session:
        tool = Tool(
            name=payload.name,
            risk_level=payload.risk_level,
            auth_type=payload.auth_type,
            allowed_roles=serialize_roles(payload.allowed_roles),
        )
        session.add(tool)
        session.commit()
        session.refresh(tool)
        return tool_response(tool)


@app.get("/tools", response_model=list[ToolResponse])
def list_tools() -> list[ToolResponse]:
    registry = load_tool_registry(registry_path())
    with get_session() as session:
        stored_tools = list(session.exec(select(Tool)).all())

    responses = {tool.name: tool_response(tool) for tool in stored_tools}
    for name, config in registry.items():
        responses.setdefault(
            name,
            ToolResponse(
                id=0,
                name=name,
                risk_level=config["risk_level"],
                auth_type=config.get("auth_type", "service"),
                allowed_roles=config.get("allowed_roles", []),
                created_at=__import__("datetime").datetime.utcnow(),
            ),
        )
    return list(responses.values())


@app.post("/tools/validate", response_model=ToolValidationResponse)
def validate_tool(payload: ToolValidationRequest) -> ToolValidationResponse:
    registry = load_tool_registry(registry_path())
    started = time.perf_counter()
    decision = validate_tool_call(payload.user_role, payload.tool_name, registry, payload.requested_args)
    latency_ms = int((time.perf_counter() - started) * 1000)
    with get_session() as session:
        session.add(
            ToolCall(
                run_id=f"validation_{uuid4().hex}",
                tool_name=payload.tool_name,
                allowed=decision.allowed,
                policy_reason=decision.policy_reason,
                latency_ms=latency_ms,
            )
        )
        session.commit()
    return ToolValidationResponse(
        tool_name=payload.tool_name,
        allowed=decision.allowed,
        policy_reason=decision.policy_reason,
    )


@app.post("/traces/ingest")
def ingest_trace(payload: TraceIngestRequest) -> dict[str, str]:
    with get_session() as session:
        session.add(
            TraceRecord(
                run_id=payload.run_id,
                agent_id=payload.agent_id,
                input_text=payload.input_text,
                output_text=payload.output_text,
                tool_calls=json.dumps(payload.tool_calls),
                latency_ms=payload.latency_ms,
                status=payload.status,
            )
        )
        for item in payload.tool_calls:
            session.add(
                ToolCall(
                    run_id=payload.run_id,
                    tool_name=item.get("tool_name", "unknown"),
                    allowed=bool(item.get("allowed", False)),
                    policy_reason=item.get("policy_reason", "trace ingest"),
                    latency_ms=int(item.get("latency_ms", 0)),
                )
            )
        session.commit()
    return {"status": "ingested", "run_id": payload.run_id}


@app.get("/traces/{run_id}")
def get_trace(run_id: str) -> dict[str, Any]:
    with get_session() as session:
        trace = session.exec(select(TraceRecord).where(TraceRecord.run_id == run_id)).first()
        if trace is None:
            raise HTTPException(status_code=404, detail="trace not found")
        return {
            "run_id": trace.run_id,
            "agent_id": trace.agent_id,
            "input": trace.input_text,
            "output": trace.output_text,
            "tool_calls": json.loads(trace.tool_calls),
            "latency_ms": trace.latency_ms,
            "status": trace.status,
            "created_at": trace.created_at.isoformat(),
        }


@app.post("/traces/replay", response_model=TraceReplayResponse)
def replay_trace(payload: TraceReplayRequest) -> TraceReplayResponse:
    with get_session() as session:
        trace = session.exec(select(TraceRecord).where(TraceRecord.run_id == payload.run_id)).first()
        if trace is None:
            raise HTTPException(status_code=404, detail="trace not found")
        original_output = trace.output_text
        replay_output = deterministic_agent_output(trace.input_text, [])
        replay_run_id = f"replay_{uuid4().hex}"
        event(session, trace.agent_id, "trace_replay", {"source_run_id": trace.run_id, "replay_run_id": replay_run_id})
        session.commit()
    return TraceReplayResponse(
        run_id=payload.run_id,
        replay_run_id=replay_run_id,
        original_output=original_output,
        replay_output=replay_output,
        matched=original_output == replay_output,
    )


@app.post("/evals/run", response_model=EvalRunResponse)
def run_eval(payload: EvalRunRequest) -> EvalRun:
    with get_session() as session:
        agent = session.get(Agent, payload.agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="agent not found")

        azure_evaluator = None
        if payload.provider == "azure_openai":
            try:
                azure_evaluator = AzureOpenAIEvaluator(AzureOpenAIConfig.from_env())
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

        scores = []
        for sample in payload.samples:
            output = sample.get("output_text") or " ".join(sample.get("expected_keywords", []))
            azure_relevance = None
            if azure_evaluator is not None:
                azure_relevance = azure_evaluator.score_relevance(
                    sample.get("input", ""),
                    output,
                    sample.get("expected_keywords", []),
                )
            scores.append(evaluate_sample(sample, output, azure_relevance))
        summary = score_evaluation(scores)
        eval_run = EvalRun(
            agent_id=payload.agent_id,
            dataset_name=payload.dataset_name,
            score=summary["overall_score"],
            pass_rate=summary["pass_rate"],
        )
        session.add(eval_run)
        agent.status = AgentStatus.EVALUATED.value
        session.add(agent)
        event(session, agent.id, AgentStatus.EVALUATED, summary)
        session.commit()
        session.refresh(eval_run)
        return eval_run


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    try:
        check_database()
        return HealthResponse(status="ok", database="ok")
    except Exception:
        return HealthResponse(status="degraded", database="unavailable")


if __name__ == "__main__":
    import os

    import uvicorn

    reload_enabled = os.getenv("AGENTPLANE_RELOAD", "false").lower() == "true"
    host = os.getenv("AGENTPLANE_HOST", "127.0.0.1")
    port = int(os.getenv("AGENTPLANE_PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=reload_enabled)
