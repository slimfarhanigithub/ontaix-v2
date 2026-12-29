"""Cross-check the typed profiling experiment independently of the archived events."""

from __future__ import annotations

from collections import Counter

import pytest

from trial import typed_profile as study
from trial.inspection_reference import FIELDS, PERIODS, SHAPES, SIZES, reference
from trial.trino_source import _frequencies


@pytest.mark.parametrize(("size", "total"), [(257, 1984), (12000, 92448), (120000, 924444)])
def test_oracle(size: int, total: int) -> None:
    rows = reference(size)
    assert tuple(map(len, rows)) == (2, 12, 5, 7, 9, 4, 6, 8, 0, 13)
    assert [sum(dict(c).values()) for c in rows] == [size - size // k for k in PERIODS] + [0, size]
    assert sum(sum(dict(c).values()) for c in rows[:8]) == total
    assert set(dict(rows[6])) == {"", " fit", "fit ", "fit", "seal's edge", "recheck"}


def test_schedule_has_equal_opportunity() -> None:
    jobs = study.schedule()
    assert Counter(j["kind"] for j in jobs) == dict(count=6, warm=4, timed=240, stale=12, replaced=4)
    timed = [j for j in jobs if j["kind"] == "timed"]
    assert Counter((j["source"], j["size"], j["shape"], j["arm"]) for j in timed[::2]) == {
        (s, n, shape, a): 2
        for s in ("erp", "wms")
        for n in SIZES
        for shape in SHAPES
        for a in ("current", "grouped")
    }
    for first, second in zip(timed[::2], timed[1::2], strict=True):
        assert first["rows"] == second["rows"]
        assert {first["arm"], second["arm"]} == {"current", "grouped"}
        for k in ("source", "size", "shape", "iteration"):
            assert first[k] == second[k]
    assert [j["rows"] for j in timed[:60]] == [j["rows"] for j in reversed(timed[60:120])]


@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("size", SIZES)
def test_projection_and_typed_frequencies(shape: str, size: int) -> None:
    control = study.pair("erp", size, shape, "timed", 0)
    current, grouped = control
    width = len(SHAPES[shape])
    assert current["sql"].count(" UNION ALL ") == width - 1
    assert grouped["sql"].count("GROUP BY GROUPING SETS") == 1
    assert current["sql"].count('FROM "erp"') == width
    assert grouped["sql"].count('FROM "erp"') == 1
    for job in control:
        assert all(f[0] not in job["sql"] for f in FIELDS[8:])
        eligible = {FIELDS[i][0]: (size - size // PERIODS[i], len(reference(size)[i])) for i in SHAPES[shape]}
        values = _frequencies([tuple(r) for r in job["rows"]], eligible)
        assert set(values) == set(eligible)
        for i in SHAPES[shape]:
            assert values[FIELDS[i][0]] == [
                v for v, _ in sorted(reference(size)[i], key=lambda x: (-x[1], x[0]))
            ]


def test_both_arms_withhold_stale_counts_but_cannot_detect_replacements() -> None:
    for source in ("erp", "wms"):
        normal = study.pair(source, 12000, "all", "timed", 0)[0]["rows"]
        trimmed = [r for r in normal if r[0] not in {"bay", "group"}]
        for j in study.pair(source, 12000, "all", "stale", 0):
            assert j["rows"] == trimmed and len(j["rows"]) == 44
        for j in study.pair(source, 12000, "all", "replaced", 0):
            assert len(j["rows"]) == 53 and j["rows"] != normal
            assert Counter((r[0], r[2]) for r in j["rows"]) == Counter((r[0], r[2]) for r in normal)
            assert "resample" in {r[1] for r in j["rows"]}


def test_all_observations_and_original_measurement_controls() -> None:
    evidence = study.load()
    summary = study.audit(evidence)
    assert len(evidence["observations"]) == 266
    assert len(summary["cells"]) == 30
    for cell in summary["cells"]:
        for arm in ("current", "grouped"):
            assert cell[arm]["queries"] == 4
            assert cell[arm]["max_ms"] >= cell[arm]["median_ms"] > 0
            assert cell[arm]["memory_peak"] > 0
            assert cell[arm]["processed_bytes"] > 0
        assert 0 <= cell["wins"] <= 4


@pytest.mark.parametrize(
    ("phase", "key", "bad"),
    [
        (0, "phase", "read"),
        (0, "statement", "other"),
        (0, "rows", []),
        (1, "state", "FAILED"),
        (1, "ended", "2020-01-01T00:00:00Z"),
        (1, "user", "another"),
        (2, "client", "other"),
        (2, "group", ["different"]),
        (2, "inputs", ["wrong"]),
        (2, "memory", True),
        (2, "ns", 0),
        (2, "ns", 1),
        (2, "physical_rows", False),
        (2, "physical_bytes", 123),
        (2, "work", 0),
        (2, "aggregated", 42),
        (2, "grouped", 123),
        (2, "rows", []),
        (2, "cpu", False),
    ],
)
def test_changed_event_or_answer_is_rejected(phase: int, key: str, bad: object) -> None:
    evidence = study.load()
    evidence["observations"][10]["events"][phase][key] = bad
    with pytest.raises(ValueError):
        study.audit(evidence)


@pytest.mark.parametrize("index", [0, 6, 10, 249, 250, 265])
def test_every_phase_requires_complete_evidence(index: int) -> None:
    evidence = study.load()
    evidence["observations"].pop(index)
    with pytest.raises(ValueError):
        study.audit(evidence)


def test_swapped_arms_repeated_event_and_incorrect_byte_counter_cannot_pass() -> None:
    data = study.load()
    rows = data["observations"]
    rows[10], rows[11] = rows[11], rows[10]
    with pytest.raises(ValueError):
        study.audit(data)
    data = study.load()
    events = data["observations"][10]["events"]
    events[2]["event"] = events[1]["event"]
    with pytest.raises(ValueError):
        study.audit(data)
    data = study.load()
    data["observations"][10]["events"][2]["bytes_by_kind"]["processedInputBytes"] += 1
    with pytest.raises(ValueError):
        study.audit(data)


def test_measured_tradeoffs_include_all_pairs_and_both_phases() -> None:
    from statistics import median

    evidence = study.load()
    summary = study.audit(evidence)
    assert not summary["advance"] and not any(all(c["gates"].values()) for c in summary["cells"])
    assert sum(c["wins"] for c in summary["cells"]) == 64
    assert sum(c["including_checks_wins"] for c in summary["cells"]) == 77
    assert [sum(c["gates"][g] for c in summary["cells"]) for g in ("latency", "memory", "bytes")] == [
        14,
        7,
        6,
    ]
    for arm, work, groups, processed, rows in [
        ("current", 408, 288, 50715608, 5292272),
        ("grouped", 120, 0, 128980312, 5290280),
    ]:
        records = [
            item
            for item in evidence["observations"]
            if item["case"]["kind"] == "timed" and item["case"]["arm"] == arm
        ]
        assert len(records) == 120
        reads = [item["events"][-1] for item in records]
        assert sum(r["work"] for r in reads) == work
        assert sum(r["grouped"] for r in reads) == groups
        assert sum(r["physical_rows"] for r in reads) == rows
        assert sum(r["physical_bytes"] for r in reads) == 0
        assert sum(r["bytes_by_kind"]["processedInputBytes"] for r in reads) == processed
        for cell in summary["cells"]:
            subset = [
                item
                for item in records
                if all(item["case"][k] == cell[k] for k in ("source", "size", "shape"))
            ]
            assert len(subset) == 4
            times = [sum(e["ns"] for e in item["events"]) / 1e6 for item in subset]
            assert cell[arm]["including_checks_median_ms"] == round(median(times), 3)
            assert cell[arm]["memory_peak"] == max(j["events"][-1]["memory"] for j in subset)


def test_wrong_attribution_and_continuations_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    data = study.load()
    records = study._source_records()
    monkeypatch.setattr(study, "_source_records", lambda: records)
    records[0], records[1] = records[1], records[0]
    with pytest.raises(ValueError):
        study.audit(data)
    records[0], records[1] = records[1], records[0]
    records[3]["fetches"] = 1
    with pytest.raises(ValueError):
        study.audit(data)
