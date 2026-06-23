from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    REGISTERED = "registered"
    DEPLOYED = "deployed"
    EXECUTING = "executing"
    EVALUATED = "evaluated"
    PROMOTED = "promoted"


class AgentCreate(BaseModel):
    name: str
    version: str
    model: str
    owner: str


class AgentDeploy(BaseModel):
    agent_id: int


class AgentPromote(BaseModel):
    agent_id: int
    reason: str | None = None


class AgentResponse(BaseModel):
    id: int
    name: str
    version: str
    model: str
    status: AgentStatus
    owner: str
    created_at: datetime


class ToolCreate(BaseModel):
    name: str
    risk_level: str
    auth_type: str
    allowed_roles: list[str]


class ToolResponse(BaseModel):
    id: int
    name: str
    risk_level: str
    auth_type: str
    allowed_roles: list[str]
    created_at: datetime


class ToolValidationRequest(BaseModel):
    user_role: str
    tool_name: str
    requested_args: dict = Field(default_factory=dict)


class ToolValidationResponse(BaseModel):
    tool_name: str
    allowed: bool
    policy_reason: str


class AgentExecuteRequest(BaseModel):
    input_text: str
    user_role: str
    tool_calls: list[dict] = Field(default_factory=list)


class AgentExecuteResponse(BaseModel):
    run_id: str
    agent_id: int
    output_text: str
    status: str
    latency_ms: int
    policy_decisions: list[ToolValidationResponse]


class TraceIngestRequest(BaseModel):
    run_id: str
    agent_id: int
    input_text: str
    output_text: str
    tool_calls: list[dict]
    latency_ms: int
    status: str


class EvalRunRequest(BaseModel):
    agent_id: int
    dataset_name: str
    samples: list[dict] = Field(default_factory=list)
    provider: str = "local"


class EvalRunResponse(BaseModel):
    id: int
    agent_id: int
    dataset_name: str
    score: float
    pass_rate: float
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    database: str


class TraceReplayRequest(BaseModel):
    run_id: str
    user_role: str = "developer"


class TraceReplayResponse(BaseModel):
    run_id: str
    replay_run_id: str
    original_output: str
    replay_output: str
    matched: bool
