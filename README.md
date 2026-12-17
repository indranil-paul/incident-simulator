# Production Environment Simulator

A standalone synthetic production environment for testing incident detection, investigation, and response platforms.

**Boundary:** This project is independent. It does not import, call, or share a database, queue, package, or runtime with the future Incident Command Center. It exposes ordinary HTTP APIs only.

**The repository structure**
```
incident-simulator/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── schemas.py
│   ├── state.py
│   └── scenarios.py
│
├── tests/
│   └── test_simulator.py
│
├── requirements.txt
├── run.py
├── Dockerfile
├── compose.yaml
├── .gitignore
└── README.md
```

## What is included in this starter

- FastAPI control API
- Simulated service topology: API Gateway, Order, Payment, Inventory, PostgreSQL, RabbitMQ
- Scenario catalog with 10 deterministic failure modes
- Fault injection, reset, and optional automatic expiry
- Synthetic order traffic affected by active faults
- Docker Compose setup
- Basic API tests

The simulator does not connect to real infrastructure and does not execute real destructive operations.

## Run locally (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open <http://127.0.0.1:8000/docs> for Swagger UI.

## Run with Docker

```bash
docker compose up --build
```

## Run tests

```bash
pytest -q
```

## First API walkthrough

1. Inspect the service topology: `GET /api/v1/ops/topology`
2. List failure scenarios: `GET /api/v1/ops/scenarios`
3. Inject a payment error: `POST /api/v1/ops/scenarios/payment_error_burst/inject` with `{}`
4. Generate business traffic: `POST /api/v1/orders` with `{"item_id":"SKU-001","quantity":1}`
5. Inspect service health: `GET /api/v1/ops/services`
6. Reset the fault: `DELETE /api/v1/ops/scenarios/payment_error_burst`
7. Generate another order and observe recovery.

To auto-reset a scenario, pass a duration, for example `{"duration_seconds":60}`.

## Current limitations (intentional for the first milestone)

- Scenario state is in memory and resets when the process restarts.
- Metrics, structured logs, traces, and alert rules are the next implementation milestone.
- The services are modeled as logical service boundaries inside one simulator process. We can split them into separate containers later if that adds value to the tests.
- No Celery, RabbitMQ, LLM, MCP, or React dependency is included in this project.

## Planned scenarios

The catalog starts with payment latency, payment errors, inventory outage, database pool exhaustion, queue backlog, CPU saturation, memory pressure, deployment regression, network timeout, and a cascading payment failure.

## Example execution

### Scenario: Payment Service Failure

1. Inject `payment_error_burst` scenario.
2. Generate 100 order requests.
3. Payment Service starts returning simulated errors.
4. Logs record payment failures, traces record failed requests, and metrics show an increased error rate.
5. Alert Engine detects the threshold breach.
6. External consumers retrieve the incident evidence through REST APIs.
