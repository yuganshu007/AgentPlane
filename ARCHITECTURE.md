# AgentPlane Architecture

AgentPlane is designed as a local-first platform with an optional Azure-ready mode. It is built around a Python FastAPI control plane, a governed tool registry, a lifecycle event stream, and replayable trace storage.

## Components

- `apps/api-python/`: FastAPI control plane exposing agent and tool APIs, trace ingestion, eval workflows, and health checks.
- `apps/api-dotnet/`: .NET 8 minimal API exposing the same 12 core API contracts for C# consumers.
- `packages/policy-engine/`: Policy decision logic for tool access and RBAC enforcement.
- `packages/tool-router/`: Tool registry loader and validation helper.
- `packages/eval-runner/`: Local and Azure OpenAI evaluation workflow for agent output, compliance, and latency.
- `packages/reliability/`: Retry/backoff helpers used by provider integrations.
- `packages/trace-sdk/`: Trace and telemetry helpers.
- `infra/docker-compose.yml`: Local stack with PostgreSQL, Prometheus, and Grafana.

## Runtime flow

1. `POST /agents/register` registers an agent definition.
2. `POST /agents/deploy` promotes an agent to deployed status.
3. `POST /agents/{id}/execute` runs agent code, records tool calls, and stores a trace.
4. `POST /traces/ingest` persists structured trace data.
5. `POST /evals/run` evaluates agent output, producing scores and policy compliance events.
6. `POST /agents/promote` promotes evaluated candidates.
7. `scripts/run_lifecycle_demo.py` demonstrates the full lifecycle, including promotion.

## Governance

- Tool registry is defined in `apps/api-python/tool_registry.yaml`
- Policy engine enforces role-based allowed roles and argument constraints
- Tool calls are audited to `tool_calls` and `agent_events`

## Observability

- API request and execution latency are captured using trace payloads
- `traces` support replay and behavior comparison
- Prometheus and Grafana services are included for local telemetry monitoring
- `docs/benchmarks/2m_trace_benchmark.json` records the current 2M-trace benchmark result
