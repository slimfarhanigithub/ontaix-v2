"""Cross-check the unbound-table study against independent generator counts."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from trial import suggestion_catalog as catalog
from trial import suggestion_study as study


def test_native_suggestions_preserve_the_scoped_nonempty_inventory_in_either_order() -> None:
    specs = json.loads((catalog.ROOT / "catalogs.json").read_text(encoding="utf-8"))
    seen = catalog.measure()
    assert len(specs) == 96 and sum(x[2] for x in specs) == 74417
    assert len(seen) == 12
    for (domain, reverse), scope in seen.items():
        subset = sorted((s for s in specs if s[0] == domain), reverse=reverse)
        assert [x.name for x in scope.tables] == [s[1] for s in subset]
        assert [x.rows for x in scope.tables] == [s[2] for s in subset]
        assert list(scope.native) == [i for i, s in enumerate(subset) if s[2]]
        assert scope.sql_count >= 32 and scope.ns > 0
        assert len(scope.descriptions) == 16
        for line, (_, name, rows, key, fields) in zip(scope.descriptions, subset, strict=True):
            assert name in line and str(rows) in line and all(c in line for c in fields.split())
            if key:
                assert key in line
        assert scope.descriptions == seen[domain, not reverse].descriptions[::-1]


def test_catalogs_do_not_depend_on_the_held_out_business_labels(monkeypatch: pytest.MonkeyPatch) -> None:
    from pathlib import Path

    read = Path.read_text

    def inspected(self: Path, *args, **kwargs) -> str:
        assert self.name != "labels.json"
        return read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", inspected)
    assert len(catalog.measure()) == 12


def test_pairing_includes_every_arm_order_and_description_once() -> None:
    cases = catalog.schedule(catalog.measure())
    assert len(cases) == 36
    assert Counter(c["arm"] for c in cases) == {arm: 12 for arm in catalog.ARMS}
    assert [c["arm"] for c in cases[:18]] == [c["arm"] for c in reversed(cases[18:])]
    assert len({c["scope_sha256"] for c in cases}) == 12
    for i in range(0, len(cases), 3):
        triple = cases[i : i + 3]
        assert {c["arm"] for c in triple} == set(catalog.ARMS)
        assert len({tuple(c["documents"]) for c in triple}) == 1


@pytest.mark.parametrize("bad", [[1, 1], [16], [-1], [True], [1.0], ["2"], None, {}, [0] * 16])
def test_bad_ids_cannot_be_credited(bad: object) -> None:
    for arm in catalog.ARMS:
        with pytest.raises(ValueError):
            study.require_order(arm, bad)


def test_short_lists_only_for_retriever_with_omissions() -> None:
    study.require_order("llamaindex", [4, 1])
    for arm in ("candidate", "langchain"):
        with pytest.raises(ValueError):
            study.require_order(arm, [4, 1])
        study.require_order(arm, list(range(16)))


def test_primary_keeps_empty_slots_and_distinguishes_false_positives_from_misses() -> None:
    assert study.score([0, 2, 3], {0, 1, 2, 9}, {0, 1, 5}, 6) == (2, 1, 2, 3, 1)
    assert study.score([], {0, 1, 2, 9}, {0, 1, 5}, 6) == (0, 0, 4, 6, 0)
    assert study.score([1, 4, 2], {0, 1, 2, 9}, {0, 1, 5}, 2) == (1, 1, 3, 0, 1)


@pytest.mark.parametrize(
    "bad",
    [
        "Doc: 0, Relevance: 7",
        "Doc: 17, Relevance: 7",
        "Doc: 2, Relevance: 3\nDoc: 2, Relevance: 7",
        "Doc: 2, Relevance: 3\nSQL",
        "Doc: 2, Relevance: 11",
    ],
)
def test_ordinal_checks_precede_framework_indexing(bad: str) -> None:
    from trial.suggestion_rankers import validate_choices

    with pytest.raises(ValueError):
        validate_choices(bad)
    validate_choices("Doc: 16, Relevance: 10\nDoc: 4, Relevance: 5\n")


@pytest.mark.parametrize(
    "text",
    [
        '{"ranked_document_ids":[true]}',
        '{"ranked_document_ids":[],"ranked_document_ids":[]}',
        '{"ranked_document_ids":[],"sql":"SELECT"}',
        '{"ranked_document_ids":[-1,4,0]}',
        '{"ranked_document_ids":["3"]}',
        '{"ranked_document_ids":[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,14]}',
    ],
)
def test_structured_payloads_are_strict_before_any_coercion(text: str) -> None:
    from trial.suggestion_rankers import ordered

    with pytest.raises(ValueError):
        ordered(text)
    assert ordered(json.dumps({"ranked_document_ids": list(range(16))})) == list(range(16))


def test_locked_native_request_contains_exactly_the_promised_schema_context() -> None:
    from trial.suggestion_rankers import rank

    calls = []

    def capture(body: dict) -> str:
        calls.append(body)
        return json.dumps({"ranked_document_ids": list(reversed(range(16)))})

    job = catalog.schedule(catalog.measure())[0]
    assert rank(job, capture) == list(reversed(range(16)))
    (body,) = calls
    assert body["messages"][0] == {"role": "system", "content": catalog.INSTRUCTION}
    assert body["messages"][1]["content"].count(catalog.QUESTION) == 1
    assert all(body["messages"][1]["content"].count(d) == 1 for d in job["documents"])
    text = (catalog.ROOT / "protocol.md").read_text(encoding="utf-8")
    assert catalog.QUESTION in text and catalog.INSTRUCTION in text


@pytest.fixture(scope="module")
def observed():
    return catalog.measure(), study.load_calls()


def test_holdout_integrity_and_replay(observed) -> None:
    scopes, events = observed
    assert len(study.labels()) == 96
    reviewed = study.audit(scopes, events)
    assert len(reviewed) == 48
    assert all(len(entry.table_names) <= 16 for entry in reviewed)
    assert len({(entry.domain, entry.arm, entry.reverse) for entry in reviewed}) == 48
    assert sum(entry.cost for entry in reviewed) < 1.50


@pytest.mark.parametrize(
    ("offset", "change"),
    [
        (0, {"sql": 31}),
        (0, {"ids": [True]}),
        (0, {"ns": False}),
        (0, {"scope_sha256": "invalid"}),
        (12, {"reverse": 1}),
        (12, {"arm": "llamaindex"}),
        (12, {"domain": "a"}),
        (12, {"prompt_sha256": "0" * 64}),
        (12, {"scope_sha256": "0" * 64}),
        (12, {"index": False}),
        (13, {"index": 0.0}),
        (13, {"status": 500}),
        (13, {"ids": [True]}),
        (13, {"input": 0}),
        (13, {"cached": 11000}),
        (13, {"output": 801}),
        (13, {"model": "different"}),
        (13, {"text": "private"}),
        (13, {"failed": "yes"}),
    ],
)
def test_bad_event_or_wrong_pairing_is_rejected(observed, offset: int, change: dict) -> None:
    scopes, events = observed
    copy = events.copy()
    copy[offset] = {**copy[offset], **change}
    with pytest.raises(ValueError):
        study.audit(scopes, copy)


def test_missing_or_repeated_rows_are_not_silently_excluded(observed) -> None:
    scopes, events = observed
    for damaged in (events[:-1], [*events, events[-1]], events[:12] + events[-2:] + events[14:]):
        with pytest.raises(ValueError):
            study.audit(scopes, damaged)


@pytest.mark.parametrize("column", ["ids", "ns", "input"])
def test_well_formed_substitutions_cannot_change_a_pinned_result(observed, column: str) -> None:
    scopes, events = observed
    changed = events.copy()
    row = changed[13]
    altered = row[column][::-1] if column == "ids" else row[column] + 1
    changed[13] = {**row, column: altered}
    assert changed != events
    with pytest.raises(ValueError):
        study.audit(scopes, changed)


def test_native_inventory_and_prompt_controls_match_the_sealed_run(observed) -> None:
    scopes, events = observed
    results = study.summary(study.audit(scopes, events))
    assert set(results) == set(study.ARMS_WITH_NATIVE)
    for arm, values in results.items():
        assert values["sensitivity"][6] + values["incorrect"] + values["vacant"] == 72
        assert values["repeated_hits"] + values["distinct_hits"] == values["sensitivity"][6]
        assert values["sensitivity"][6] + values["missed"] == 2 * sum(study.labels().values())
        assert values["repeated_hits"] <= values["repeated_places"] <= 36
        assert values["sensitivity"][6] == sum(sum(pair) for pair in values["hits"].values())
        if arm == "native":
            assert values["empty_hits"] == 0 and values["eur"] == 0


def test_reproduction_checks_every_prompt_against_its_event(observed) -> None:
    from trial.suggestion_protocol import compare_prompts

    scopes, events = observed
    with pytest.raises(ValueError):
        compare_prompts([{"messages": []} for _ in catalog.schedule(scopes)], events)


def test_scoring_fails_if_the_locked_protocol_is_replaced(monkeypatch: pytest.MonkeyPatch, observed) -> None:
    from pathlib import Path

    read = Path.read_text

    def changed(self: Path, *args, **kwargs) -> str:
        return "new rules" if self.name == "protocol.md" else read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", changed)
    with pytest.raises(ValueError):
        study.audit(*observed)


@pytest.mark.parametrize("changes", [{"name": "unverified"}, {"rows": 0}, {"rows": False}])
def test_hidden_fields_cannot_disagree_with_the_committed_catalog(observed, changes: dict) -> None:
    from dataclasses import replace

    scopes, events = observed
    altered = scopes.copy()
    key = next(iter(scopes))
    current = scopes[key]
    if "name" in changes:
        changes = {"name": current.tables[0].name}
    altered[key] = replace(current, tables=tuple(replace(t, **changes) for t in current.tables))
    assert altered[key].descriptions == current.descriptions
    with pytest.raises(ValueError):
        study.audit(altered, events)
