"""Elapsed days at the native discovery freshness boundary."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import FakeModel, FakeSource

NOW = datetime(2026, 6, 1)
LATEST = "2026-01-01 00:00:00 +00:00"
REFS = tuple(TableRef(source="memory", schema_name="checks", table=n) for n in ("prior", "next"))


def discover(earlier: str, later: str = LATEST, now: datetime = NOW) -> list[int]:
    tables = []
    profiles = {}
    for ref, stamp in zip(REFS, (earlier, later), strict=True):
        field = CatalogColumn(name="sampled", type="timestamp(12)")
        tables.append(CatalogTable(ref=ref, columns=(field,)))
        profiles[ref] = TableProfile(
            table=ref, rows=1, columns=(ColumnProfile(column=field, filled=1, distinct=1, latest=stamp),)
        )
    model = FakeModel([])
    result = NativeEngine(model, FakeSource(tables, profiles)).discover(DiscoveryScope(tables=REFS), now=now)
    assert not model.prompts
    return [d.count for d in result.defects if d.kind == "stale_table"]


@pytest.mark.parametrize(
    ("earlier", "expected"),
    [
        ("2025-01-01 00:00:00 -05:00", []),
        ("2025-01-01 01:00:00 +03:00", [365]),
        ("2025-01-01T01:00:00+01:00", [365]),
        ("2025-01-01 01:00:00 Europe/Paris", [365]),
        ("2024-12-31 23:59:59.999999999999 UTC", [365]),
        ("2025-01-01 00:00:00.500 +00:00", []),
        ("2025-01-01T00:00:00.000000000001Z", []),
        ("2025-01-01", [365]),
        ("2024-01-01", [731]),
    ],
)
def test_order_uses_elapsed_time(earlier: str, expected: list[int]) -> None:
    assert discover(earlier) == expected


@pytest.mark.parametrize(
    "now",
    [
        datetime(2026, 1, 1),
        datetime(2026, 1, 1, tzinfo=UTC),
        datetime(2026, 1, 1, 5, 45, tzinfo=timezone(timedelta(hours=5, minutes=45))),
        datetime(2025, 12, 31, 20, tzinfo=timezone(-timedelta(hours=4))),
    ],
)
def test_future_cutoff_is_inclusive_and_lossless(now: datetime) -> None:
    assert discover("2025-01-01", LATEST, now) == [365]
    assert discover("2025-01-01", "2026-01-01 00:00:00.000000000001 UTC", now) == []
    assert discover("2025-01-01", "2025-12-31 21:00:00 -04:00", now) == []
    assert discover("2025-01-01", "2026-01-01 01:00:00 Europe/Paris", now) == [365]


def test_elapsed_days_across_different_subsecond_precisions() -> None:
    assert discover("2025-01-01T00:00:00.500", "2026-01-01T00:00:00.3") == []
    assert discover("2025-01-01T00:00:00.500", "2026-01-01T00:00:00.500000000000") == [365]
    assert discover("2025-01-01T00:00:00.123456789123", "2026-01-01T00:00:00.123456789122") == []


@pytest.mark.parametrize("stamp", ["2025-03-30 02:15:00 Europe/Paris", "2025-10-26 02:15:00 Europe/Paris"])
def test_nonexistent_and_ambiguous_named_wall_times_need_an_explicit_offset(stamp: str) -> None:
    with pytest.raises(EngineUnavailableError, match="inventory"):
        discover(stamp)


@pytest.mark.parametrize(
    ("local", "offset", "expected"),
    [
        ("2025-10-26 02:30:00", " +02:00", []),
        ("2025-10-26 02:30:00", " +01:00", []),
    ],
)
def test_explicit_offset_resolves_repeated_local_hour(local: str, offset: str, expected: list[int]) -> None:
    clock = datetime(2027, 1, 1)
    assert discover(local + offset, "2026-10-26 00:29:59 UTC", clock) == expected
    target = [365] if offset == " +02:00" else []
    assert discover(local + offset, "2026-10-26 00:30:00 UTC", clock) == target


def test_last_picosecond_changes_which_column_is_freshest() -> None:
    from ontaix_engine.native.defects import stale_tables

    def observed(index: int, *stamps: str) -> TableProfile:
        return TableProfile(
            table=REFS[index],
            rows=1,
            columns=tuple(
                ColumnProfile(
                    column=CatalogColumn(name=f"stamp_{i}", type="timestamp(12)"),
                    filled=1,
                    distinct=1,
                    latest=v,
                )
                for i, v in enumerate(stamps)
            ),
        )

    a = observed(0, "2024-12-31 23:59:59.999999999998", "2024-12-31 23:59:59.999999999999")
    b = observed(1, LATEST)
    result = stale_tables([a, b], NOW)
    assert len(result) == 1 and result[0].column == "stamp_1" and result[0].count == 365
    assert "23:59:59.999999999999" in result[0].detail
    assert "365 full days behind the latest eligible timestamp in this scope" in result[0].detail


def test_trino_converts_only_zoned_maxima_before_casting() -> None:
    from trial.trino_source import TrinoMetadataSource

    statements = []

    class Reader(TrinoMetadataSource):
        def query(self, sql):
            statements.append(sql)
            return [(0, 0, 0, None, 0, 0, None, 0, 0, None)]

    table = CatalogTable(
        ref=REFS[0],
        columns=(
            CatalogColumn(name="day", type="date"),
            CatalogColumn(name="wall", type="timestamp(6)"),
            CatalogColumn(name="instant", type="timestamp(12) with time zone"),
        ),
    )
    Reader().profile(table)
    (sql,) = statements
    assert sql.count("at_timezone(") == 1
    assert "at_timezone(max(\"instant\"), 'UTC')" in sql
    assert 'CAST(max("day") AS varchar)' in sql and 'CAST(max("wall") AS varchar)' in sql


def test_a_declared_zoned_column_needs_zone_evidence() -> None:
    from ontaix_engine.discovery_scope import InventoryError
    from ontaix_engine.native.inventory import require_profiles

    c = CatalogColumn(name="sampled", type="timestamp(12) with time zone")
    table = CatalogTable(ref=REFS[0], columns=(c,))
    p = TableProfile(
        table=REFS[0],
        rows=1,
        columns=(ColumnProfile(column=c, filled=1, distinct=1, latest="2026-01-01 01:02:03.123456789123"),),
    )
    with pytest.raises(InventoryError):
        require_profiles({REFS[0]: table}, {REFS[0]: p})


def test_generated_clock_pairs_do_not_depend_on_the_displayed_offset() -> None:
    from random import Random

    rng = Random(31973)
    zero = datetime(2024, 2, 29, 18, 40, 0, tzinfo=UTC)
    for _ in range(600):
        age = rng.choice((364, 365, 366, 730, 731))
        first = rng.randrange(10**12)
        second = rng.choice((first, rng.randrange(10**12)))

        def display(stamp: datetime, picos: int) -> str:
            shift = timezone(timedelta(minutes=rng.randint(-48, 56) * 15))
            local = stamp.astimezone(shift)
            offset = local.strftime("%z")
            return f"{local:%Y-%m-%d %H:%M:%S}.{picos:012} {offset[:3]}:{offset[3:]}"

        left = display(zero, first)
        right = display(zero + timedelta(days=age), second)
        days = age - int(first > second)
        assert discover(left, right, datetime(2028, 1, 1, tzinfo=UTC)) == ([days] if days >= 365 else [])


@pytest.mark.parametrize(
    ("kind", "stamp"),
    [
        ("timestamp(3) w\u0131th time zone", "2026-01-01 05:00:00"),
        ("timestamp(99)", "2026-01-01 05:00:00"),
        ("timestamp(13) with time zone", "2026-01-01 05:00:00 UTC"),
        ("date", "2026-01-01 05:00:00 +01:00"),
        ("DATE", "2026-01-01T00:00:00"),
        ("datetime(89)", "2026-01-01 05:00:00"),
    ],
)
def test_malformed_declaration_or_time_on_a_calendar_date_is_not_evidence(kind: str, stamp: str) -> None:
    from ontaix_engine.native import freshness

    assert freshness.parse(kind, stamp) is None


def test_a_minimal_install_declares_zoneinfo_data_for_windows_and_slim_images() -> None:
    import tomllib
    from pathlib import Path

    project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]
    assert any(dep.split(">")[0] == "tzdata" for dep in project["dependencies"])


def test_replay_all_trino_clock_evidence_without_a_model_or_server() -> None:
    import json
    from hashlib import sha256
    from pathlib import Path

    from trial.meter_score import DISTRIBUTED, VALIDATE, verify_event
    from trial.trino_source import TrinoMetadataSource

    root = Path(__file__).parents[3] / "docs/trials/T-001/freshness-clock"
    pins = {
        "before": "e6745bf2d44fce91bc3914b47f977850e4d3744372d65dd4f31a102b701d31fc",
        "after": "8effbc028ea23ddee5fce5884139fe260a7c71aef44db3ea8b8dcf05cdbca8f6",
        "clock": "baa86356f2405bfc2d6f086e8b8624d90b1e23829206c3d8cbe4704198746a2a",
        "confirmed": "41adc1055d6f1518e673af9408453f2f403e31e2b0418ad49020f66419cccb12",
    }
    expected = dict.fromkeys(("boundary", "late_offset", "paris_winter", "picosecond_before", "day"), 365)
    original = dict.fromkeys(("early_offset", "picosecond_after", "picosecond_before", "wall", "day"), 365)
    seen: set[str] = set()
    expressions = {}

    class Replay(TrinoMetadataSource):
        def __init__(self, replies: dict) -> None:
            super().__init__(frequent_values=False)
            self.replies = replies.copy()
            self.profiles = {}

        def query(self, sql: str) -> list[tuple]:
            return [tuple(row) for row in self.replies.pop(sql)]

        def profile(self, table: CatalogTable) -> TableProfile:
            profile = super().profile(table)
            self.profiles[table.ref.table] = profile.columns[0].latest
            return profile

    for run, digest in pins.items():
        raw = (root / f"{run}.json").read_text(encoding="utf-8")
        assert sha256(raw.encode()).hexdigest() == digest
        observed = json.loads(raw)
        if run == "before":
            expressions = observed["expressions"]
        assert len(expressions) == 12 and observed["expressions"] == expressions
        events = iter(observed["audit"])
        setup = "t001_setup"
        verify_event(next(events), seen, "CREATE SCHEMA IF NOT EXISTS memory.times", setup)
        for name, value in expressions.items():
            body = f"SELECT {value} AS event_time"
            verify_event(next(events), seen, VALIDATE + body, setup)
            verify_event(next(events), seen, DISTRIBUTED + body, setup)
            create = f"CREATE OR REPLACE VIEW memory.times.{name} SECURITY INVOKER AS {body}"
            verify_event(next(events), seen, create, setup)
        queries = observed["queries"]
        assert len(queries) == 14
        for sql in queries:
            verify_event(next(events), seen, VALIDATE + sql)
            verify_event(next(events), seen, DISTRIBUTED + sql)
            verify_event(next(events), seen, sql, metadata="information_schema.columns" in sql)
        assert not list(events)
        reader = Replay(queries)
        probe = "SELECT " + ", ".join(
            f"CAST({expressions[key]} AS varchar)" for key in ("first_fold", "second_fold")
        )
        local = ["2025-10-26 02:30:00.000000000000 Europe/Paris"] * 2
        assert list(reader.query(probe)[0]) == observed["local"] == local
        profiles = observed["profiles"]
        if run == "before":
            assert observed["days"] == original
            assert [profiles["first_fold"], profiles["second_fold"]] == local
            continue
        assert profiles["first_fold"] == "2025-10-26 00:30:00.000000000000 UTC"
        assert profiles["second_fold"] == "2025-10-26 01:30:00.000000000000 UTC"
        scope = DiscoveryScope(
            tables=tuple(TableRef(source="memory", schema_name="times", table=name) for name in expressions)
        )
        model = FakeModel([])
        cutoff = datetime(2026, 1, 1, tzinfo=None if run == "after" else UTC)
        result = NativeEngine(model, reader).discover(scope, now=cutoff)
        assert not model.prompts and not reader.replies and reader.profiles == profiles
        actual = {f.table.table: f.count for f in result.defects if f.kind == "stale_table"}
        assert actual == observed["days"] == expected
    assert len(seen) == 316
