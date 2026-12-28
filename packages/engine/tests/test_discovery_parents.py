"""Only an unambiguous concept location can guide later discovery reads."""

from __future__ import annotations

from datetime import datetime
from itertools import permutations
from typing import Any

import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.candidates import ConceptCandidate, DiscoveryResult, JoinCandidate
from ontaix_engine.models.catalog import CatalogColumn
from ontaix_engine.models.profile import ColumnProfile
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope, RelationshipSpec
from ontaix_engine.native import prompts
from ontaix_engine.native.chat_model import ChatModelError
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import FakeModel
from tests.test_native_references import KEY, PAIR, REF, SOURCE, TARGET, Source, _entry, _match
from trial import hybrid

ARCHIVE = TARGET.model_copy(update={"schema_name": "history"})
ACTIVE = {"concept": "Account", "table": TARGET.qualified, "key": [KEY]}
OLDER = {**ACTIVE, "table": ARCHIVE.qualified}
SHIP = {"concept": "Shipment", "table": SOURCE.qualified}
SCOPE = DiscoveryScope(
    tables=(SOURCE, TARGET, ARCHIVE),
    concepts=(
        ConceptSpec(name="Account", properties=("Code",)),
        ConceptSpec(name="Shipment", properties=("Destination",)),
    ),
    relationships=(RelationshipSpec(name="Addressed to", from_concept="Shipment", to_concept="Account"),),
)


class Suggestions(FakeModel):
    def __init__(self, accounts: tuple[dict[str, Any], ...]) -> None:
        super().__init__([])
        self.accounts = accounts

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        self.prompts.append(user)
        self.systems.append(system)
        if system == prompts.BIND_CONCEPTS:
            return {"bindings": [SHIP, *self.accounts]}
        if system == prompts.BIND_PROPERTIES:
            if user.startswith("Concept: Account."):
                return {"bindings": [{"property": "Code", "column": KEY}]}
            return {"bindings": [{"property": "Destination", "column": REF}]}
        assert system == prompts.BIND_RELATIONSHIP
        return {"from_column": REF, "to_column": KEY}


def _reader(*, repeated: bool = False) -> Source:
    target, profile = _entry(TARGET, KEY, "bigint", 4, 2 if repeated else 4)
    other = CatalogColumn(name="other_id", type="bigint")
    target = target.model_copy(update={"columns": (*target.columns, other)})
    profile = profile.model_copy(
        update={"columns": (*profile.columns, ColumnProfile(column=other, filled=4, distinct=2))}
    )
    reader = Source(
        _entry(SOURCE, REF, "varchar(8)", 3, 2), (target, profile), _entry(ARCHIVE, KEY, "bigint", 4, 2)
    )
    reader.joins[PAIR] = reader.joins[SOURCE, REF, ARCHIVE, KEY] = _match()
    return reader


@pytest.mark.parametrize(
    "accounts", list(permutations((ACTIVE, OLDER, {**ACTIVE, "reason": "other evidence"})))
)
def test_competing_tables_are_visible_without_selecting_a_parent(
    accounts: tuple[dict[str, Any], ...],
) -> None:
    reader = _reader(repeated=True)
    model = Suggestions(accounts)
    result = NativeEngine(model, reader).discover(SCOPE)
    assert {(c.table, c.evidence) for c in result.concepts if c.concept == "Account"} == {
        (TARGET, ""),
        (TARGET, "other evidence"),
        (ARCHIVE, ""),
    }
    assert not result.new_concepts
    assert [(p.concept, p.column) for p in result.properties] == [("Shipment", REF)]
    assert not reader.probes and not result.joins and not result.defects
    assert model.systems == [prompts.BIND_CONCEPTS, prompts.BIND_PROPERTIES]
    assert model.prompts[1].startswith("Concept: Shipment.")


@pytest.mark.parametrize("key", [[], ["other_id"], ["other_id", KEY], ["invalid"]])
@pytest.mark.parametrize("reverse", [False, True])
def test_same_table_keeps_properties_and_named_joins_without_assuming_a_key(
    key: list[str], reverse: bool
) -> None:
    reader = _reader(repeated=True)
    proposals = (ACTIVE, {**ACTIVE, "key": key})
    model = Suggestions(proposals[::-1] if reverse else proposals)
    result = NativeEngine(model, reader).discover(SCOPE)
    assert {p.column for p in result.properties} == {KEY, REF}
    assert reader.probes == [PAIR] and len(result.joins) == 1
    assert [d.kind for d in result.defects] == ["mismatched_join_types"]


@pytest.mark.parametrize("second", [OLDER, {**ACTIVE, "key": []}, {**ACTIVE, "key": ["invalid"]}])
def test_a_competing_proposal_cannot_authorize_an_inferred_reference(second: dict[str, Any]) -> None:
    for accounts in ((ACTIVE, second), (second, ACTIVE)):
        reader = _reader()
        result = NativeEngine(Suggestions(accounts), reader).discover(
            SCOPE.model_copy(update={"relationships": ()})
        )
        assert not reader.probes and not result.defects


def test_repeated_observations_do_not_multiply_a_defect() -> None:
    reader = _reader(repeated=True)
    result = NativeEngine(Suggestions((ACTIVE, ACTIVE, {**ACTIVE, "reason": "another"})), reader).discover(
        SCOPE
    )
    assert reader.probes == [PAIR]
    assert {p.column for p in result.properties} == {KEY, REF}
    assert [(d.table, d.column, d.count) for d in result.defects if d.kind == "non_unique_key"] == [
        (TARGET, KEY, 2)
    ]
    assert len([c for c in result.concepts if c.concept == "Account"]) == 2


def test_an_independent_declared_key_remains_usable_with_competing_proposals() -> None:
    reader = _reader()
    reader._tables[TARGET] = reader._tables[TARGET].model_copy(update={"key": (KEY,)})
    result = NativeEngine(Suggestions((ACTIVE, OLDER)), reader).discover(
        SCOPE.model_copy(update={"relationships": ()})
    )
    assert reader.probes == [PAIR]
    assert [(d.kind, d.count) for d in result.defects] == [("mismatched_join_types", 3)]
    assert not result.joins


@pytest.mark.parametrize("declared", [True, False])
@pytest.mark.parametrize("reverse", [True, False])
def test_verification_does_not_infer_a_key_from_disputed_parents(declared: bool, reverse: bool) -> None:
    reader = _reader()
    if declared:
        reader._tables[TARGET] = reader._tables[TARGET].model_copy(update={"key": (KEY,)})
    a = ConceptCandidate(concept="Account", table=TARGET, key=(KEY,))
    b = ConceptCandidate(concept="Account", table=ARCHIVE, key=(KEY,))
    relation = JoinCandidate(
        from_table=SOURCE,
        from_column=REF,
        to_table=ARCHIVE,
        to_column=KEY,
        relationship="Addressed to",
        confirmed_by_data=False,
    )
    archived = DiscoveryResult(engine="trial", concepts=(a, b) if reverse else (b, a), joins=(relation,))
    observed = hybrid.verify(archived, reader, reader._tables, reader._profiles, datetime(2026, 1, 1))
    assert observed.concepts == archived.concepts
    assert not observed.joins
    assert reader.probes == ([PAIR] if declared else [])
    assert [d.kind for d in observed.defects] == (["mismatched_join_types"] if declared else [])


@pytest.mark.parametrize("declared", [True, False])
@pytest.mark.parametrize("name", ["Account", "Account alias"])
def test_keys_are_checked_once_per_table_with_priority_for_declared_metadata(
    declared: bool, name: str
) -> None:
    reader = _reader()
    if declared:
        reader._tables[TARGET] = reader._tables[TARGET].model_copy(update={"key": (KEY,)})
    a = ConceptCandidate(concept="Account", table=TARGET, key=(KEY,))
    b = ConceptCandidate(concept=name, table=TARGET, key=("other_id",))
    archived = DiscoveryResult(engine="trial", concepts=(a, b, b))
    observed = hybrid.verify(archived, reader, reader._tables, reader._profiles, datetime(2026, 1, 1))
    assert observed.concepts == archived.concepts
    assert reader.probes == ([PAIR] if declared else [])
    assert [d.kind for d in observed.defects] == (["mismatched_join_types"] if declared else [])


def test_an_alias_on_a_separate_concept_does_not_duplicate_table_findings() -> None:
    reader = _reader(repeated=True)
    concept = ConceptCandidate(concept="Account", table=TARGET, key=(KEY,))
    archived = DiscoveryResult(
        engine="trial", concepts=(concept, concept.model_copy(update={"concept": "Other"}))
    )
    observed = hybrid.verify(archived, reader, reader._tables, reader._profiles, datetime(2026, 1, 1))
    assert [(d.kind, d.count) for d in observed.defects] == [("non_unique_key", 2)]


@pytest.mark.parametrize("name", ["account", " Account ", " ", "Account"])
@pytest.mark.parametrize("relationship", ["", "  ", "Addressed to"])
def test_a_malformed_saved_label_cannot_disguise_a_disputed_parent(name: str, relationship: str) -> None:
    if name == "Account" and relationship == "Addressed to":
        # A plain collision is also rejected here because the key repeats a column.
        key = (KEY, KEY)
    else:
        key = (KEY,)
    reader = _reader()
    archived = DiscoveryResult(
        engine="trial",
        concepts=(
            ConceptCandidate(concept="Account", table=TARGET, key=(KEY,)),
            ConceptCandidate(concept=name, table=ARCHIVE, key=key),
        ),
        joins=(
            JoinCandidate(
                from_table=SOURCE,
                from_column=REF,
                to_table=ARCHIVE,
                to_column=KEY,
                relationship=relationship,
                confirmed_by_data=False,
            ),
        ),
    )
    with pytest.raises(ValueError, match="inventory"):
        hybrid.verify(archived, reader, reader._tables, reader._profiles, datetime(2026, 1, 1))
    assert not reader.probes


@pytest.mark.parametrize("failure", [{"failed": True}, {"error": "private_marker"}, {"failed": 1}])
def test_an_explicitly_failed_choice_cannot_claim_a_parent_or_hide_a_valid_one(
    failure: dict[str, Any],
) -> None:
    for accounts in (({**OLDER, **failure}, ACTIVE), (ACTIVE, {**OLDER, **failure})):
        reader = _reader()
        result = NativeEngine(Suggestions(accounts), reader).discover(SCOPE)
        assert [c.table for c in result.concepts if c.concept == "Account"] == [TARGET]
        assert reader.probes == [PAIR]
        assert {p.column for p in result.properties} == {KEY, REF}


@pytest.mark.parametrize("stage", ["concept", "property", "relationship"])
def test_a_failed_reply_cannot_authorize_dependent_work_even_with_valid_fields(stage: str) -> None:
    class Failed(Suggestions):
        def complete_json(self, system: str, user: str) -> dict[str, Any]:
            answer = super().complete_json(system, user)
            if stage == "concept" and system == prompts.BIND_CONCEPTS:
                answer["failed"] = True
            elif stage == "property" and system == prompts.BIND_PROPERTIES:
                answer["bindings"][0]["error"] = "private_marker"
            elif stage == "relationship" and system == prompts.BIND_RELATIONSHIP:
                answer["error"] = "private_marker"
            return answer

    reader = _reader(repeated=True)
    model = Failed((ACTIVE,))
    # A batch whose only field failed now stops the whole call, just like a
    # failed parent or link. It cannot produce any binding or authorize a probe.
    with pytest.raises(EngineUnavailableError) as error:
        NativeEngine(model, reader).discover(SCOPE)
    assert not reader.probes and "private_marker" not in str(error.value)
    if stage == "concept":
        assert len(model.prompts) == 1
    elif stage == "property":
        assert model.systems == [prompts.BIND_CONCEPTS, prompts.BIND_PROPERTIES]


def test_a_failed_model_call_cannot_label_an_entire_scope_as_new_concepts() -> None:
    class Lost(Suggestions):
        def complete_json(self, system: str, user: str) -> dict[str, Any]:
            raise ChatModelError("private_marker")

    reader = _reader()
    with pytest.raises(EngineUnavailableError) as error:
        NativeEngine(Lost((ACTIVE,)), reader).discover(SCOPE)
    assert not reader.probes and "private_marker" not in str(error.value)


def test_a_non_text_table_cannot_choose_a_real_table_with_the_same_rendering() -> None:
    ref = TARGET.model_copy(update={"source": "['warehouse", "table": "account']"})
    table = [TARGET.qualified]
    assert str(table) == ref.qualified
    source = Source(_entry(ref, KEY, "bigint", 2, 2))
    choices = Suggestions(({**ACTIVE, "table": table},))
    scope = DiscoveryScope(tables=(ref,), concepts=(ConceptSpec(name="Account"),))
    with pytest.raises(EngineUnavailableError):
        NativeEngine(choices, source).discover(scope)
    # A complete abstention alongside the non-text table still produces no binding.
    mixed = Suggestions(({**ACTIVE, "table": table}, {**ACTIVE, "table": None}))
    result = NativeEngine(mixed, source).discover(scope)
    assert not result.concepts and len(result.new_concepts) == 1
