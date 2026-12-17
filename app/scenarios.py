"""Catalog of deterministic failure scenarios for the simulated environment."""

from typing import Any

SCENARIOS: dict[str, dict[str, Any]] = {
    "payment_latency_spike": {
        "name": "Payment service latency spike",
        "description": "Payment requests become unusually slow.",
        "severity": "warning",
        "target_services": ["payment-service"],
        "effects": {"payment_latency_ms": 2200},
    },
    "payment_error_burst": {
        "name": "Payment service error burst",
        "description": "Payment requests start failing with upstream errors.",
        "severity": "critical",
        "target_services": ["payment-service"],
        "effects": {"payment_error": True},
    },
    "inventory_service_down": {
        "name": "Inventory service unavailable",
        "description": "The inventory dependency is unavailable to callers.",
        "severity": "critical",
        "target_services": ["inventory-service"],
        "effects": {"inventory_down": True},
    },
    "database_pool_exhaustion": {
        "name": "Database connection pool exhaustion",
        "description": "The application cannot obtain database connections in time.",
        "severity": "critical",
        "target_services": ["postgresql", "order-service", "payment-service"],
        "effects": {"database_pool_utilization_pct": 98, "database_unavailable": True},
    },
    "rabbitmq_backlog": {
        "name": "Message queue backlog",
        "description": "Queued background work is accumulating faster than it is processed.",
        "severity": "warning",
        "target_services": ["rabbitmq"],
        "effects": {"queue_depth": 12500, "queue_oldest_message_age_seconds": 95},
    },
    "order_service_cpu_saturation": {
        "name": "Order service CPU saturation",
        "description": "The order service is operating under sustained CPU pressure.",
        "severity": "warning",
        "target_services": ["order-service"],
        "effects": {"cpu_utilization_pct": 96},
    },
    "payment_memory_leak": {
        "name": "Payment service memory pressure",
        "description": "The payment service memory utilization is close to its limit.",
        "severity": "warning",
        "target_services": ["payment-service"],
        "effects": {"memory_utilization_pct": 94},
    },
    "deployment_regression": {
        "name": "Deployment-related regression",
        "description": "A recent payment-service release introduces latency and errors.",
        "severity": "critical",
        "target_services": ["payment-service"],
        "effects": {
            "payment_latency_ms": 1400,
            "payment_error": True,
            "deployment_regression": True,
        },
    },
    "network_timeout": {
        "name": "Inventory network timeout",
        "description": "Calls from order-service to inventory-service time out.",
        "severity": "critical",
        "target_services": ["order-service", "inventory-service"],
        "effects": {"inventory_latency_ms": 3000, "inventory_timeout": True},
    },
    "cascading_payment_failure": {
        "name": "Cascading payment failure",
        "description": "Payment degradation causes order processing to fail and queue depth to rise.",
        "severity": "critical",
        "target_services": ["payment-service", "order-service", "rabbitmq"],
        "effects": {
            "payment_latency_ms": 1800,
            "payment_error": True,
            "queue_depth": 8500,
            "queue_oldest_message_age_seconds": 70,
        },
    },
}


def get_scenario_catalog() -> list[dict[str, Any]]:
    """Return a safe, serializable view of the available scenarios."""
    return [
        {
            "scenario_id": scenario_id,
            "name": definition["name"],
            "description": definition["description"],
            "severity": definition["severity"],
            "target_services": definition["target_services"],
        }
        for scenario_id, definition in SCENARIOS.items()
    ]
