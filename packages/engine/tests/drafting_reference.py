"""Small synthetic reference shared by both offline drafting commands."""

from typing import Any


def reference_data() -> dict[str, Any]:
    return {
        "generator": {"data_sha256": "a" * 64},
        "reference_model": {
            "concepts": [
                {
                    "source": "erp",
                    "table": "purchasing.orders",
                    "concept": "Order",
                    "key": ["order_id"],
                    "properties": [{"property": "State", "column": "state"}],
                },
                {
                    "source": "erp",
                    "table": "logistics.deliveries",
                    "concept": "Delivery",
                    "key": ["delivery_id"],
                    "properties": [{"property": "State", "column": "state"}],
                },
            ],
            "relationships": [
                {
                    "relationship": "Delivery of order",
                    "column": "logistics.deliveries.order_id",
                    "refers_to": "purchasing.orders.order_id",
                }
            ],
        },
        "states": {
            "purchase_order": {
                "concept": "Order",
                "source_property": "purchasing.orders.state",
                "states": [{"state": "Confirmed", "records": 7, "value": "C"}],
            },
            "inbound_delivery": {
                "concept": "Delivery",
                "source_property": "logistics.deliveries.state",
                "states": [{"state": "Arrived", "records": 3, "value": "A"}],
            },
        },
        "rules": [
            {"id": key, "as_of": {"matches": count}}
            for count, key in enumerate(("R01", "R07", "R08", "R09", "R11", "R12"))
        ],
        "metrics": [
            {
                "id": key,
                "values": [{"month": "2026-10", "plant": plant, "value": "3"} for plant in (None, "P300")],
            }
            for key in ("M01", "M03", "M04", "M08")
        ],
        "gaps": [{"concept": name, "why": "absent"} for name in ("Payment", "Penalty claim")],
    }
