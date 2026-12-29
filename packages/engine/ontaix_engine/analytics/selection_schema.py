"""An optional provider-neutral output schema restricted to approved logical names."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from ontaix_engine.analytics.business_query import Checked, Key, unique


class _Catalog(Checked):
    metrics: list[Key] = Field(min_length=1, max_length=128)
    dimensions: dict[Key, Literal["member", "date"]] = Field(max_length=128)


def _closed(**properties) -> dict:
    result: dict = dict(type="object", properties=properties, additionalProperties=False)
    if properties:
        result["required"] = list(properties)
    return result


def selection_schema(catalog: dict) -> dict:
    """Restrict the syntax of one draft. Always validate against the current release afterwards."""
    c = _Catalog.model_validate(catalog)
    unique([*c.metrics, *c.dimensions])
    members = [key for key, kind in c.dimensions.items() if kind == "member"]
    dates = [key for key, kind in c.dimensions.items() if kind == "date"]
    properties: dict = {"metric": {"enum": c.metrics}}
    if c.dimensions:
        properties["group_by"] = {"type": "array", "items": {"enum": list(c.dimensions)}, "maxItems": 4}
    if members:
        codes = dict(
            type="array",
            items=dict(type="string", pattern="^[A-Z0-9][A-Z0-9_-]{0,63}$"),
            minItems=1,
            maxItems=64,
        )
        properties["filters"] = {
            "type": "array",
            "items": _closed(key={"enum": members}, members=codes),
            "maxItems": 8,
        }
    if dates:
        day = dict(type="string", pattern="^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
        properties["period"] = {"oneOf": [_closed(key={"enum": dates}, start=day, end=day), {"type": "null"}]}
    if c.dimensions:
        properties["top"] = {"oneOf": [dict(type="integer", minimum=1, maximum=500), {"type": "null"}]}
    return {"oneOf": [_closed(), _closed(**properties)]}
