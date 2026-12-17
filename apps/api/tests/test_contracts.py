"""US-147: the contracts of `contracts/` are valid and keep their published shape.

Every test here serves US-147 (contracts first) and NFR-PRT-03 (versioned published interfaces).
The OpenAPI file is validated with openapi-spec-validator (Apache-2.0); the JSON Schemas of item
definitions are checked against the draft 2020-12 meta-schema with jsonschema (MIT); the YAML
catalogues are parsed with a loader that refuses a duplicate key, which plain YAML loaders keep
silently as the last value.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Any

import jsonschema
import pytest
import yaml
from openapi_spec_validator import validate as validate_openapi

# ONTAIX_CONTRACTS_DIR points at another copy of the contracts, for example a branch's.
CONTRACTS = Path(
    os.environ.get("ONTAIX_CONTRACTS_DIR") or Path(__file__).resolve().parents[3] / "contracts"
)
YAML_CONTRACTS = ("openapi.yaml", "events.yaml", "mcp-tools.yaml", "a2a.yaml")
DEFINITION_SCHEMAS = ("ontology.v1.schema.json", "dataset.v1.schema.json")
HTTP_METHODS = ("get", "put", "post", "patch", "delete")
WAVES = {f"W{n}" for n in range(10)}
# The SHA-256 of the schema contract that migration 0001 executes. The baseline is frozen: every
# change of the database after it is an Alembic migration, and the target model of the coming
# waves lives in `contracts/schema-target.sql`. The digest is taken over LF line endings.
SCHEMA_SQL_SHA256 = "6d7daaabc37bc5ef83e484c14f8c61d0478d2e86951fdfdac0310c4eb7127094"
SECTION_9_TOOLS = {
    "search_concepts",
    "get_concept",
    "list_metrics",
    "get_metric",
    "check_rule",
    "ask",
    "propose_change",
    "propose_recommendation",
    "request_action",
    "get_approval",
    "get_events",
    "start_agent",
    "send_task",
}
A2A_OPERATIONS = {"SendMessage", "GetTask", "CancelTask"}


class _UniqueKeyLoader(yaml.SafeLoader):
    """A safe loader that refuses a mapping holding the same key twice."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        keys = set()
        for key_node, _value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in keys:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    f"found duplicate key {key!r}",
                    key_node.start_mark,
                )
            keys.add(key)
        return super().construct_mapping(node, deep=deep)


@pytest.mark.parametrize("name", YAML_CONTRACTS)
def test_yaml_contracts_parse_without_duplicate_keys(name: str) -> None:
    """US-147: each YAML contract parses, and no mapping holds the same key twice."""
    document = _load_yaml(name)

    assert isinstance(document, dict)


def test_openapi_contract_is_valid_openapi() -> None:
    """US-147: the OpenAPI contract is a valid OpenAPI 3.1 document."""
    document = _load_yaml("openapi.yaml")

    assert document["openapi"].startswith("3.1.")
    validate_openapi(document)


def test_every_path_carries_its_version() -> None:
    """US-147, NFR-PRT-03: every path starts with the version of its contract."""
    paths = _load_yaml("openapi.yaml")["paths"]

    unversioned = [path for path in paths if not re.match(r"^/v[1-9][0-9]*/", path)]

    assert unversioned == []


def test_operation_ids_are_unique() -> None:
    """US-147: one operation id names one operation."""
    seen: dict[str, str] = {}
    duplicates = []
    for path, method, operation in _operations(_load_yaml("openapi.yaml")):
        operation_id = operation.get("operationId")
        assert operation_id, f"{method.upper()} {path} has no operationId"
        if operation_id in seen:
            duplicates.append(operation_id)
        seen[operation_id] = path

    assert duplicates == []


def test_every_v2_operation_names_its_wave_and_a_known_permission() -> None:
    """US-147: a version 2 operation names the wave that builds it and a permission of the
    vocabulary the contract declares."""
    document = _load_yaml("openapi.yaml")
    vocabulary = document["x-ontaix-permissions"]
    problems = []
    for path, method, operation in _operations(document):
        if not path.startswith("/v2/"):
            continue
        if operation.get("x-wave") not in WAVES:
            problems.append(f"{method.upper()} {path}: x-wave")
        if operation.get("x-ontaix-permission") not in vocabulary:
            problems.append(f"{method.upper()} {path}: x-ontaix-permission")

    assert problems == []


def test_deprecated_operations_carry_an_end_date_six_months_out() -> None:
    """US-147, NFR-PRT-03: a deprecated operation names its replacement and an end date at least
    six months after it was deprecated, and its answers carry the Deprecation and Sunset
    headers."""
    problems = []
    for path, method, operation in _operations(_load_yaml("openapi.yaml")):
        if not operation.get("deprecated"):
            continue
        label = f"{method.upper()} {path}"
        since = date.fromisoformat(operation.get("x-deprecated-since", "1970-01-01"))
        sunset = date.fromisoformat(operation.get("x-sunset", "1970-01-01"))
        if _months_between(since, sunset) < 6:
            problems.append(f"{label}: end date")
        if not operation.get("x-replaced-by"):
            problems.append(f"{label}: replacement")
        for status, response in operation["responses"].items():
            if status.startswith("2") and not {"Deprecation", "Sunset"} <= set(
                response.get("headers", {})
            ):
                problems.append(f"{label} {status}: headers")

    assert problems == []


@pytest.mark.parametrize("name", DEFINITION_SCHEMAS)
def test_definition_schemas_are_valid_and_named_by_their_file(name: str) -> None:
    """US-147, FR-WSP-20: each definition schema is valid draft 2020-12, and its file name, its
    `$id`, its item type and its schema version agree."""
    schema = _load_json(f"definitions/{name}")
    item_type, version = re.fullmatch(r"([a-z_]+)\.v([0-9]+)\.schema\.json", name).groups()

    jsonschema.Draft202012Validator.check_schema(schema)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["$id"] == f"urn:ontaix:definition:{item_type}:v{version}"
    assert schema["properties"]["itemType"] == {"const": item_type}
    assert schema["properties"]["schemaVersion"] == {"const": int(version)}


@pytest.mark.parametrize("name", DEFINITION_SCHEMAS)
def test_definition_schemas_are_closed(name: str) -> None:
    """US-147, FR-WSP-20: every object of a definition refuses a property it does not name, so
    no row, credential or organization identifier can travel in one unseen."""
    schema = _load_json(f"definitions/{name}")

    open_objects = [where for where, node in _subschemas(schema) if _is_open_object(node)]

    assert open_objects == []


def test_export_file_schema_is_valid() -> None:
    """US-147, FR-WSP-21: the schema of the export file is valid draft 2020-12."""
    schema = _load_json("definitions/export.v1.schema.json")

    jsonschema.Draft202012Validator.check_schema(schema)
    assert schema["$id"] == "urn:ontaix:definition:export:v1"


def test_ontology_definition_accepts_a_model_and_refuses_an_organization_identifier() -> None:
    """US-147, FR-WSP-20: a definition with a domain product, a concept, a reference, a
    relationship and a binding is valid; the same document with an organization identifier is
    refused."""
    validator = jsonschema.Draft202012Validator(_load_json("definitions/ontology.v1.schema.json"))
    document = _ontology_document()

    assert list(validator.iter_errors(document)) == []
    assert not validator.is_valid({**document, "organizationId": "4f7d9b9e"})


def test_dataset_definition_accepts_tables_and_refuses_a_credential() -> None:
    """US-147, FR-WSP-20: a dataset definition with tables and columns is valid; a password next
    to them is refused."""
    validator = jsonschema.Draft202012Validator(_load_json("definitions/dataset.v1.schema.json"))
    document = {
        "itemType": "dataset",
        "schemaVersion": 1,
        "name": "Purchasing",
        "mode": "live",
        "tables": [
            {
                "schema": "erp",
                "name": "purchase_order",
                "kind": "table",
                "columns": [{"name": "po_number", "sourceType": "varchar(20)"}],
            }
        ],
    }

    assert list(validator.iter_errors(document)) == []
    assert not validator.is_valid({**document, "password": "x"})


def test_events_catalogue_has_the_asyncapi_shape() -> None:
    """US-147: the event catalogue is AsyncAPI 3.0, and every operation and channel names a
    message that exists."""
    document = _load_yaml("events.yaml")
    messages = document["components"]["messages"]
    channels = document["channels"]

    assert document["asyncapi"] == "3.0.0"
    missing = []
    for name, channel in channels.items():
        for message in channel.get("messages", {}).values():
            if _ref_name(message, "#/components/messages/") not in messages:
                missing.append(name)
    for name, operation in document["operations"].items():
        if _ref_name(operation["channel"], "#/channels/") not in channels:
            missing.append(name)

    assert missing == []


def test_v2_events_name_their_wave() -> None:
    """US-147: every event channel added for version 2 names the wave that emits it."""
    channels = _load_yaml("events.yaml")["channels"]

    unnamed = [
        name
        for name, channel in channels.items()
        if channel.get("x-ontaix-since") == "v2" and channel.get("x-wave") not in WAVES
    ]

    assert unnamed == []


def test_mcp_tool_catalogue_has_the_tools_of_the_gateway() -> None:
    """US-147, FR-GTW-01: the MCP tool catalogue lists the tools of architecture section 9, each
    with a valid input schema and the wave that builds it."""
    document = _load_yaml("mcp-tools.yaml")
    tools = document["tools"]
    names = [tool["name"] for tool in tools]

    assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", document["version"])
    assert len(names) == len(set(names))
    assert SECTION_9_TOOLS <= set(names)
    for tool in tools:
        assert tool["description"].strip(), tool["name"]
        assert tool["x-wave"] in WAVES, tool["name"]
        jsonschema.Draft202012Validator.check_schema(tool["inputSchema"])
        assert tool["inputSchema"]["type"] == "object", tool["name"]


def test_a2a_contract_names_operations_wire_formats_cards_and_task_states() -> None:
    """US-147, FR-GTW-10: the A2A contract names the three operations served, the two wire
    formats, the two shapes of the agent card and a run state for every task state."""
    document = _load_yaml("a2a.yaml")

    assert {operation["name"] for operation in document["operations"]} == A2A_OPERATIONS
    assert {wire["name"] for wire in document["wireFormats"]} == {"current", "earlier"}
    assert set(document["agentCard"]["shapes"]) == {"withoutToken", "withToken"}
    for state in document["taskStates"]:
        assert state["runStatus"], state["name"]


def test_schema_baseline_is_frozen() -> None:
    """US-147: `contracts/schema.sql`, which migration 0001 executes, does not change; the
    database changes only through migrations."""
    # Line endings are normalised to the LF the repository stores.
    content = (CONTRACTS / "schema.sql").read_bytes().replace(b"\r\n", b"\n")

    digest = hashlib.sha256(content).hexdigest()

    assert digest == SCHEMA_SQL_SHA256


def test_target_schema_tables_carry_the_tenant_and_row_level_security() -> None:
    """US-147, NFR-SEC-01: every table of the target data model carries `tenant_id` and has
    row-level security enabled."""
    sql = (CONTRACTS / "schema-target.sql").read_text(encoding="utf-8")
    tables = re.findall(r"^CREATE TABLE ([a-z_]+) \((.*?)^\);", sql, flags=re.M | re.S)

    assert tables
    for name, body in tables:
        assert re.search(r"^\s+tenant_id\s+uuid NOT NULL", body, flags=re.M), name
        assert f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY;" in sql, name


def _load_yaml(name: str) -> Any:
    with (CONTRACTS / name).open(encoding="utf-8") as handle:
        return yaml.load(handle, Loader=_UniqueKeyLoader)


def _load_json(name: str) -> Any:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def _operations(document: dict[str, Any]):
    for path, item in document["paths"].items():
        for method in HTTP_METHODS:
            if method in item:
                yield path, method, item[method]


def _months_between(start: date, end: date) -> int:
    months = (end.year - start.year) * 12 + end.month - start.month
    return months if end.day >= start.day else months - 1


def _ref_name(node: dict[str, str], prefix: str) -> str:
    ref = node["$ref"]
    assert ref.startswith(prefix), ref
    return ref[len(prefix) :]


def _subschemas(node: Any, where: str = "#"):
    if isinstance(node, dict):
        yield where, node
        for key, value in node.items():
            yield from _subschemas(value, f"{where}/{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _subschemas(value, f"{where}/{index}")


def _is_open_object(node: dict[str, Any]) -> bool:
    return node.get("type") == "object" and node.get("additionalProperties") is not False


def _ontology_document() -> dict[str, Any]:
    return {
        "itemType": "ontology",
        "schemaVersion": 1,
        "name": "Operations",
        "description": "How purchasing and delivery work.",
        "domainProducts": [{"key": "procure-to-pay", "name": "Procure to pay", "colour": "link"}],
        "concepts": [
            {
                "key": "purchase-order",
                "label": "Purchase order",
                "aliases": ["PO"],
                "definition": "A request to a supplier to deliver goods at an agreed price.",
                "domainProduct": "procure-to-pay",
                "parent": None,
                "properties": [
                    {"key": "number", "label": "Number", "dataType": "identifier"},
                    {"key": "amount", "label": "Amount", "dataType": "decimal"},
                ],
            }
        ],
        "conceptReferences": [
            {
                "key": "supplier",
                "homeOntology": "Suppliers",
                "homeConcept": "supplier",
                "domainProduct": "procure-to-pay",
            }
        ],
        "relationships": [
            {
                "key": "ordered-from",
                "type": "named",
                "name": "is ordered from",
                "from": "purchase-order",
                "to": "supplier",
            }
        ],
        "bindings": [
            {
                "kind": "concept",
                "concept": "purchase-order",
                "table": {"dataset": "Purchasing", "schema": "erp", "table": "purchase_order"},
                "keyColumns": ["po_number"],
                "labelProperty": "number",
            },
            {
                "kind": "property",
                "concept": "purchase-order",
                "property": "amount",
                "column": "total_amount",
            },
        ],
    }
