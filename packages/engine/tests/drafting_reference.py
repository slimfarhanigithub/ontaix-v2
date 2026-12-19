"""Small synthetic reference shared by both offline drafting commands."""

from typing import Any


def reference_data() -> dict[str, Any]:
    return {
        "generator": {"data_sha256": "a" * 64},
        "states": {
            "purchase_order": {"states": [{"state": "Confirmed", "records": 7}]},
            "inbound_delivery": {"states": [{"state": "Arrived", "records": 3}]},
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
