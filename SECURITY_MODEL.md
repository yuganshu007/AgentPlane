# AgentPlane Security Model

AgentPlane is built with enterprise-grade governance in mind. The security model covers identity, policy gates, tool access, and trace auditing.

## Identity and RBAC

- Agents are owned by a user or service identity
- Tools declare `allowed_roles`
- Policy decisions are enforced at runtime before tool invocation

## Policy gates

- High-risk tools are restricted to `admin`
- Medium-risk tools are available to `developer` and `admin`
- Low-risk tools are available to all authorized roles

## Trace and audit

- All tool validation decisions are recorded in `tool_calls`
- Agent lifecycle transitions are emitted to `agent_events`
- Trace replay lets teams compare current behavior against historical runs

## CI safety gates

- Evaluation gate fails if overall score < 0.85
- Policy compliance must be 100%
- Schema validity must be 100%
- Latency thresholds are enforced as part of the evaluation workflow
- Load tests enforce the 210ms p95 indexed trace lookup budget
- Azure OpenAI evaluator calls use retry/backoff for transient provider failures
