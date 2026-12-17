from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ScenarioInjectionRequest(BaseModel):
    duration_seconds: int | None = Field(
        default=None,
        ge=5,
        le=3600,
        description="Optional automatic reset duration. Omit to keep the fault active until manually reset.",
    )


class ScenarioInjectionResponse(BaseModel):
    activation_id: str
    scenario_id: str
    name: str
    severity: Literal["info", "warning", "critical"]
    target_services: list[str]
    effects: dict[str, Any]
    activated_at: datetime
    expires_at: datetime | None


class OrderRequest(BaseModel):
    item_id: str = Field(default="SKU-001", min_length=1, max_length=64)
    quantity: int = Field(default=1, ge=1, le=100)


class OrderResponse(BaseModel):
    order_id: str
    status: Literal["accepted", "failed"]
    message: str
    simulated_latency_ms: int
    services_involved: list[str]
    active_scenarios: list[str]
