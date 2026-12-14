# Network Observability & Incident Response Platform

Production-oriented independent engineering lab, v3. An authenticated event ingestion and incident replay service with transactional deduplication, persistent evidence and live local TCP probes. BGP, OSPF and interface state events are synthetic, not collected from employer routers.

## Architecture
```mermaid
flowchart LR
 E[Event replay / TCP probe] --> API[FastAPI ingestion]
 API --> V[Validation / idempotency]
 V --> D[(SQLite WAL)]
 D --> C[Ordered state machine]
 C --> I[Incident timeline]
 C --> M[Metrics / Prometheus rules]
```

## Quick start
```sh
python -m venv .venv
# Activate the virtual environment before continuing.
python -m pip install -r requirements-dev.txt
python -m pytest -q
python demo_run.py
python setup_env.py
docker compose up --build -d
```
Open http://localhost:8001/docs. Docker is optional for tests and the reproducible demo. To run without Docker, load the two `.env` values into your local shell as environment variables, then run `python -m uvicorn service:app --host 127.0.0.1 --port 8001`.

## Workflow
- Operator: `POST /events` with `{"events":[...]}`; use `fixtures/events.json` for sample events. Batch size 1–1,000; maximum 20,000 unique lab records. Exact duplicates are ignored, conflicting IDs reject and roll back the whole batch. Late events are reordered on read.
- Either role: `GET /incidents` returns a per-device/signal incident timeline, durations and open state. Reviewer: `GET /audit-log`. Local health and aggregate metrics are available without a token.
- `tcp_probe.py` performs a bounded TCP connection check against a single explicitly authorized endpoint. `demo_run.py` opens, closes and reopens a loopback listener, then ingests the observed state transitions.

## Verification and operations
`demo/summary.json` records a 1,000-event ingestion batch, replay deduplication and actual loopback failure/recovery. Timing is local in-process API time, not a production throughput or MTTR claim. Tests cover conflicting ID rollback, authentication, invalid timestamps, persistence, replay and a live local TCP outage. See [runbook](docs/operations.md) and [demo](demo/summary.json). Remote CI, Docker and Prometheus have not yet run in the authoring environment.

## Boundaries
Incident grouping is per device and signal; it is not topology-based root cause analysis. No verified live BGP/OSPF session collection yet; a two-router lab is supplied below. No physical failover, external notification delivery or automated remediation. No SLA is asserted. A real deployment needs durable streaming ingestion, retention, topology-aware correlation, secure collector integration, a scalable datastore and load testing. Use only authorized lab endpoints, and credit actual contributors including AI assistance.

## V3: reproducible deployment verification
The workflow runs on pushes, pull requests and manual dispatch. It builds and starts Docker Compose, validates Prometheus configuration, exercises authenticated HTTP endpoints, restarts the API to check persistence, verifies metrics scraping, and waits for the finding alert to fire and resolve. Evidence JSON and diagnostic logs are uploaded to the Actions run as `lab-verification`. These checks are supplied but have not yet been executed on a Docker host or GitHub runner by the authoring environment.

Run on a fresh disposable stack only (the smoke test deliberately modifies lab state):
```sh
python setup_env.py  # once, if .env does not already exist
docker compose --profile monitoring up -d --build
python deployment_smoke.py
docker compose --profile routing up -d --build router-a router-b
python routing_smoke.py
```
The Prometheus UI is on http://localhost:9091; inspect Status > Targets and Alerts. Evidence is written into `output/`. To remove only this lab's disposable containers and database volume, use `docker compose --profile "*" down -v` from this repository. This deletes lab data. Never use these commands in employer environments.

### Live routing lab
Two isolated FRRouting containers use eBGP and OSPF on a private Docker bridge with fixed lab-only addresses. `routing_smoke.py` reads real JSON neighbor state through `vtysh`, submits observed up/down/up transitions to the API, and checks that both incidents close after the second router restarts. Router containers need networking capabilities; only run on a trusted disposable Docker host. No alternate path is provided: this measures adjacency loss/recovery, not redundant-path failover. The live check is pending execution; the parser tests use synthetic JSON. If the lab subnet conflicts with your local Docker networks, choose a different subnet consistently in Compose, both configs and the parser.

### Local verification evidence
The V3 test suite includes a real loopback HTTP integration test that starts a separate Uvicorn process and checks readiness, authorization and Prometheus exposition content type. `demo/summary.json` reports workload results separately from test counts. See `docs/verification.md` for verified vs pending capabilities.

Local authoring run: **13 tests passed** (Python 3.13.5); see [local verification record](demo/local-verification.json). GitHub runner uses Python 3.12.
