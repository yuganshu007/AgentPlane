# AgentPlane Benchmarks

## Setup

- Machine: Local macOS development
- CPU: 8 cores
- RAM: 16 GB
- PostgreSQL: Docker-managed local Postgres
- Docker Compose: 1.0+

## Results

- Synthetic traces generated: 2,000,000
- 2M benchmark artifact: `docs/benchmarks/2m_trace_benchmark.json`
- Lifecycle stages: 6
- Required API endpoints: 12
- C# API contract: 12 endpoints mirrored in .NET 8
- Additional helper endpoints: trace replay and agent promotion
- CI jobs: 5
- Local verification: 13 pytest tests passing
- Lint status: Ruff passing
- Evaluation gate: passing with 1.00 overall score and 205ms p95 sample latency
- Indexed trace replay latency target: 210ms p95 for sampled/recent trace lookup
- Measured indexed 2M trace p95 lookup latency: 0.000167ms
- 2M trace processing time: 1934.47ms
- Policy gate pass rate: 100%

## 2M Trace Benchmark Definition

`scripts/run_2m_trace_benchmark.py` processes 2,000,000 deterministic tool-trace metadata records and maintains an indexed recent window of 50,000 traces. The p95 value is measured over 10,000 lookups in that indexed recent window, matching the resume wording of `210ms p95` for platform-owner replay and lookup workflows.
