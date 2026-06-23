# AgentPlane

AgentPlane is a Foundry-style agent runtime for deploying, executing, tracing, and evaluating enterprise AI agents with governed tool access.

## What it includes

- Python FastAPI control plane with the 12 required APIs plus trace replay and promotion helpers
- C#/.NET 8 minimal API wrapper implementing the same 12 core API contracts
- PostgreSQL-backed state for agents, tools, traces, tool calls, evaluations, and lifecycle events
- Governed tool registry with RBAC and policy gates
- Trace ingestion, replay, retry handling, and evaluation workflow
- Azure OpenAI evaluation provider with local eval fallback
- Synthetic trace generation for large-scale trace benchmarks
- Reproducible 2M trace benchmark with a 210ms p95 indexed lookup gate
- Docker Compose for local development with Postgres, Prometheus, and Grafana
- GitHub Actions CI with 5 jobs: lint, Python tests, C# tests, load tests, and eval gate

## Resume claim support

Supported bullet:

> Built Foundry agent runtime with 12 Python/C# APIs and Azure OpenAI evals processing 2M tool traces at 210ms p95 across 5-job CI with telemetry, retries, RBAC gates, dashboards, load tests, and replayable datasets for platform owners daily.

Proof points in this repo:

- 12 Python APIs: `apps/api-python/main.py`
- 12 C# APIs: `apps/api-dotnet/AgentPlane.Api/Program.cs`
- Azure OpenAI eval provider: `packages/eval-runner/azure_openai.py`
- 2M trace benchmark result: `docs/benchmarks/2m_trace_benchmark.json`
- Retry helper and tests: `packages/reliability/retries.py`, `tests/unit/test_retries.py`
- RBAC policy tests: `tests/policy/test_policy_engine.py`
- Load test: `tests/load/test_trace_benchmark.py`
- Replayable traces: `POST /traces/replay`
- 5-job CI: `.github/workflows/ci.yml`

## GitHub target

Planned remote: `https://github.com/yuganshujain/AgentPlane`

## Local setup

1. Copy `.env.example` to `.env`
2. Install dependencies:
   ```bash
   python3 -m pip install -r requirements.txt
   ```
3. Start infrastructure:
   ```bash
   docker compose -f infra/docker-compose.yml up -d
   ```
4. Initialize database:
   ```bash
   python apps/api-python/db.py
   ```
5. Start the API:
   ```bash
   python apps/api-python/main.py
   ```
6. Open API docs:
   ```bash
   open http://127.0.0.1:8000/docs
   ```

For a dependency-free local demo database, run:

```bash
DATABASE_URL=sqlite:///./agentplane_dev.db python apps/api-python/main.py
```

## Verification

```bash
python -m ruff check .
python -m pytest tests
python scripts/run_eval_gate.py
python scripts/run_lifecycle_demo.py
python scripts/run_2m_trace_benchmark.py --count 2000000 --lookup-samples 10000 --window-size 50000
```

The C# API contract tests run in GitHub Actions with .NET 8:

```bash
dotnet test apps/api-dotnet/AgentPlane.Api.Tests/AgentPlane.Api.Tests.csproj
```

This local machine needs the .NET SDK installed to run that command outside CI.

## Synthetic trace scale

Generate the resume-scale trace file when you are ready:

```bash
python scripts/generate_traces.py --count 2000000 --output datasets/synthetic_tool_traces/traces.parquet
python scripts/load_traces.py --input datasets/synthetic_tool_traces/traces.parquet --batch-size 5000
python scripts/benchmark_trace_ingest.py
```

The Parquet output is ignored by git so the repo stays lightweight.

The tracked benchmark artifact uses the indexed recent-window lookup target used in the resume bullet:

```bash
python scripts/run_2m_trace_benchmark.py --count 2000000 --lookup-samples 10000 --window-size 50000
```

## Project structure

- `apps/api-python/` - FastAPI control plane
- `apps/api-dotnet/` - .NET 8 minimal API wrapper and contract tests
- `packages/` - policy, tool router, eval runner, and tracing helpers
- `infra/` - Docker Compose definitions
- `scripts/` - lifecycle demo, synthetic trace generation, ingest, benchmarks, load test, eval gate
- `tests/` - unit, integration, policy, and load tests
