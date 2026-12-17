"""Standalone API for a synthetic production environment.

This application intentionally has no dependency on the future Incident Command
Center. It exposes ordinary HTTP APIs that any external consumer can use.
"""

import asyncio
from datetime import datetime, timezone
from typing import Any
from fastapi import FastAPI, HTTPException
from .scenarios import SCENARIOS, get_scenario_catalog
from .schemas import (
    OrderRequest,
    OrderResponse,
    ScenarioInjectionRequest,
    ScenarioInjectionResponse,
)
from .state import simulator_state

# =================================[ FAST-API - APP SETUP ]=================================

app = FastAPI(
    title="Incident Simulator",
    summary="Standalone Production Environment Simulator",
    description=(
        "A standalone, deterministic simulator for testing incident detection, "
        "investigation, and response systems. It is not connected to real infrastructure."
        "Check README for more information."
    ),
    version="1.0.0",
)

SERVICE_BASELINE: list[dict[str, Any]] = [
    {"service": "api-gateway", "type": "application", "depends_on": ["order-service"]},
    {"service": "order-service", "type": "application", "depends_on": ["inventory-service", "payment-service", "postgresql", "rabbitmq"]},
    {"service": "payment-service", "type": "application", "depends_on": ["postgresql"]},
    {"service": "inventory-service", "type": "application", "depends_on": ["postgresql"]},
    {"service": "postgresql", "type": "database", "depends_on": []},
    {"service": "rabbitmq", "type": "message_broker", "depends_on": []},
]


def _active_scenario_ids() -> list[str]:
    return [item["scenario_id"] for item in simulator_state.active()]


def _service_status(service: str, effects: dict[str, Any]) -> str:
    if service == "inventory-service" and effects.get("inventory_down"):
        return "down"
    if service == "inventory-service" and effects.get("inventory_timeout"):
        return "degraded"
    if service == "payment-service" and (effects.get("payment_error") or effects.get("payment_latency_ms", 0) > 0):
        return "degraded"
    if service in {"order-service", "postgresql"} and effects.get("database_unavailable"):
        return "degraded"
    if service == "order-service" and effects.get("cpu_utilization_pct", 0) >= 90:
        return "degraded"
    if service == "payment-service" and effects.get("memory_utilization_pct", 0) >= 90:
        return "degraded"
    if service == "rabbitmq" and effects.get("queue_depth", 0) > 5000:
        return "degraded"
    return "healthy"


# =================================[ API ENDPOINTS ]=================================

@app.get("/", tags=["Simulator"])
async def root() -> dict[str, str]:
    return {
        "name": "Production Environment Simulator",
        "status": "running",
        "docs": "/docs",
        "note": "Standalone simulator. No connection to real production systems.",
    }


@app.get("/health", tags=["Simulator"])
async def health() -> dict[str, str]:
    return {"status": "OK", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/api/v1/ops/services", tags=["Operations"])
async def list_services() -> dict[str, Any]:
    effects = simulator_state.combined_effects()
    services = []
    for item in SERVICE_BASELINE:
        services.append({**item, "status": _service_status(item["service"], effects)})
    return {"services": services}


@app.get("/api/v1/ops/topology", tags=["Operations"])
async def get_topology() -> dict[str, Any]:
    nodes = [
        {"id": item["service"], "type": item["type"]}
        for item in SERVICE_BASELINE
    ]
    edges = [
        {"source": item["service"], "target": dependency}
        for item in SERVICE_BASELINE
        for dependency in item["depends_on"]
    ]
    return {"nodes": nodes, "edges": edges}


@app.get("/api/v1/ops/scenarios", tags=["Scenario Control"])
async def list_scenarios() -> dict[str, Any]:
    return {"scenarios": get_scenario_catalog()}


@app.get("/api/v1/ops/scenarios/active", tags=["Scenario Control"])
async def list_active_scenarios() -> dict[str, Any]:
    return {"active_scenarios": simulator_state.active()}


@app.post(
    "/api/v1/ops/scenarios/{scenario_id}/inject",
    response_model=ScenarioInjectionResponse,
    tags=["Scenario Control"],
)
async def inject_scenario(
    scenario_id: str,
    request: ScenarioInjectionRequest,
) -> dict[str, Any]:
    if scenario_id not in SCENARIOS:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {scenario_id}")
    return simulator_state.inject(scenario_id, request.duration_seconds)


@app.delete("/api/v1/ops/scenarios/{scenario_id}", tags=["Scenario Control"])
async def reset_scenario(scenario_id: str) -> dict[str, Any]:
    if scenario_id not in SCENARIOS:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {scenario_id}")
    was_active = simulator_state.reset(scenario_id)
    return {"scenario_id": scenario_id, "reset": was_active}


@app.post("/api/v1/ops/scenarios/reset-all", tags=["Scenario Control"])
async def reset_all_scenarios() -> dict[str, int]:
    return {"reset_count": simulator_state.reset_all()}


@app.post("/api/v1/orders", response_model=OrderResponse, tags=["Simulated Business Traffic"])
async def create_order(request: OrderRequest) -> OrderResponse:
    """Generate synthetic business traffic that can be affected by injected faults."""
    effects = simulator_state.combined_effects()
    active_ids = _active_scenario_ids()
    simulated_latency_ms = 80

    if effects.get("database_unavailable"):
        return OrderResponse(
            order_id=simulator_state.next_order_id(),
            status="failed",
            message="Order persistence failed: database connection pool is exhausted.",
            simulated_latency_ms=simulated_latency_ms,
            services_involved=["api-gateway", "order-service", "postgresql"],
            active_scenarios=active_ids,
        )

    if effects.get("inventory_down"):
        return OrderResponse(
            order_id=simulator_state.next_order_id(),
            status="failed",
            message="Order validation failed: inventory-service is unavailable.",
            simulated_latency_ms=simulated_latency_ms,
            services_involved=["api-gateway", "order-service", "inventory-service"],
            active_scenarios=active_ids,
        )

    simulated_latency_ms += int(effects.get("payment_latency_ms", 0))
    simulated_latency_ms += int(effects.get("inventory_latency_ms", 0))
    simulated_latency_ms += min(int(effects.get("queue_oldest_message_age_seconds", 0)) * 5, 1000)

    # Use non-blocking sleep to simulate network delay without blocking the ASGI event loop.
    await asyncio.sleep(min(simulated_latency_ms, 5000) / 1000)

    if effects.get("payment_error"):
        return OrderResponse(
            order_id=simulator_state.next_order_id(),
            status="failed",
            message="Order payment failed: payment-service returned an upstream error.",
            simulated_latency_ms=simulated_latency_ms,
            services_involved=["api-gateway", "order-service", "payment-service"],
            active_scenarios=active_ids,
        )

    if effects.get("inventory_timeout"):
        return OrderResponse(
            order_id=simulator_state.next_order_id(),
            status="failed",
            message="Order validation failed: inventory-service request timed out.",
            simulated_latency_ms=simulated_latency_ms,
            services_involved=["api-gateway", "order-service", "inventory-service"],
            active_scenarios=active_ids,
        )

    return OrderResponse(
        order_id=simulator_state.next_order_id(),
        status="accepted",
        message=f"Order for {request.quantity} x {request.item_id} accepted.",
        simulated_latency_ms=simulated_latency_ms,
        services_involved=[
            "api-gateway", "order-service", "inventory-service", "payment-service", "postgresql"
        ],
        active_scenarios=active_ids,
    )
