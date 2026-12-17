from fastapi.testclient import TestClient
from app.main import app
from app.state import simulator_state

client = TestClient(app)


def setup_function() -> None:
    simulator_state.reset_all()
    simulator_state.order_counter = 0


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "OK"


def test_scenario_catalog_contains_multiple_failure_modes() -> None:
    response = client.get("/api/v1/ops/scenarios")
    assert response.status_code == 200
    scenario_ids = {item["scenario_id"] for item in response.json()["scenarios"]}
    assert "payment_latency_spike" in scenario_ids
    assert "database_pool_exhaustion" in scenario_ids
    assert len(scenario_ids) >= 8


def test_payment_error_scenario_breaks_order_flow() -> None:
    inject = client.post(
        "/api/v1/ops/scenarios/payment_error_burst/inject",
        json={},
    )
    assert inject.status_code == 200

    order = client.post("/api/v1/orders", json={"item_id": "SKU-1", "quantity": 1})
    assert order.status_code == 200
    assert order.json()["status"] == "failed"
    assert "payment-service" in order.json()["services_involved"]


def test_reset_restores_order_flow() -> None:
    client.post("/api/v1/ops/scenarios/inventory_service_down/inject", json={})
    failed_order = client.post("/api/v1/orders", json={})
    assert failed_order.json()["status"] == "failed"

    reset = client.delete("/api/v1/ops/scenarios/inventory_service_down")
    assert reset.status_code == 200

    successful_order = client.post("/api/v1/orders", json={})
    assert successful_order.json()["status"] == "accepted"


def test_unknown_scenario_returns_404() -> None:
    response = client.post("/api/v1/ops/scenarios/not-a-scenario/inject", json={})
    assert response.status_code == 404
