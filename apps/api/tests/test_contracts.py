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
import threading
import time
import uuid
from collections.abc import Iterator
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

import jsonschema
import psycopg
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
MUTATIONS = ("post", "put", "patch", "delete")
IDEMPOTENCY_KEY = {"$ref": "#/components/parameters/IdempotencyKey"}
# Schemas whose value is a secret or opens a session; an answer that holds one is never replayed.
SECRET_SCHEMAS = {"Session", "TwoStepEnrolment", "RecoveryCodes", "ScimToken", "AgentCredentials"}
# Read paths named by the security review of the contracts: each is built with the caller's rights.
CALLER_SCOPED_READS = {
    ("get", "/v2/items/{itemId}/definition"),
    ("get", "/v2/items/{itemId}/definition/versions"),
    ("get", "/v2/items/{itemId}/definition/versions/{version}"),
    ("get", "/v2/items/{itemId}/export"),
    ("get", "/v2/domain-products/{domainProductId}/export"),
    ("get", "/v2/search"),
    ("get", "/v2/domain-products/{domainProductId}/history"),
    ("get", "/v2/domain-products/{domainProductId}/versions/compare"),
    ("get", "/v2/releases/compare"),
    ("get", "/v2/domain-products/{domainProductId}/changes-since-live"),
    ("get", "/v2/lineage"),
    ("get", "/v2/ontologies/{ontologyId}/bindings"),
    ("get", "/v2/discovery-runs/{runId}/candidates"),
    ("get", "/v2/ontologies/{ontologyId}/owl"),
    ("get", "/v1/scene"),
    ("get", "/v1/concepts/{conceptId}/attributes"),
    ("get", "/v1/export"),
}
V2_OWNED_SETTINGS = {
    "twoApprovers",
    "everyoneTeaches",
    "crossCompany",
    "agentAccess",
    "egressAllowlist",
}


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


# proves: US-147/C1 NFR-PRT-03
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


def test_answers_holding_a_secret_are_never_replayed() -> None:
    """US-147, NFR-REL-03: an operation whose answer holds a secret or a session keeps no answer
    for its idempotency key; every other keyed operation replays its answer."""
    document = _load_yaml("openapi.yaml")
    schemas = document["components"]["schemas"]
    problems = [name for name in SECRET_SCHEMAS if not schemas[name].get("x-ontaix-secret")]
    for path, method, operation in _operations(document):
        if IDEMPOTENCY_KEY not in operation.get("parameters", []):
            continue
        answers = [r for code, r in operation["responses"].items() if str(code).startswith("2")]
        secret = _reaches_secret(document, answers, set())
        mode = operation.get("x-idempotency")
        if secret and mode != "no-replay":
            problems.append(f"{method.upper()} {path} replays a secret")
        if not secret and mode != "replay":
            problems.append(f"{method.upper()} {path}: x-idempotency {mode}")
        if mode == "no-replay" and operation["responses"].get("409") != {
            "$ref": "#/components/responses/ConflictNoReplay"
        }:
            problems.append(f"{method.upper()} {path}: 409")

    assert problems == []


def test_every_v2_change_takes_an_idempotency_key_except_sign_in() -> None:
    """US-147, NFR-REL-03: every version 2 change takes `Idempotency-Key`; the operations under
    `/v2/auth/` and those that need no sign-in take none."""
    problems = []
    for path, method, operation in _operations(_load_yaml("openapi.yaml")):
        if not path.startswith("/v2/") or method not in MUTATIONS:
            continue
        keyed = IDEMPOTENCY_KEY in operation.get("parameters", [])
        signed_out = path.startswith("/v2/auth/") or operation.get("security") == []
        if keyed == signed_out:
            problems.append(f"{method.upper()} {path}")

    assert problems == []


def test_every_answer_is_built_with_the_callers_rights() -> None:
    """US-147, FR-DAT-21: the contract states that a property restricted for the caller is absent
    from every answer and that a stored result is served only for its scope fingerprint, and every
    read path carries that rule, the named exports and the carried version 1 reads included."""
    document = _load_yaml("openapi.yaml")
    description = document["info"]["description"]
    problems = []
    for path, method, operation in _operations(document):
        answers = [r for code, r in operation["responses"].items() if str(code).startswith("2")]
        has_body = any("content" in r or "$ref" in r for r in answers)
        named = (method, path) in CALLER_SCOPED_READS
        if (named or (path.startswith("/v2/") and has_body)) and operation.get(
            "x-ontaix-read-scope"
        ) != "caller":
            problems.append(f"{method.upper()} {path}")
    missing = {pair for pair in CALLER_SCOPED_READS if pair[1] not in document["paths"]}
    concept_changed = _load_yaml("events.yaml")["components"]["messages"]["ConceptChanged"]

    assert "restricted for the caller is absent" in description
    assert "scope fingerprint" in description
    assert missing == set()
    assert problems == []
    assert concept_changed.get("x-ontaix-read-scope") == "caller"


@pytest.mark.parametrize("action", ["approve-all", "reject-all"])
def test_bulk_decisions_accept_an_optional_reviewed_queue(action: str) -> None:
    """US-022, US-147. Both v1 commands accept a complete review or the original empty body."""
    document = _load_yaml("openapi.yaml")
    operation = document["paths"][f"/v1/proposals/{action}"]["post"]
    body = operation["requestBody"]
    assert body.get("required", False) is False
    schema = body["content"]["application/json"]["schema"]
    validator = jsonschema.Draft202012Validator(
        {**schema, "components": document["components"]},
        format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER,
    )
    row = {
        "id": str(uuid.uuid4()),
        "revision": 0,
        "state": "pending",
        "canDecide": True,
        "ready": False,
    }
    queue = [{**row, "id": str(uuid.uuid4())} for _ in range(40)]
    queue.append({**row, "state": "half_approved", "revision": 1, "canDecide": False})
    assert validator.is_valid({"reviewed": queue})
    assert validator.is_valid({"reviewed": []})
    assert not validator.is_valid({})
    assert not validator.is_valid({"reviewed": [row, row]})
    for key in row:
        assert not validator.is_valid({"reviewed": [{k: v for k, v in row.items() if k != key}]})
    for change in ({"state": "approved"}, {"revision": -1}, {"id": "invalid"}, {"title": "x"}):
        assert not validator.is_valid({"reviewed": [{**row, **change}]})

    responses = operation["responses"]
    assert responses["409"] == {"$ref": "#/components/responses/Conflict"}
    assert responses["422"] == {"$ref": "#/components/responses/UnprocessableEntity"}
    codes = document["components"]["schemas"]["Problem"]["properties"]["code"]["enum"]
    assert "proposal_queue_changed" in codes


def test_candidate_evidence_holds_no_text_from_the_data() -> None:
    """US-147, FR-DAT-21, NFR-PRV-01: the evidence of a discovery candidate is structured, so no
    value of a client row can travel in it."""
    schemas = _load_yaml("openapi.yaml")["components"]["schemas"]
    evidence = schemas["CandidateEvidence"]
    candidate_items = schemas["BindingCandidate"]["properties"]["evidence"]["items"]
    free_text = [
        where
        for where, node in _subschemas(evidence)
        if node.get("type") == "string" and "enum" not in node
    ]

    assert candidate_items == {"$ref": "#/components/schemas/CandidateEvidence"}
    assert evidence["additionalProperties"] is False
    assert evidence["properties"]["measure"]["additionalProperties"] is False
    assert free_text == []


def test_a_new_data_source_address_needs_new_credentials() -> None:
    """US-147, FR-DAT-01: a change of where a data source is carries new credentials, so a stored
    credential never reaches another address."""
    update = _load_yaml("openapi.yaml")["components"]["schemas"]["DataSourceUpdate"]

    assert update["dependentRequired"] == {
        field: ["credentials"] for field in ("type", "host", "port", "database", "location")
    }


def test_single_sign_on_admits_only_verified_domains() -> None:
    """US-147, FR-ACC-02: email domains are verified by DNS before discovery finds them, and a
    sign-in binds to issuer and subject, never to an email address of another organization."""
    document = _load_yaml("openapi.yaml")
    schemas = document["components"]["schemas"]
    domain = schemas["EmailDomain"]
    callback = document["paths"]["/v2/auth/sso/callback"]["get"]["description"]
    discovery = document["paths"]["/v2/auth/sso/discovery"]["post"]["description"]
    verification = "/v2/identity-providers/{id}/email-domains/{domain}/verification"

    assert schemas["IdentityProvider"]["properties"]["emailDomains"]["items"] == {
        "$ref": "#/components/schemas/EmailDomain"
    }
    assert domain["properties"]["status"]["enum"] == ["pending", "verified"]
    assert verification in document["paths"]
    assert "public_mail_domain" in schemas["Problem"]["properties"]["code"]["enum"]
    assert "verified domain" in discovery and "pending domain is never returned" in discovery
    assert "issuer and the subject" in callback and "`email_verified` is true" in callback


def test_release_approvals_follow_the_four_eyes_policy() -> None:
    """US-147, FR-MOD-04, FR-REL-05: approving a release names the refusals of the four-eyes
    policy, which the target schema enforces with a trigger."""
    approve = _load_yaml("openapi.yaml")["paths"]["/v2/releases/{releaseId}/approvals"]["post"]
    sql = (CONTRACTS / "schema-target.sql").read_text(encoding="utf-8")

    assert {"same_approver", "own_release"} <= set(approve["x-ontaix-refusals"])
    assert (
        "CREATE TRIGGER release_approval_four_eyes BEFORE INSERT OR UPDATE ON release_approval"
        in sql
    )


def test_settings_that_version_2_owns_are_locked_in_version_1() -> None:
    """US-147, NFR-PRT-03: the deprecated version 1 settings cannot change what version 2 governs
    under its own permissions."""
    paths = _load_yaml("openapi.yaml")["paths"]
    settings = paths["/v1/settings"]["patch"]
    cross_company = paths["/v1/settings/cross-company/disable"]["post"]

    assert V2_OWNED_SETTINGS <= set(settings["x-ontaix-locked-keys"])
    assert settings["x-locked-from"] == "W1"
    assert cross_company["x-locked-from"] == "W1"


def test_target_schema_policies_are_the_tenant_policy() -> None:
    """US-147, NFR-SEC-01: each table of the target data model has exactly the tenant policy for
    the application role and the platform policy, and no other."""
    sql = (CONTRACTS / "schema-target.sql").read_text(encoding="utf-8")
    tables = re.findall(r"^CREATE TABLE ([a-z_]+) \(", sql, flags=re.M)
    policies = re.findall(r"^CREATE POLICY (\w+) ON (\w+) (.*);$", sql, flags=re.M)
    tenant = (
        "TO ontaix_app USING (tenant_id = current_tenant_id()) "
        "WITH CHECK (tenant_id = current_tenant_id())"
    )
    platform = "TO ontaix_platform USING (true) WITH CHECK (true)"

    for table in tables:
        mine = {(name, rule) for name, on, rule in policies if on == table}
        assert mine == {("tenant_isolation", tenant), ("platform_access", platform)}, table


@pytest.fixture(scope="module")
def target_database(database_url: str) -> Iterator[str]:
    """A scratch database holding the baseline, the rename of `company` and the target model."""
    name = f"contracts_target_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(database_url, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    conninfo = psycopg.conninfo.make_conninfo(database_url, dbname=name)
    try:
        with psycopg.connect(conninfo) as db:
            db.execute(_baseline_ddl())
            db.execute("ALTER TABLE ontaix.company RENAME TO ontology")
            db.execute((CONTRACTS / "schema-target.sql").read_text(encoding="utf-8"))
        yield conninfo
    finally:
        with psycopg.connect(database_url, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


def test_target_schema_loads_and_enforces_its_rules(target_database: str) -> None:
    """US-147, FR-MOD-04, FR-DAT-21: the target data model loads on the baseline with `company`
    renamed, the four-eyes rule of release approvals refuses the same person and the author, and
    candidate evidence refuses free text."""
    author, owner, governor = (uuid.uuid4() for _ in range(3))
    cases = [
        ("all", author, author, None, "own_release"),
        ("all", author, owner, owner, "same_approver"),
        ("all", author, owner, governor, None),
        ("sensitive", author, author, None, None),
        ("sensitive", author, owner, owner, "same_approver"),
        ("off", author, owner, owner, None),
    ]
    structured = json.dumps([{"kind": "fill_rate", "measure": {"unit": "ratio", "value": 0.9}}])
    with_text = json.dumps([{"kind": "fill_rate", "detail": "ACME Ltd"}])
    check = "SELECT ontaix.evidence_is_structured(%s::jsonb)"
    with psycopg.connect(target_database) as db:
        for policy, created_by, approver, other, refusal in cases:
            found = db.execute(
                "SELECT ontaix.release_approval_refusal(%s, %s, %s, %s)",
                (policy, created_by, approver, other),
            ).fetchone()[0]
            assert found == refusal, (policy, approver == created_by, approver == other)
        triggers = db.execute(
            "SELECT count(*) FROM pg_trigger WHERE tgname = 'release_approval_four_eyes'"
        ).fetchone()[0]

        assert db.execute(check, (structured,)).fetchone()[0] is True
        assert db.execute(check, (with_text,)).fetchone()[0] is False
        assert triggers == 1


def test_one_person_cannot_give_both_release_approvals_in_parallel(target_database: str) -> None:
    """US-147, FR-MOD-04, FR-REL-05: when one person sends the Owner and the Governor approval of
    a release at the same moment, the second waits for the first and is refused with
    `same_approver`; exactly one approval is stored."""
    tenant_id, release_id, user_id = _release_with_one_approver(target_database)
    insert = (
        "INSERT INTO ontaix.release_approval (tenant_id, release_id, role, user_id)"
        " VALUES (%s, %s, %s, %s)"
    )
    with psycopg.connect(target_database) as first, psycopg.connect(target_database) as second:
        first.execute(insert, (tenant_id, release_id, "owner", user_id))
        waiting_pid = second.info.backend_pid
        outcome: dict[str, BaseException | None] = {}

        def give_the_second_approval() -> None:
            try:
                second.execute(insert, (tenant_id, release_id, "governor", user_id))
                second.commit()
                outcome["error"] = None
            except psycopg.Error as error:
                second.rollback()
                outcome["error"] = error

        thread = threading.Thread(target=give_the_second_approval)
        thread.start()
        waited = _waits_for_a_lock(target_database, waiting_pid)
        first.commit()
        thread.join(timeout=30)

    with psycopg.connect(target_database) as db:
        stored = db.execute(
            "SELECT role FROM ontaix.release_approval WHERE release_id = %s", (release_id,)
        ).fetchall()

    assert waited, "the second approval did not wait for the first"
    assert isinstance(outcome.get("error"), psycopg.errors.CheckViolation)
    assert "same_approver" in str(outcome["error"])
    assert stored == [("owner",)]


def _release_with_one_approver(conninfo: str) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    """An organization with one person, one workspace, one ontology, one domain product and one
    release in Test sent by someone else, under the default four-eyes policy."""
    tenant_id, author_id, user_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    admins, builders, ontology_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    workspace_id, domain_product_id, release_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    slug = f"t-{tenant_id.hex[:12]}"
    with psycopg.connect(conninfo) as db:
        db.execute(
            "INSERT INTO ontaix.tenant (id, slug, name) VALUES (%s, %s, %s)",
            (tenant_id, slug, "Test organization"),
        )
        db.execute(
            "INSERT INTO ontaix.tenant_domain (tenant_id, key, name, default_color, position)"
            " VALUES (%s, 'supply', 'Supply', '#0e7490', 0)",
            (tenant_id,),
        )
        for person in (author_id, user_id):
            db.execute(
                "INSERT INTO ontaix.app_user (id, tenant_id, issuer, subject, email, name)"
                " VALUES (%s, %s, 'local', %s, %s, 'Person')",
                (person, tenant_id, str(person), f"{person.hex}@example.test"),
            )
        for group in (admins, builders):
            db.execute(
                "INSERT INTO ontaix.user_group (id, tenant_id, name) VALUES (%s, %s, %s)",
                (group, tenant_id, f"group {group.hex[:6]}"),
            )
        db.execute(
            "INSERT INTO ontaix.workspace"
            " (id, tenant_id, name, administrators_group_id, builders_group_id, created_by)"
            " VALUES (%s, %s, 'Operations', %s, %s, %s)",
            (workspace_id, tenant_id, admins, builders, author_id),
        )
        db.execute(
            "INSERT INTO ontaix.item"
            " (id, tenant_id, workspace_id, type, name, status, created_by, updated_by)"
            " VALUES (%s, %s, %s, 'ontology', 'Operations', 'draft', %s, %s)",
            (ontology_id, tenant_id, workspace_id, author_id, author_id),
        )
        db.execute(
            "INSERT INTO ontaix.ontology (id, tenant_id, key, position)"
            " VALUES (%s, %s, 'operations', 0)",
            (ontology_id, tenant_id),
        )
        db.execute(
            "INSERT INTO ontaix.domain_product (id, tenant_id, company_id, template_key)"
            " VALUES (%s, %s, %s, 'supply')",
            (domain_product_id, tenant_id, ontology_id),
        )
        db.execute(
            "INSERT INTO ontaix.release (id, tenant_id, ontology_id, domain_product_id, number,"
            " draft_version, snapshot_hash, notes, created_by)"
            " VALUES (%s, %s, %s, %s, 1, 1, %s, '{}'::jsonb, %s)",
            (release_id, tenant_id, ontology_id, domain_product_id, bytes(32), author_id),
        )
    return tenant_id, release_id, user_id


def _waits_for_a_lock(conninfo: str, pid: int) -> bool:
    """True once the backend `pid` waits for a lock, within ten seconds."""
    with psycopg.connect(conninfo, autocommit=True) as watcher:
        for _ in range(100):
            row = watcher.execute(
                "SELECT wait_event_type FROM pg_stat_activity WHERE pid = %s", (pid,)
            ).fetchone()
            if row and row[0] == "Lock":
                return True
            time.sleep(0.1)
    return False


def _baseline_ddl() -> str:
    """The baseline as migration 0001 runs it: without its own BEGIN and COMMIT."""
    text = (CONTRACTS / "schema.sql").read_text(encoding="utf-8")
    return "\n".join(line for line in text.split("\n") if line.strip() not in {"BEGIN;", "COMMIT;"})


def _reaches_secret(document: dict[str, Any], node: Any, seen: set[str]) -> bool:
    if isinstance(node, dict):
        if node.get("x-ontaix-secret"):
            return True
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/components/"):
            if ref in seen:
                return False
            seen.add(ref)
            section, name = ref.split("/")[2:4]
            return _reaches_secret(document, document["components"][section][name], seen)
        return any(_reaches_secret(document, value, seen) for value in node.values())
    if isinstance(node, list):
        return any(_reaches_secret(document, value, seen) for value in node)
    return False


@cache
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
