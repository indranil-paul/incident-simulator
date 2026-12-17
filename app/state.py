"""In-memory simulator state. Persistence can be added in a later phase."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from .scenarios import SCENARIOS


class SimulatorState:
    def __init__(self) -> None:
        self.active_scenarios: dict[str, dict[str, Any]] = {}
        self.order_counter = 0

    @staticmethod
    def now() -> datetime:
        return datetime.now(timezone.utc)

    def _remove_expired(self) -> None:
        now = self.now()
        expired = [
            scenario_id
            for scenario_id, item in self.active_scenarios.items()
            if item["expires_at"] is not None and item["expires_at"] <= now
        ]
        for scenario_id in expired:
            self.active_scenarios.pop(scenario_id, None)

    def active(self) -> list[dict[str, Any]]:
        self._remove_expired()
        return list(self.active_scenarios.values())

    def inject(self, scenario_id: str, duration_seconds: int | None = None) -> dict[str, Any]:
        definition = SCENARIOS[scenario_id]
        now = self.now()
        expires_at = (
            now + timedelta(seconds=duration_seconds)
            if duration_seconds is not None
            else None
        )
        active_item = {
            "activation_id": str(uuid4()),
            "scenario_id": scenario_id,
            "name": definition["name"],
            "severity": definition["severity"],
            "target_services": definition["target_services"],
            "effects": definition["effects"],
            "activated_at": now,
            "expires_at": expires_at,
        }
        self.active_scenarios[scenario_id] = active_item
        return active_item

    def reset(self, scenario_id: str) -> bool:
        self._remove_expired()
        return self.active_scenarios.pop(scenario_id, None) is not None

    def reset_all(self) -> int:
        self._remove_expired()
        count = len(self.active_scenarios)
        self.active_scenarios.clear()
        return count

    def next_order_id(self) -> str:
        self.order_counter += 1
        return f"ORD-{self.order_counter:06d}"

    def combined_effects(self) -> dict[str, Any]:
        effects: dict[str, Any] = {}
        for active_item in self.active():
            for key, value in active_item["effects"].items():
                if isinstance(value, bool):
                    effects[key] = effects.get(key, False) or value
                elif isinstance(value, (int, float)):
                    effects[key] = max(effects.get(key, value), value)
                else:
                    effects[key] = value
        return effects


simulator_state = SimulatorState()
