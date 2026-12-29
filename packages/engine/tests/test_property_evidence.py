"""An offline trial of property storage declarations on a separate cold-chain fixture."""

from __future__ import annotations

from collections import Counter
from itertools import product

import pytest

from ontaix_engine.discovery_scope import InventoryError
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.candidates import (
    ConceptCandidate,
    DiscoveryResult,
    JoinCandidate,
    NewConceptCandidate,
    PropertyCandidate,
)
from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope
from trial import hybrid
from trial.property_evidence import resolve_with_evidence

REF = TableRef(source="logistics", schema_name="reefer", table="monitor")
OTHER = REF.model_copy(update={"schema_name": "audit"})
PARENT = ConceptCandidate(concept="Transit", table=REF, key=("device",))
# Each family has a current column and a plausible alternative. The empty
# container owner's identifier has no corresponding field in this schema.
_COLUMNS = {
    "device": "BIGINT",
    "temp_9": "decimal(8, 3)",
    "temp_1": "double",
    "sent": "timestamp(6) with time zone",
    "arrival": "date",
    "batch": "varchar(22)",
    "batch_import": "char(6)",
    "alert": "boolean",
    "closed": "BOOLEAN",
    "raw": "json",
}
TABLE = CatalogTable(
    ref=REF, columns=tuple(CatalogColumn(name=n, type=t) for n, t in _COLUMNS.items()), key=("device",)
)
RULES = {
    "Temperature": "numeric",
    "Received": "temporal",
    "Importer lot": "text",
    "Under limit": "boolean",
    "Owner": "text",
}
ORACLE = {
    "Temperature": "temp_9",
    "Received": "arrival",
    "Importer lot": "batch",
    "Under limit": "alert",
    "Owner": None,
}
TEMP = ("Transit", "Temperature")


def request(*labels: str) -> DiscoveryScope:
    return DiscoveryScope(tables=(REF,), concepts=(ConceptSpec(name="Transit", properties=labels),))


def proposal(engine: str, choices: dict[str, str]) -> DiscoveryResult:
    return DiscoveryResult(
        engine=engine,
        concepts=(PARENT,),
        properties=tuple(
            PropertyCandidate(concept="Transit", property=label, table=REF, column=column)
            for label, column in choices.items()
        ),
    )


def select(a: DiscoveryResult, b: DiscoveryResult, table: CatalogTable = TABLE) -> hybrid.Selection:
    return resolve_with_evidence(
        a, b, request("Temperature"), {REF: table}, {TEMP: "numeric"}, policy="typed"
    )


@pytest.mark.parametrize("kind", ["bigint", " integer ", "real", "tinyint", "Decimal(38, 0)", "numeric(5,2)"])
@pytest.mark.parametrize("reverse", [True, False])
def test_known_incompatibility_can_resolve_a_dispute(kind: str, reverse: bool) -> None:
    left = proposal("nvidia", {"Temperature": "sent"})
    right = proposal("native", {"Temperature": "temp_9"})
    if reverse:
        left, right = (
            left.model_copy(update={"properties": right.properties}),
            right.model_copy(update={"properties": left.properties}),
        )
    table = TABLE.model_copy(
        update={
            "columns": tuple(
                c.model_copy(update={"type": kind}) if c.name == "temp_9" else c for c in TABLE.columns
            )
        }
    )
    chosen = select(left, right, table)
    assert [(p.table, p.column) for p in chosen.result.properties] == [(REF, "temp_9")]
    assert chosen.sources[TEMP] == ("nvidia" if reverse else "native")


@pytest.mark.parametrize(
    "kind",
    [
        "unknown",
        "interval day to second",
        "timestamp(99)",
        "varchar(0)",
        "decimal(4,8)",
        "date array",
        "array(integer)",
        "time",
        "timestampx",
        "text[]",
        "decimal(92,2)",
        "json",
        "map(varchar,integer)",
        "integer extra",
        "double)",
        "varchar(-2)",
    ],
)
def test_unrecognized_type_cannot_decide_a_contest(kind: str) -> None:
    left = proposal("nvidia", {"Temperature": "raw"})
    right = proposal("native", {"Temperature": "temp_9"})
    table = TABLE.model_copy(update={"columns": (*TABLE.columns[:-1], CatalogColumn(name="raw", type=kind))})
    assert select(left, right, table).sources[TEMP] == "review"


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("sent", "sent"),
        ("batch", "alert"),
        (None, "closed"),
        ("raw", "raw"),
        ("temp_9", "temp_1"),
        ("arrival", None),
        (None, None),
    ],
)
def test_wrong_family_or_inconclusive_evidence_leaves_a_review_item(a: str | None, b: str | None) -> None:
    chosen = select(
        proposal("nvidia", {"Temperature": a} if a else {}),
        proposal("native", {"Temperature": b} if b else {}),
    )
    assert not chosen.result.properties and chosen.sources == {TEMP: "review"}


@pytest.mark.parametrize("side", ["nvidia", "native"])
@pytest.mark.parametrize("ambiguous", ["outside", "alias", "key", "field", "twice"])
def test_scope_and_claim_ambiguity_cannot_turn_into_a_winner(side: str, ambiguous: str) -> None:
    a = proposal(side, {"Temperature": "temp_9"})
    b = proposal("native" if side == "nvidia" else "nvidia", {"Temperature": "sent"})
    if ambiguous == "field":
        a = a.model_copy(
            update={
                "properties": (*a.properties, a.properties[0].model_copy(update={"property": " TEMPERATURE"}))
            }
        )
    elif ambiguous == "twice":
        a = a.model_copy(update={"properties": (*a.properties, b.properties[0])})
    else:
        change = {"outside": {"table": OTHER}, "alias": {"concept": "Transit "}, "key": {"key": ("lost",)}}[
            ambiguous
        ]
        a = a.model_copy(update={"concepts": (PARENT, PARENT.model_copy(update=change))})
    with pytest.raises((ValueError, EngineUnavailableError)):
        select(a, b) if side == "nvidia" else select(b, a)


@pytest.mark.parametrize(
    "change", ["missing", "collision", "empty", "wrong_ref", "missing_column", "outside", "bad_key"]
)
def test_the_fixture_must_describe_the_entire_requested_inventory(change: str) -> None:
    a = proposal("native", {"Temperature": "temp_9"})
    b = proposal("nvidia", {"Temperature": "sent"})
    tables = {REF: TABLE}
    if change == "missing":
        tables.clear()
    elif change == "collision":
        tables[REF] = TABLE.model_copy(
            update={"columns": (*TABLE.columns, CatalogColumn(name=" SENT ", type="date"))}
        )
    elif change == "empty":
        tables[REF] = TABLE.model_copy(update={"columns": ()})
    elif change == "wrong_ref":
        tables[REF] = TABLE.model_copy(update={"ref": OTHER})
    elif change == "missing_column":
        b = proposal("nvidia", {"Temperature": "retired"})
    elif change == "outside":
        tables[OTHER] = TABLE.model_copy(update={"ref": OTHER})
    else:
        a = a.model_copy(update={"concepts": (PARENT.model_copy(update={"key": ("old",)}),)})
    with pytest.raises((InventoryError, ValueError)):
        resolve_with_evidence(b, a, request("Temperature"), tables, {TEMP: "numeric"})


def test_one_sided_claims_cannot_rely_on_a_different_parent() -> None:
    a = proposal("nvidia", {"Temperature": "temp_9"})
    b = proposal("native", {})
    a = a.model_copy(
        update={
            "concepts": (PARENT.model_copy(update={"table": OTHER}),),
            "new_concepts": (NewConceptCandidate(name="Monitor", table=REF),),
        }
    )
    scope = request("Temperature").model_copy(update={"tables": (REF, OTHER)})
    tables = {REF: TABLE, OTHER: TABLE.model_copy(update={"ref": OTHER})}
    result = resolve_with_evidence(a, b, scope, tables, {TEMP: "numeric"})
    assert result.sources[TEMP] == "review"


def test_invalid_scope_or_family_stops_without_a_partial_selection() -> None:
    a = proposal("nvidia", {"Temperature": "temp_9"})
    b = proposal("native", {"Temperature": "sent"})
    for hints in [
        {TEMP: "typo"},
        {("Transit", "Unrequested"): "numeric"},
        {("transit", "Temperature"): "numeric"},
    ]:
        with pytest.raises(ValueError):
            resolve_with_evidence(a, b, request("Temperature"), {REF: TABLE}, hints)
    with pytest.raises(EngineUnavailableError):
        resolve_with_evidence(a, b, request("Temperature", " TEMPERATURE "), {REF: TABLE}, {})
    assert resolve_with_evidence(a, b, request("Temperature"), {REF: TABLE}, {}).sources[TEMP] == "review"


def test_no_unrequested_joins_or_findings_are_carried_forward() -> None:
    a = proposal("nvidia", {"Temperature": "temp_9"})
    b = proposal("native", {"Temperature": "sent"})
    link = JoinCandidate(
        from_table=REF,
        to_table=REF,
        from_column="device",
        to_column="device",
        relationship="Unrequested",
        confirmed_by_data=True,
    )
    b = b.model_copy(update={"joins": (link,)})
    assert not select(a, b).result.joins


def test_a_collision_between_two_surviving_claims_needs_review() -> None:
    a = proposal("nvidia", {"Temperature": "device", "Number": "device"})
    b = proposal("native", {"Temperature": "arrival", "Number": "device"})
    chosen = resolve_with_evidence(a, b, request("Number", "Temperature"), {REF: TABLE}, {TEMP: "numeric"})
    assert not chosen.result.properties and set(chosen.sources.values()) == {"review"}


def comparison() -> dict[str, Counter[str]]:
    totals = {key: Counter() for key in ("control", "typed", "corroborated", "veto")}
    # Cover every pair of independent submissions, including a withheld one,
    # against fixed requirements. Do not feed any answer to the selector.
    for name, family in RULES.items():
        scope = request(name)
        for x, y in product((*_COLUMNS, None), repeat=2):
            a = proposal("nvidia", {name: x} if x else {})
            b = proposal("native", {name: y} if y else {})
            base = hybrid.resolve(a, b, scope.concepts)
            requirements = {("Transit", name): family}
            chosen = resolve_with_evidence(a, b, scope, {REF: TABLE}, requirements, policy="typed")
            veto = resolve_with_evidence(a, b, scope, {REF: TABLE}, requirements)
            assert not veto.result.properties or veto.result.properties == base.result.properties
            corroborated = resolve_with_evidence(
                a, b, scope, {REF: TABLE}, {("Transit", name): family}, policy="corroborated"
            )
            expected = ORACLE[name]
            for key, selection in (
                ("control", base),
                ("typed", chosen),
                ("corroborated", corroborated),
                ("veto", veto),
            ):
                assert selection.result.concepts == (PARENT,)
                present = selection.result.properties
                assert len(present) <= 1
                if present:
                    (p,) = present
                    assert (p.concept, p.property, p.table) == ("Transit", name, REF)
                    assert selection.sources["Transit", name] != "review"
                    outcome = (
                        "correct"
                        if p.column == expected
                        else ("unsupported" if expected is None else "wrong")
                    )
                else:
                    assert selection.sources["Transit", name] == "review"
                    outcome = "abstained" if expected is None else "review"
                totals[key][outcome] += 1
    return totals


def test_every_pair_is_scored_against_the_frozen_answer_sheet() -> None:
    totals = comparison()
    base, typed = totals["control"], totals["typed"]
    assert typed.total() == base.total() == 605
    assert typed["correct"] > base["correct"] and typed["wrong"] < base["wrong"]
    # The first experiment failed on the absent label. Keep the failure
    # visible and measure stronger corroboration on the very same pairs.
    guarded = totals["corroborated"]
    assert guarded.total() == 605
    veto = totals["veto"]
    assert veto.total() == 605
    assert veto["correct"] == base["correct"] and veto["wrong"] < base["wrong"]
    assert veto["unsupported"] < base["unsupported"]
    assert (base["unsupported"], typed["unsupported"]) == (30, 34)
    assert guarded["unsupported"] < base["unsupported"]
    assert guarded["correct"] >= base["correct"] and guarded["wrong"] < base["wrong"]
    # Two matching providers can still pick the wrong field of the right family.
    assert typed["wrong"] > 0 and typed["unsupported"] > 0


@pytest.mark.parametrize(
    "kind", ["decimal(39,2)", "numeric(80,5)", "decimal(99)", "decimal(9,10)", "decimal(0)"]
)
def test_a_malformed_numeric_declaration_cannot_rule_out_a_text_rival(kind: str) -> None:
    a = proposal("nvidia", {"Owner": "raw"})
    b = proposal("native", {"Owner": "batch"})
    table = TABLE.model_copy(update={"columns": (*TABLE.columns[:-1], CatalogColumn(name="raw", type=kind))})
    result = resolve_with_evidence(a, b, request("Owner"), {REF: table}, {("Transit", "Owner"): "text"})
    assert result.sources["Transit", "Owner"] == "review"


def test_unrequested_repetitions_do_not_suppress_valid_evidence() -> None:
    a = proposal("nvidia", {"Unrequested": "batch"})
    a = a.model_copy(update={"properties": a.properties * 2})
    b = proposal("native", {"Temperature": "temp_9"})
    assert select(a, b).sources[TEMP] == "native"


def test_unknown_type_on_an_unselected_table_does_not_veto_the_selected_parent() -> None:
    a = proposal("nvidia", {"Temperature": "raw"})
    a = a.model_copy(
        update={
            "concepts": (PARENT.model_copy(update={"table": OTHER}),),
            "properties": (a.properties[0].model_copy(update={"table": OTHER}),),
        }
    )
    b = proposal("native", {"Temperature": "temp_9"})
    scope = request("Temperature").model_copy(update={"tables": (REF, OTHER)})
    tables = {REF: TABLE, OTHER: TABLE.model_copy(update={"ref": OTHER})}
    result = resolve_with_evidence(a, b, scope, tables, {TEMP: "numeric"})
    # The vendor must see REF before the native parent can be eligible.
    assert result.sources[TEMP] == "review"
    seen = a.model_copy(update={"new_concepts": (NewConceptCandidate(name="Monitor", table=REF),)})
    assert resolve_with_evidence(seen, b, scope, tables, {TEMP: "numeric"}).sources[TEMP] == "native"


@pytest.mark.parametrize(
    ("rivals", "expected"),
    [
        ((), "native"),
        (("net_weight_legacy",), "review"),
        (("unrelated",), "native"),
        (("grossWeight",), "native"),
        (("legacyNetWeight",), "review"),
    ],
)
def test_corroboration_checks_every_column_including_those_neither_engine_proposed(
    rivals: tuple[str, ...], expected: str
) -> None:
    label = ("Transit", "Net weight")
    columns = tuple(CatalogColumn(name=name, type="double") for name in ("netWeightKg", *rivals))
    table = TABLE.model_copy(update={"columns": (*TABLE.columns, *columns)})
    a = proposal("nvidia", {"Net weight": "sent"})
    b = proposal("native", {"Net weight": "netWeightKg"})
    chosen = resolve_with_evidence(
        a, b, request("Net weight"), {REF: table}, {label: "numeric"}, policy="corroborated"
    )
    assert chosen.sources[label] == expected
    # In a missing-answer case the sole name match could itself be legacy.
    veto = resolve_with_evidence(a, b, request("Net weight"), {REF: table}, {label: "numeric"})
    assert not veto.result.properties and veto.sources[label] == "review"
    # A name alone is insufficient if both storage types could be correct.
    same = proposal("nvidia", {"Net weight": "temp_1"})
    assert (
        resolve_with_evidence(
            same, b, request("Net weight"), {REF: table}, {label: "numeric"}, policy="corroborated"
        ).sources[label]
        == "review"
    )


def test_veto_does_not_promote_a_loser_after_a_parent_is_rejected() -> None:
    a = proposal("nvidia", {"Temperature": "temp_1"})
    a = a.model_copy(
        update={"concepts": (), "new_concepts": (NewConceptCandidate(name="Monitor", table=REF),)}
    )
    b = proposal("native", {"Temperature": "temp_9"})
    scope = request("Temperature")
    assert not hybrid.resolve(a, b, scope.concepts).result.properties
    chosen = resolve_with_evidence(a, b, scope, {REF: TABLE}, {TEMP: "numeric"})
    assert not chosen.result.properties


if __name__ == "__main__":
    print(comparison())
