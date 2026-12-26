"""Constrained generation has no authority to read data."""

import json

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial import bound_path as path
from trial.framework_compare import payload
from trial.integer_requests import binding as original
from trial.portable_admission import screen
from trial.portable_fixtures import DOMAINS, binding
from trial.portable_path import decide, request
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

Q = "How many events meet the conditions?"


def emit(value, d=51):
    raw = value if isinstance(value, str) else compact(value)
    result = path.decide(Q, payload(raw), binding(d))
    assert result.digest == _sha(raw)
    return result


@pytest.mark.parametrize("d", [38, 39, 40, *DOMAINS])
def test_request_uses_authorized_metadata_and_no_target(d):
    r = binding(d) if d in DOMAINS else original(d)
    e = r.detail if isinstance(r, RelatedRelease) else r
    packet = path.request(Q, r)
    assert set(packet) == {"messages", "response_schema"}
    assert packet["messages"][1] == request(Q, r)["messages"][1]
    assert len(packet["messages"][0]["content"]) < len(request(Q, r)["messages"][0]["content"])
    schema = packet["response_schema"]
    options = {s["required"][0]: s for s in schema["oneOf"]}
    assert set(options) == {"rows", "compare", "skip", "missing"}
    rows = options["rows"]["properties"]["rows"]["properties"]
    assert rows["status"]["items"]["enum"] == [v for _, v in e.states]
    assert rows["area"]["items"]["enum"] == list(e.permitted_areas)
    for field in ("units", "cents"):
        constraint = rows[field]
        assert constraint["minItems"] == constraint["maxItems"] == len(constraint["prefixItems"]) == 2
        assert "items" not in constraint  # Local decoder rejects an explicit false schema.
    assert ("region" in rows) == isinstance(r, RelatedRelease)
    assert ("parent" in rows["report"]["enum"]) == isinstance(r, RelatedRelease)
    if isinstance(r, RelatedRelease):
        assert rows["region"]["items"]["enum"] == list(r.permitted_zones)
    assert schema == path.request("A different question", r)["response_schema"]
    assert Q not in str(schema)
    assert all(not value.get("additionalProperties", True) for value in options.values())


def test_no_denied_vocabulary_in_schema_or_prompt_and_rebind_on_admission():
    r = binding(51)
    assert not isinstance(r, RelatedRelease)
    narrow = r.model_copy(update={"permitted_areas": ("Lichen",)})
    packet = path.request(Q, narrow)
    assert "Amber" not in compact(packet)
    raw = payload('{"rows":{"report":"units","area":["Amber"]}}')
    assert path.decide(Q, raw, r).sql
    assert path.decide(Q, raw, narrow).sql is None
    with pytest.raises(ValueError):
        path.request("How many metres were treated at Amber?", narrow)


@pytest.mark.parametrize(
    "d,spec",
    [
        (51, dict(rows=dict(report="units", area=["Lichen"], units=["ge", 8], flag=False, pick="last_day"))),
        (52, dict(rows=dict(report="parent", region=["Orchard"]))),
        (
            53,
            dict(
                compare=dict(
                    grain="entity_day",
                    left=dict(status="W"),
                    relation="both",
                    right=dict(status="E"),
                    report="entities",
                )
            ),
        ),
        (
            51,
            dict(
                compare=dict(grain="day", left=dict(metric="cents"), relation="lt", right=0, report="groups")
            ),
        ),
    ],
)
def test_admission_is_exactly_the_shared_typed_path(d, spec):
    result = emit(spec, d)
    assert result.sql and screen(result.sql, binding(d)) is None
    assert result == decide(Q, payload(compact(spec)), binding(d))


@pytest.mark.parametrize(
    "bad",
    [
        {"program": {"steps": [], "result": ["count"]}},
        {"rows": {"report": "rows", "status": ["Q"]}},
        {"rows": {"report": "parent"}},
        {"rows": {"report": "rows", "flag": 0}},
        {"rows": {"report": "rows", "units": ["ge", True]}},
        {"compare": {"grain": "day", "left": {}, "relation": "gt", "right": 0}},
        {
            "compare": {
                "grain": "day",
                "left": {"status": None},
                "relation": "gt",
                "right": 0,
                "report": "groups",
            }
        },
        {"rows": {"report": "rows"}, "missing": "capacity"},
        '{"rows":{"report":"rows","report":"units"}}',
        {"skip": True, "sql": "SELECT 0"},
        '{"rows":{"report":"units"',
    ],
)
def test_untrusted_or_unadvertised_forms_never_reach_planning(bad):
    result = emit(bad)
    assert result.kind in {"invalid", "blocked"}
    assert result.attempted
    assert result.sql is result.proposed is None


def test_single_code_does_not_inject_a_second_code_or_compare_a_code_with_itself():
    r = binding(51)
    assert not isinstance(r, RelatedRelease)
    packet = path.request(Q, r.model_copy(update={"states": (("Tin", "Z"),)}))
    instruction = packet["messages"][0]["content"]
    assert '"Z"' not in instruction and '"status":' not in instruction
    assert '"right":0' in instruction


@pytest.mark.parametrize(
    "spec",
    [
        {"rows": {"report": "parent", "status": ["A"]}},
        {"compare": {"grain": "day", "left": {}, "relation": "both", "right": 0, "report": "groups"}},
    ],
)
def test_syntactic_validity_is_not_semantic_admission(spec):
    result = emit(spec, 52)
    assert result.sql is None and result.attempted


def test_abstention_missing_fact_and_incomplete_transport_are_separate():
    assert not emit({"skip": True}).attempted
    result = emit({"missing": "machine capacity"})
    assert result.kind == "gap" and result.missing == ("machine capacity",)
    incomplete = payload(json.dumps({"rows": {"report": "rows"}}))
    incomplete["choices"][0]["finish_reason"] = "length"
    result = path.decide(Q, incomplete, binding(51))
    assert result.kind == "incomplete" and result.attempted and result.sql is None
