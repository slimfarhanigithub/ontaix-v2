"""Join counts must be valid before a native finding can claim a match."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime
from typing import Any

import pytest
from pydantic import ValidationError

from ontaix_engine.discovery_scope import InventoryError
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.candidates import DiscoveryResult, JoinCandidate
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.profile import JoinProfile
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope, RelationshipSpec
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import FakeModel
from tests.test_native_references import KEY, PAIR, REF, SOURCE, TARGET, LocalSource, Source, _entry, _match
from trial import hybrid
from trial.trino_source import TrinoMetadataSource


class Reply(TrinoMetadataSource):
    def __init__(self, result: Any) -> None:
        self.result = result

    def query(self, sql: str) -> list[tuple]:
        return self.result


@pytest.mark.parametrize(
    "reply",
    [
        [],
        [(1, 0, 0, "text", "integer")] * 2,
        [(1, 0, 0, "text")],
        [(1, 0, 0, "text", "integer", "extra")],
        [[1, 0, 0, "text", "integer"]],
        [(True, 0, 0, "text", "integer")],
        [(3, "0", 0, "text", "integer")],
        [(3, 1, 1.9, "text", "integer")],
        [(1, 0, 0, "", "integer")],
        [(1, 0, 0, "text", "  ")],
        [(1, 0, 0, None, "private-data")],
        [(1, 0, 0, "null", "bigint")],
        [(1, 0, 0, "varchar(80)\nprivate-data", "bigint")],
        [(1, 0, 0, "text", "private-data")],
        [(-1, 0, 0, "text", "integer")],
        [(1, 2, 1, "text", "integer")],
        [(2, 0, 1, "text", "integer")],
        [(4, 2, 0, "text", "integer")],
        [(3, 1, 2, "text", "integer")],
    ],
)
def test_bad_trino_measurements_cannot_be_truncated_or_coerced(reply: object) -> None:
    with pytest.raises(InventoryError) as error:
        Reply(reply).join_profile(*PAIR)
    assert "private-data" not in str(error.value)


@pytest.mark.parametrize(("field", "bad"), [("rows", True), ("unmatched", "1"), ("missing_targets", 0.0)])
def test_join_counts_have_strict_types(field: str, bad: object) -> None:
    with pytest.raises(ValidationError):
        _match(**{field: bad})


def _engine(source: Source) -> tuple[NativeEngine, DiscoveryScope]:
    bindings = [
        {"concept": "Dispatch", "table": SOURCE.qualified},
        {"concept": "Account", "table": TARGET.qualified},
    ]
    model = FakeModel([{"bindings": bindings}, {"from_column": REF, "to_column": KEY}])
    scope = DiscoveryScope(
        tables=(SOURCE, TARGET),
        concepts=(ConceptSpec(name="Dispatch"), ConceptSpec(name="Account")),
        relationships=(RelationshipSpec(name="for", from_concept="Dispatch", to_concept="Account"),),
    )
    return NativeEngine(model, source), scope


def _reader(observation: Any, targets: int = 2) -> Source:
    source = Source(_entry(SOURCE, REF, "varchar(8)", 3, 2), _entry(TARGET, KEY, "bigint", targets, targets))
    source.joins[PAIR] = observation
    return source


def _verify(source: Source) -> DiscoveryResult:
    tables = {t.ref: t for t in source.tables((SOURCE, TARGET))}
    profiles = {t.ref: source.profile(t) for t in tables.values()}
    proposed = JoinCandidate(
        from_table=SOURCE, from_column=REF, to_table=TARGET, to_column=KEY, confirmed_by_data=False
    )
    return hybrid.verify(
        DiscoveryResult(engine="native", joins=(proposed,)), source, tables, profiles, datetime(2026, 1, 1)
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"unmatched": 1, "missing_targets": 2},
        {"missing_targets": 1},
        {"unmatched": 1},
        {"unmatched": -1},
        {"rows": 4},
        {"rows": 0},
        {"rows": 3.0},
        {"unmatched": False},
        {"missing_targets": "0"},
        {"from_type": "  "},
        {"to_type": None},
        {"from_type": 42},
        {"unmatched": 4, "missing_targets": 2},
    ],
)
def test_impossible_evidence_cannot_become_a_confirmation_or_orphan_count(changes: dict) -> None:
    # model_copy does not validate its updates. Readers must still check measurements.
    source = _reader(_match().model_copy(update=changes))
    engine, scope = _engine(source)
    with pytest.raises(EngineUnavailableError):
        engine.discover(scope)
    with pytest.raises(InventoryError):
        _verify(source)
    assert source.probes == [PAIR, PAIR]


@pytest.mark.parametrize("result", [None, {}, _match()])
def test_missing_probe_or_matching_an_empty_target_stops_discovery(result: object) -> None:
    source = _reader(result, targets=0)
    engine, scope = _engine(source)
    with pytest.raises(EngineUnavailableError):
        engine.discover(scope)
    with pytest.raises(InventoryError):
        _verify(source)


def test_an_incomplete_reader_cannot_look_like_a_missing_business_relationship() -> None:
    source = _reader(_match())
    source.joins.clear()
    engine, scope = _engine(source)
    with pytest.raises(EngineUnavailableError) as exc:
        engine.discover(scope)
    assert SOURCE.qualified not in str(exc.value)


@pytest.mark.parametrize(
    "change", [{"rows": 3.0}, {"unmatched": False}, {"missing_targets": False}, {"to_type": None}]
)
def test_inferred_links_with_invalid_evidence_are_not_reported(change: dict) -> None:
    source = Source(_entry(SOURCE, REF, "varchar(8)", 3, 2), _entry(TARGET, KEY, "bigint", 2, 2, key=(KEY,)))
    source.joins[PAIR] = _match().model_copy(update=change)
    found = NativeEngine(FakeModel([]), source).discover(DiscoveryScope(tables=(SOURCE, TARGET)))
    assert not found.defects
    assert source.probes == [PAIR]


def test_filled_count_drift_between_real_profile_and_join_requires_new_evidence() -> None:
    class Changing(LocalSource):
        changed = False

        def join_profile(
            self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
        ) -> JoinProfile:
            if not self.changed:
                self.database.execute("INSERT INTO dispatch VALUES ('99')")
                self.changed = True
            return super().join_profile(from_table, from_column, to_table, to_column)

    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE account(account_id INTEGER PRIMARY KEY);
            CREATE TABLE dispatch(account_ref TEXT);
            INSERT INTO account VALUES (1),(2);
            INSERT INTO dispatch VALUES ('1'),('1'),('2'),(NULL);
        """)
        source = Changing(db)
        engine, scope = _engine(source)
        with pytest.raises(EngineUnavailableError):
            engine.discover(scope)
        engine, scope = _engine(source)
        valid = engine.discover(scope)
        assert valid.joins[0].confirmed_by_data
        (finding,) = [f for f in valid.defects if f.kind == "orphans"]
        assert finding.count == 1 and finding.target is not None
        assert (finding.target.matched, finding.target.missing_targets) == (3, 1)
        assert source.probes == [PAIR, PAIR]


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ([], []),
        ([None, None], [2]),
        (["1", "2"], []),
        (["3", "3", "4"], [1]),
        (["1", "01", "1", None], [1]),
        (["1", "2", "3", None], [1, 2, 3]),
    ],
)
def test_valid_empty_partial_and_disjoint_real_links(left: list, right: list) -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            "CREATE TABLE account(account_id INTEGER PRIMARY KEY);CREATE TABLE dispatch(account_ref TEXT);"
        )
        db.executemany("INSERT INTO account VALUES (?)", [(x,) for x in right])
        db.executemany("INSERT INTO dispatch VALUES (?)", [(x,) for x in left])
        source = LocalSource(db)
        engine, scope = _engine(source)
        result = engine.discover(scope)
        absent = [v for v in left if v is not None and v not in set(map(str, right))]
        hits = len(left) - left.count(None) - len(absent)
        assert result.joins[0].confirmed_by_data is bool(hits)
        misses = [f for f in result.defects if f.kind == "orphans"]
        if absent:
            (f,) = misses
            assert f.count == len(absent) and f.target
            assert (f.target.missing_targets, f.target.matched) == (len(set(absent)), hits)
        else:
            assert not misses


def test_all_reference_relationship_counts_survive_the_guard() -> None:
    from ontaix_engine.native.inventory import valid_join_counts
    from trial import discovery_audit

    links = discovery_audit.load()["checks"]["links"]
    assert len(links) == 18
    for link in links:
        assert valid_join_counts(
            link["rows"], link["rows"] - link["matched"], link["missing_targets"], *link["types"]
        )


def test_partial_preconstructed_measurements_cannot_pass_as_verified() -> None:
    source = _reader(JoinProfile.model_construct(rows=3, unmatched=0, from_type="bigint", to_type="bigint"))
    engine, scope = _engine(source)
    with pytest.raises(EngineUnavailableError):
        engine.discover(scope)


@pytest.mark.parametrize("seed", range(64))
def test_checked_trino_aggregate_matches_independent_membership_on_new_data(seed: int) -> None:
    from random import Random

    from ontaix_engine.models.catalog import CatalogColumn
    from ontaix_engine.models.profile import ColumnProfile, TableProfile
    from ontaix_engine.native.inventory import read_join
    from tests.test_trial_join import LINES, ORDERS
    from tests.test_trial_join import LocalSource as SQLiteTrial

    rng = Random(935217 + seed)
    targets = rng.choices([None, *range(-5, 12)], k=rng.randrange(35))
    references = rng.choices(
        [None, "", "00", "01", " 1", "1.0", "Case", "case", "O'Neil", "λ", *map(str, range(-10, 16))],
        k=rng.randrange(40, 205),
    )
    refs = [r for r in references if r is not None]
    keys = {str(t) for t in targets if t is not None}
    missing = [r for r in refs if r not in keys]

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute('CREATE TABLE "order ""lines""" ("order ""ref""" TEXT)')
        db.execute('CREATE TABLE "order" ("order id" INTEGER)')
        db.executemany('INSERT INTO "order ""lines""" VALUES (?)', [(ref,) for ref in references])
        db.executemany('INSERT INTO "order" VALUES (?)', [(key,) for key in targets])

        def profile(ref: TableRef, name: str, kind: str) -> TableProfile:
            table = '"' + ref.table.replace('"', '""') + '"'
            col = '"' + name.replace('"', '""') + '"'
            rows, filled, distinct = db.execute(
                f"SELECT count(*), count({col}), count(DISTINCT {col}) FROM {table}"
            ).fetchone()
            return TableProfile(
                table=ref,
                rows=rows,
                columns=(
                    ColumnProfile(
                        column=CatalogColumn(name=name, type=kind), filled=filled, distinct=distinct
                    ),
                ),
            )

        field = 'order "ref"'
        source = SQLiteTrial(db)
        left = profile(LINES, field, "text")
        right = profile(ORDERS, "order id", "integer")
        measured = read_join(source, left, field, right, "order id")
        assert len(source.statements) == 1
        assert (measured.rows, measured.unmatched, measured.missing_targets) == (
            len(refs),
            len(missing),
            len(set(missing)),
        )


@pytest.mark.parametrize(
    ("changes", "targets"),
    [
        ({"unmatched": 2, "missing_targets": 2}, 2),
        ({"unmatched": 3, "missing_targets": 3}, 2),
        ({"unmatched": 3, "missing_targets": 1}, 2),
        ({}, 1),
        ({"from_type": "bigint"}, 2),
        ({"to_type": "varchar(10)"}, 2),
        ({"from_type": "varchar(8)\nsynthetic-private-marker"}, 2),
        ({"to_type": "bigint\tsynthetic-private-marker"}, 2),
    ],
)
def test_join_evidence_must_agree_with_the_profiled_keys(changes: dict, targets: int) -> None:
    source = _reader(_match(**changes), targets)
    engine, scope = _engine(source)
    with pytest.raises(EngineUnavailableError) as error:
        engine.discover(scope)
    with pytest.raises(InventoryError) as trial_error:
        _verify(source)
    for exc in (error, trial_error):
        assert "synthetic-private-marker" not in str(exc.value)


@pytest.mark.parametrize(
    "kind",
    ["varchar(8)\nsynthetic-private-marker", "varchar(8) synthetic-private-marker", "varchar(8)/*private*/"],
)
def test_optional_findings_cannot_echo_untrusted_type_labels(kind: str) -> None:
    source = Source(_entry(SOURCE, REF, "varchar(8)", 3, 2), _entry(TARGET, KEY, "bigint", 2, 2, key=(KEY,)))
    source.joins[PAIR] = _match(from_type=kind)
    found = NativeEngine(FakeModel([]), source).discover(DiscoveryScope(tables=(SOURCE, TARGET)))
    assert not found.defects
    assert source.probes == [PAIR]


@pytest.mark.parametrize("optional", [False, True])
@pytest.mark.parametrize("failure", [RuntimeError, KeyError])
def test_failure_to_read_a_join_is_sanitized_and_never_ignored(
    optional: bool, failure: type[Exception]
) -> None:
    from traceback import format_exception

    class Broken(Source):
        def join_profile(
            self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
        ) -> JoinProfile:
            raise failure("synthetic-private-driver-text")

    source = Broken(_entry(SOURCE, REF, "varchar(8)", 3, 2), _entry(TARGET, KEY, "bigint", 2, 2, key=(KEY,)))
    if optional:
        engine, scope = NativeEngine(FakeModel([]), source), DiscoveryScope(tables=(SOURCE, TARGET))
    else:
        engine, scope = _engine(source)
    with pytest.raises(EngineUnavailableError) as exc:
        engine.discover(scope)
    assert "synthetic-private-driver-text" not in "".join(format_exception(exc.value))
    assert exc.value.__cause__ is exc.value.__context__ is None


def test_a_timestamp_may_have_more_than_one_text_representation() -> None:
    # Equal instants can carry different time zones in their cast text.
    kind = "timestamp(3) with time zone"
    source = Source(_entry(SOURCE, REF, kind, 3, 1), _entry(TARGET, KEY, "varchar", 2, 2))
    source.joins[PAIR] = _match(from_type=kind, to_type="varchar", unmatched=2, missing_targets=2)
    engine, scope = _engine(source)
    assert engine.discover(scope).joins[0].confirmed_by_data


def test_a_single_target_can_match_repeated_references() -> None:
    source = _reader(_match(unmatched=1, missing_targets=1), 1)
    engine, scope = _engine(source)
    result = engine.discover(scope)
    assert result.joins[0].confirmed_by_data
    (finding,) = [f for f in result.defects if f.kind == "orphans"]
    assert finding.target and finding.target.matched == 2


@pytest.mark.parametrize("kind", ["char(8)", "CHARACTER(8)", "character varying(8)", "string", "smallint"])
def test_a_match_requires_a_remaining_distinct_reference(kind: str) -> None:
    source = Source(_entry(SOURCE, REF, kind, 3, 2), _entry(TARGET, KEY, "bigint", 2, 2))
    source.joins[PAIR] = _match(from_type=kind, unmatched=2, missing_targets=2)
    engine, scope = _engine(source)
    with pytest.raises(EngineUnavailableError):
        engine.discover(scope)


@pytest.mark.parametrize("kind", ["decimal(10,0)", "timestamp(3) with time zone", "char(1)"])
def test_two_different_text_keys_cannot_match_one_target_row(kind: str) -> None:
    source = Source(_entry(SOURCE, REF, "text", 3, 2), _entry(TARGET, KEY, kind, 1, 1))
    source.joins[PAIR] = _match(from_type="text", to_type=kind)
    with pytest.raises(InventoryError):
        _verify(source)


def test_multiple_cast_strings_can_share_the_same_native_target_instant() -> None:
    kind = "timestamp(3) with time zone"
    source = Source(_entry(SOURCE, REF, "text", 3, 2), _entry(TARGET, KEY, kind, 2, 1))
    source.joins[PAIR] = _match(from_type="text", to_type=kind)
    assert _verify(source).joins[0].confirmed_by_data


@pytest.mark.parametrize(
    "changes", [{"from_type": "varchar(10)"}, {"from_type": "varchar(9999999999)"}, {"to_type": "tinyint"}]
)
def test_probe_cannot_substitute_a_different_explicit_width(changes: dict) -> None:
    with pytest.raises(InventoryError):
        _verify(_reader(_match(**changes)))


def test_unsupported_inventory_types_never_trigger_a_join_probe() -> None:
    source = Source(_entry(SOURCE, REF, "array(varchar)", 3, 2), _entry(TARGET, KEY, "bigint", 2, 2))
    source.joins[PAIR] = _match(from_type="array(varchar)")
    engine, scope = _engine(source)
    with pytest.raises(EngineUnavailableError):
        engine.discover(scope)
    assert not source.probes


def test_replay_each_named_relationship_against_independent_source_profiles() -> None:
    from ontaix_engine.models.catalog import CatalogColumn
    from ontaix_engine.models.profile import ColumnProfile, TableProfile
    from ontaix_engine.native.inventory import read_join
    from trial import discovery_audit

    audit = discovery_audit.load()["checks"]

    def profile(path: str, column: str) -> TableProfile:
        catalog, schema, name = path.split(".")
        table = audit["objects"][path]
        stats = table["columns"][column]
        return TableProfile(
            table=TableRef(source=catalog, schema_name=schema, table=name),
            rows=table["rows"],
            columns=(
                ColumnProfile(
                    column=CatalogColumn(name=column, type=stats["type"]),
                    filled=stats["filled"],
                    distinct=stats["distinct"],
                ),
            ),
        )

    checked = 0
    for link in audit["links"]:
        if "columns" not in audit["objects"][link["source"]]:
            assert link["source"].endswith(".goods_receipt") and link["column"] == "po_ref"
            continue
        left = profile(link["source"], link["column"])
        right = profile(link["target"], link["key"])
        pair = left.table, link["column"], right.table, link["key"]
        probe = Source()
        expected = JoinProfile(
            rows=link["rows"],
            unmatched=link["rows"] - link["matched"],
            missing_targets=link["missing_targets"],
            from_type=link["types"][0],
            to_type=link["types"][1],
        )
        probe.joins[pair] = expected
        assert read_join(probe, left, pair[1], right, pair[3]) == expected
        assert probe.probes == [pair]
        checked += 1
    assert checked == 17


def test_all_small_text_to_integer_count_shapes_match_an_enumeration() -> None:
    from itertools import combinations_with_replacement

    from ontaix_engine.native.inventory import read_join

    accepted = attempted = 0
    for target_count in range(5):
        keys = set(map(str, range(target_count)))
        right = _entry(TARGET, KEY, "bigint", target_count, target_count)[1]
        for filled in range(5):
            # Include enough absent keys to make every reference distinct and missing.
            pool = [*sorted(keys), "a", "b", "c", "d"]
            feasible = set()
            for row in combinations_with_replacement(pool, filled):
                absent = [x for x in row if x not in keys]
                feasible.add((len(set(row)), len(absent), len(set(absent))))
            for distinct in range(int(filled > 0), filled + 1):
                left = _entry(SOURCE, REF, "varchar(8)", filled, distinct)[1]
                for unmatched in range(5):
                    for missing in range(5):
                        attempted += 1
                        source = Source()
                        source.joins[PAIR] = _match(rows=filled, unmatched=unmatched, missing_targets=missing)
                        try:
                            read_join(source, left, REF, right, KEY)
                        except InventoryError:
                            ok = False
                        else:
                            ok = True
                            accepted += 1
                        assert ok == ((distinct, unmatched, missing) in feasible)
    assert (accepted, attempted) == (139, 1375)


def test_an_alias_is_reported_as_the_known_catalog_type() -> None:
    from ontaix_engine.native.inventory import read_join

    source = _reader(_match(from_type="text"))
    assert (
        read_join(source, source._profiles[SOURCE], REF, source._profiles[TARGET], KEY).from_type
        == "varchar(8)"
    )


def test_generated_live_checks_reject_inconsistent_reference_profiles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dataclasses import replace
    from unittest.mock import patch

    from trial import check_join_profiles as live

    case = next(c for c in live.cases() if c.name == "million")
    expected = case.expected
    with patch.object(
        TrinoMetadataSource,
        "query",
        return_value=[
            (
                expected.rows,
                expected.unmatched,
                expected.missing_targets,
                expected.from_type,
                expected.to_type,
            )
        ],
    ):
        monkeypatch.setattr(live, "cases", lambda: iter([case]))
        assert live.run(0) == {"million": expected.model_dump()}
        # Every distinct key cannot be missing while 900,000 references match.
        bad = replace(case, left_distinct=1000)
        monkeypatch.setattr(live, "cases", lambda: iter([bad]))
        with pytest.raises(InventoryError):
            live.run(0)


def test_live_probe_requires_raw_types_even_if_compatible(monkeypatch: pytest.MonkeyPatch) -> None:
    from unittest.mock import patch

    from trial import check_join_profiles as live

    case = next(c for c in live.cases() if c.name == "million")
    monkeypatch.setattr(live, "cases", lambda: iter([case]))
    with patch.object(
        TrinoMetadataSource, "query", return_value=[(1_000_000, 100_000, 1000, "text", "bigint")]
    ):
        with pytest.raises(ValueError):
            live.run(0)


def test_invalid_join_measurement_stays_distinct_without_source_diagnostics() -> None:
    class Invalid(Source):
        def join_profile(self, from_table, from_column, to_table, to_column):
            raise InventoryError("private_marker")

    reader = Invalid(_entry(SOURCE, REF, "varchar(8)", 3, 2), _entry(TARGET, KEY, "bigint", 2, 2, key=(KEY,)))
    with pytest.raises(InventoryError) as error:
        _verify(reader)
    assert error.value.__cause__ is error.value.__context__ is None
    assert "private_marker" not in str(error.value)
    optional = NativeEngine(FakeModel([]), reader).discover(DiscoveryScope(tables=(SOURCE, TARGET)))
    assert not optional.defects
