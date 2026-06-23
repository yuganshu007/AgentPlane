from datetime import datetime

from sqlmodel import Field, SQLModel


class Agent(SQLModel, table=True):
    __tablename__ = "agents"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    version: str = Field(index=True)
    model: str
    status: str = Field(index=True)
    owner: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class Tool(SQLModel, table=True):
    __tablename__ = "tools"

    id: int | None = Field(default=None, primary_key=True)
    name: str
    risk_level: str
    auth_type: str
    allowed_roles: str
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class AgentRun(SQLModel, table=True):
    __tablename__ = "agent_runs"

    id: int | None = Field(default=None, primary_key=True)
    run_id: str = Field(index=True)
    agent_id: int = Field(index=True)
    input_hash: str
    output_text: str
    latency_ms: int
    status: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class ToolCall(SQLModel, table=True):
    __tablename__ = "tool_calls"

    id: int | None = Field(default=None, primary_key=True)
    run_id: str = Field(index=True)
    tool_name: str = Field(index=True)
    allowed: bool = Field(index=True)
    policy_reason: str
    latency_ms: int
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class EvalRun(SQLModel, table=True):
    __tablename__ = "eval_runs"

    id: int | None = Field(default=None, primary_key=True)
    agent_id: int = Field(index=True)
    dataset_name: str = Field(index=True)
    score: float
    pass_rate: float
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class AgentEvent(SQLModel, table=True):
    __tablename__ = "agent_events"

    id: int | None = Field(default=None, primary_key=True)
    agent_id: int = Field(index=True)
    stage: str = Field(index=True)
    metadata_json: str
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class TraceRecord(SQLModel, table=True):
    __tablename__ = "trace_records"

    id: int | None = Field(default=None, primary_key=True)
    run_id: str = Field(index=True)
    agent_id: int = Field(index=True)
    input_text: str
    output_text: str
    tool_calls: str
    latency_ms: int
    status: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class SyntheticTrace(SQLModel, table=True):
    __tablename__ = "synthetic_traces"

    id: int | None = Field(default=None, primary_key=True)
    run_id: str = Field(index=True)
    agent_id: str = Field(index=True)
    tool_name: str = Field(index=True)
    allowed: bool = Field(index=True)
    policy_reason: str
    latency_ms: int
    status: str = Field(index=True)
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)
    token_count: int
    error_type: str | None = Field(default=None, index=True)
