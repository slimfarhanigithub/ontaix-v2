"""Check an answer of the API against the schema `contracts/openapi.yaml` gives it.

The schema is the one of the operation and status the answer came from, read as wave 0 serves
it: a property marked with a later `x-wave` is left out of the answer even where the schema
lists it as required, so it is dropped from `required` and may not appear at all.
"""

from __future__ import annotations

import copy
from functools import cache
from typing import Any

import httpx
import jsonschema
import yaml

from tests.test_contracts import CONTRACTS

SERVED_WAVES = frozenset({"W0"})
MEDIA_TYPES = ("application/json", "application/problem+json")


def assert_answer(method: str, path: str, response: httpx.Response) -> Any:
    """The body of the answer, once it is checked against the contract's schema for `method`
    on the contract path `path` (for example `/v2/upgrade-report`) and the answer's status."""
    schema = _answer_schema(method.lower(), path, response.status_code)
    body = response.json()
    jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(
        body
    )
    return body


@cache
def _answer_schema(method: str, path: str, status: int) -> dict[str, Any]:
    spec = _served_spec()
    responses = spec["paths"][path][method]["responses"]
    assert str(status) in responses, f"{method.upper()} {path} does not answer {status}"
    answer = responses[str(status)]
    if "$ref" in answer:
        answer = spec["components"]["responses"][answer["$ref"].rsplit("/", 1)[1]]
    content = answer["content"]
    media = next(m for m in MEDIA_TYPES if m in content)
    return {**content[media]["schema"], "components": spec["components"]}


@cache
def _served_spec() -> dict[str, Any]:
    spec = yaml.safe_load((CONTRACTS / "openapi.yaml").read_text(encoding="utf-8"))
    served = copy.deepcopy(spec)
    _leave_out_later_properties(served)
    return served


def _leave_out_later_properties(node: Any) -> None:
    if isinstance(node, list):
        for child in node:
            _leave_out_later_properties(child)
        return
    if not isinstance(node, dict):
        return
    properties = node.get("properties")
    if isinstance(properties, dict):
        later = [
            name
            for name, prop in properties.items()
            if isinstance(prop, dict) and prop.get("x-wave", "W0") not in SERVED_WAVES
        ]
        for name in later:
            properties[name] = False
        if later and isinstance(node.get("required"), list):
            node["required"] = [r for r in node["required"] if r not in later]
    for child in node.values():
        _leave_out_later_properties(child)
