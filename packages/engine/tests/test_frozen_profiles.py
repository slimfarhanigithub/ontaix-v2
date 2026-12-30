"""The isolated trial can reuse only verified, immutable synthetic release context."""

from __future__ import annotations

from collections import Counter

import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import CatalogTable
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from tests.test_native_engine import FakeModel
from tests.test_single_aggregate import proposal
from trial import definition_comparison, frozen_profiles

SQL = "SELECT COUNT(*) FROM memory.ops.repairs"


@pytest.fixture
def database(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []

    def verify(self: frozen_profiles._Source, sql: str) -> list[tuple]:
        assert "memory.information_schema.views" in sql
        calls.append("view")
        return [(frozen_profiles.PINS[17011][0],)]

    def metadata(self, refs):
        calls.append("tables")
        return list(frozen_profiles.release("repairs").tables)

    def profile(self, table: CatalogTable):
        calls.append("profile")
        assert "state" not in {c.name for c in table.columns}
        by_field = {c.name: i for i, c in enumerate(frozen_profiles.release("repairs").tables[0].columns)}
        records = definition_comparison.repair_holdout.rows(17011)
        columns = []
        for c in table.columns:
            values = Counter(
                str(row[by_field[c.name]]) for row in records if row[by_field[c.name]] is not None
            )
            ordered = sorted(values, key=lambda v: (-values[v], v))
            columns.append(
                ColumnProfile(
                    column=c,
                    filled=sum(values.values()),
                    distinct=len(values),
                    values=tuple(ordered) if len(values) <= 12 else (),
                )
            )
        return TableProfile(table=table.ref, rows=len(records), columns=tuple(columns))

    def plan(self, sql):
        calls.append(sql)
        return None

    monkeypatch.setattr(frozen_profiles._Source, "query", verify)
    monkeypatch.setattr(frozen_profiles._Source, "tables", metadata)
    monkeypatch.setattr(frozen_profiles._Source, "draft_profile", profile)
    monkeypatch.setattr(frozen_profiles.TrinoMetadataSource, "plan", plan)
    return calls


def _batch(reuse: bool = True):
    return frozen_profiles.ProfileBatch("repairs", 17011, 18087, reuse=reuse)


def test_equal_prompts_with_repeated_live_plans(database: list[str]) -> None:
    prompts = []
    for reuse in (True, False):
        database.clear()
        model = FakeModel(
            [proposal(SQL), proposal(SQL), {"answerable": False, "sql": None, "missing": ["Repair.issue"]}]
        )
        with _batch(reuse) as batch:
            first = batch.take("A01", model)
            second = batch.take("A02", model)
            gap = batch.take("A03", model)
            assert isinstance(first.draft, DraftedQuery) and isinstance(second.draft, DraftedQuery)
            assert isinstance(gap.draft, DraftRefused) and not gap.draft.failed
            assert first.context == second.context == gap.context
            assert first.context in model.prompts[0]
            assert batch.take("A04").draft is None
        prompts.append(model.prompts)
        assert database.count("tables") == database.count("profile") == (1 if reuse else 4)
        assert database.count(SQL) == 2
        assert database.count("view") >= 5
        with pytest.raises(EngineUnavailableError):
            batch.take("A05", model)
    assert prompts[0] == prompts[1] and len(prompts[1]) == 3


@pytest.mark.parametrize(
    "change", ["view", "principal", "source", "description", "states", "column", "key", "wrong", "duplicate"]
)
def test_changed_snapshot_or_scope_stops_before_model(database: list[str], monkeypatch, change: str) -> None:
    model = FakeModel([proposal(SQL)])
    with _batch() as batch:
        batch.take("A01")
        key = "A02"
        if change == "view":
            monkeypatch.setattr(frozen_profiles._Source, "query", lambda *_: [("0" * 64,)])
        elif change == "principal":
            batch._source._user = "another-user"
        elif change == "source":
            batch._source = frozen_profiles._Source(18087)
        elif change == "wrong":
            key = "A03"
        elif change == "duplicate":
            key = "A01"
        else:
            c = batch._catalog
            prop = c.properties[-1].model_copy(
                update={change: "other" if change != "states" else (("Closed", "C"),)}
            )
            update = {"properties": (*c.properties[:-1], prop)}
            if change == "key":
                update = {"concepts": (c.concepts[0].model_copy(update={"key": ("ticket",)}),)}
            batch._catalog = c.model_copy(update=update)
        with pytest.raises(EngineUnavailableError):
            batch.take(key, model)
        with pytest.raises(EngineUnavailableError):
            batch.take("A02", model)
    assert not model.prompts and SQL not in database


@pytest.mark.parametrize("kind", ["none", "empty", "wrong type", "wrong field", "missing alias"])
def test_incomplete_capture_is_never_reused(database: list[str], monkeypatch, kind: str) -> None:
    model = FakeModel([proposal(SQL)])
    original = frozen_profiles._Source.draft_profile

    def changed(self, table):
        p = original(self, table)
        assert p is not None
        if kind == "none":
            return None
        if kind == "empty":
            return p.model_copy(update={"columns": ()})
        c = p.columns[1]
        if kind == "missing alias":
            c = c.model_copy(update={"values": ("unreviewed",)})
        else:
            c = c.model_copy(
                update={
                    "column": c.column.model_copy(
                        update={"name" if kind == "wrong field" else "type": "other"}
                    )
                }
            )
        return p.model_copy(update={"columns": (p.columns[0], c, *p.columns[2:])})

    with monkeypatch.context() as patch:
        patch.setattr(frozen_profiles._Source, "draft_profile", changed)
        with _batch() as batch:
            with pytest.raises(EngineUnavailableError):
                batch.take("A01", model)
            with pytest.raises(EngineUnavailableError):
                batch.take("A01", model)
    assert not model.prompts
    with _batch() as new:
        assert isinstance(new.take("A01", model).draft, DraftedQuery)
    assert len(model.prompts) == 1


def test_reentry_aborts_and_new_series_has_no_previous_state(database: list[str]) -> None:
    batch = _batch()
    with pytest.raises(EngineUnavailableError):
        batch.take("A01")
    with _batch() as outer:
        with pytest.raises(EngineUnavailableError):
            with outer:
                pytest.fail("Reentered")
    with pytest.raises(EngineUnavailableError):
        with outer:
            pytest.fail("Reused")
    with _batch() as new:
        new.take("A01")
    assert database.count("profile") == 1


@pytest.mark.parametrize(
    ("name", "seed"), [("customers", 17011), ("repairs", 24371), ("inspections", False), ("repairs", 17011.0)]
)
def test_restrict_experiment_to_known_synthetic_inputs(name: str, seed: int) -> None:
    with pytest.raises(ValueError):
        frozen_profiles.ProfileBatch(name, seed, 18087, reuse=True)


def test_same_columns_but_other_view_rejected_at_exit(database: list[str], monkeypatch) -> None:
    batch = _batch()
    with pytest.raises(EngineUnavailableError):
        with batch:
            batch.take("A01")
            monkeypatch.setattr(frozen_profiles._Source, "query", lambda *_: [])
    assert batch._cached is None
    with pytest.raises(EngineUnavailableError):
        batch.take("A02")


def test_a_failed_plan_is_not_inherited_by_the_next_question(database: list[str], monkeypatch) -> None:
    planned = []

    def plan(self, sql):
        planned.append(sql)
        return "Rejected" if len(planned) == 1 else None

    monkeypatch.setattr(frozen_profiles.TrinoMetadataSource, "plan", plan)
    model = FakeModel([proposal(SQL), proposal(SQL)])
    with _batch() as batch:
        a = batch.take("A01", model)
        b = batch.take("A02", model)
    assert a.plans == b.plans == 1 and planned == [SQL, SQL]
    assert isinstance(a.draft, DraftRefused) and a.draft.failed
    assert isinstance(b.draft, DraftedQuery) and b.draft.sql == SQL and not b.draft.executed_by_engine


def test_end_of_the_series_never_wraps(database: list[str]) -> None:
    with frozen_profiles.ProfileBatch("repairs", 17011, 18087, reuse=True, reverse=True) as batch:
        for key in reversed(definition_comparison.repair_holdout.QUESTIONS):
            batch.take(key)
        with pytest.raises(EngineUnavailableError):
            batch.take("R04")
        assert batch._cached is None
    assert database.count("profile") == 1


@pytest.mark.parametrize("reuse", [True, False])
def test_local_profile_measurement_has_no_provider_or_result_reads(
    database: list[str], monkeypatch, reuse: bool
) -> None:
    def counted(self, sql):
        self.reads += 1
        database.append("view")
        return [(frozen_profiles.PINS[17011][0],)]

    monkeypatch.setattr(frozen_profiles._Source, "query", counted)
    row = frozen_profiles.measure("repairs", 17011, 18087, reuse=reuse, reverse=True)
    # Only the view checks reach query() with the two in-memory metadata doubles.
    assert row["source_reads"] == 21
    assert row["records"][0]["id"] == "R04" and row["records"][-1]["id"] == "A01"
    assert row["final_guard_ns"] > 0
    assert all(r["context"] == frozen_profiles.PINS[17011][1] for r in row["records"])
    assert database.count("tables") == database.count("profile") == (1 if reuse else 20)
    assert not set(database) - {"view", "tables", "profile"}


@pytest.mark.parametrize(
    ("name", "seed"), [("repairs", 17011), ("repairs", 18233), ("inspections", 24371), ("inspections", 25579)]
)
def test_setup_statement_is_only_the_fixed_literal_population(name: str, seed: int) -> None:
    from sqlglot import exp, parse

    body = frozen_profiles.view_body(name, seed)
    (query,) = parse(body, read="trino")
    assert isinstance(query, exp.Select)
    assert not list(query.find_all(exp.Table))
    (values,) = query.find_all(exp.Values)
    records = definition_comparison.STUDIES[name][0].rows(seed)
    assert len(values.expressions) == len(records)
    assert "CAST(NULL AS date)" in body
    assert "CAST(NULL AS varchar)" in body


def test_setup_refuses_unreviewed_name_or_seed() -> None:
    with pytest.raises(ValueError):
        frozen_profiles.view_body("inspections", 17011)
    with pytest.raises(ValueError):
        frozen_profiles.view_body("unknown", 17011)
