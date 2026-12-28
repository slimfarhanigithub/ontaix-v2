"""Audit the fixed-width comparison without database or provider services."""

from __future__ import annotations

from collections import Counter

import pytest

from trial import profile_width as study
from trial.width_reference import FIELDS, LEVELS, SIZES, WIDTHS, reference


def test_independent_inputs_span_boundary_and_nulls() -> None:
    ids = set()
    for size in SIZES:
        for width in WIDTHS:
            for level in LEVELS:
                ids.add(study.identity(size, width, level))
                for i, groups in enumerate(reference(size, width, level)):
                    step = [17, 19, 20, 21, 22, 23, 24, 25][i]
                    assert sum(n for _, n in groups) == size - (size + step - 1) // step
                    if i >= 2:
                        assert len(groups) == (12 if i < level + 2 else 13)
                        assert all(len(v.encode("ascii")) == width for v, n in groups)
                    if i == 1:
                        assert max(int(v) for v, n in groups) == 9007199254740995
    assert len(ids) == 12


def test_eligible_probes_reconcile_and_balance_both_sources() -> None:
    jobs = study.schedule()
    assert len(jobs) == 474
    assert Counter(j["kind"] for j in jobs) == {"inventory": 24, "timed": 432, "warm": 6, "stale": 12}
    orders: dict[tuple, set] = dict()
    eligible = [f for f, k in FIELDS]
    for j in jobs:
        names = eligible[: j["level"] + 2]
        if j["kind"] == "inventory":
            assert len(j["rows"]) == 1 and len(j["rows"][0]) == 17
            continue
        if j["kind"] == "stale":
            names = [k for k in names if k not in {"line_id", "bay"}]
        assert {r[0] for r in j["rows"]} == set(names)
        for k in eligible[j["level"] + 2 :]:
            assert ('"' + k + '"') not in j["sql"]
    timed = [j for j in jobs if j["kind"] == "timed"]
    for ix in range(0, len(timed), 3):
        data = timed[ix : ix + 3]
        assert data[0]["rows"] == data[1]["rows"] == data[2]["rows"]
        cell = {(j["source"], j["size"], j["width"], j["level"]) for j in data}
        assert len(cell) == 1
        orders.setdefault(cell.pop(), set()).add(tuple(j["arm"] for j in data))
    assert len(orders) == 24 and all(len(o) == 6 for o in orders.values())


def test_undeclared_size_or_width_does_not_name_a_physical_table() -> None:
    for values in [(13017, 12, 6), (13017, 8, 7), (100, 96, 2), (13017, 8, 2.0)]:
        with pytest.raises(ValueError):
            study.identity(*values)


def test_decision_rejects_ties_uncertain_bytes_and_either_memory_regression() -> None:
    from trial.width_score import failures

    base = dict(work=8, total=1000, traffic=500, memory=42, phase_peak=65, uncertain=10)
    candidate = dict(base, work=3, total=999, traffic=490)
    assert failures(base, candidate, 4) == []
    for field, value, reason in [
        ("work", 8, "work"),
        ("total", 1000, "time"),
        ("traffic", 491, "bytes"),
        ("memory", 43, "read_peak"),
        ("phase_peak", 66, "all_peak"),
    ]:
        assert failures(base, dict(candidate, **{field: value}), 4) == [reason]
    assert failures(base, candidate, 3) == ["wins"]


def test_replay_rejects_missing_sources_scope_errors_or_changed_results() -> None:
    from copy import deepcopy

    from trial import width_score as score

    events = score.load()
    assert len(events) == 1422
    for i, k, v in [
        (0, "phase", "read"),
        (1, "user", "t001_setup"),
        (2, "inputs", []),
        (2, "rows", []),
        (3, "event", events[0]["event"]),
        (0, "stream", [-1, 0, 0, 0, 0]),
    ]:
        copies = events.copy()
        copies[i] = dict(events[i], **{k: v})
        with pytest.raises(ValueError):
            score.audit(copies)
    for k, v in [("size", 13017), ("fields", ["invented"]), ("source", "wms")]:
        copies = events.copy()
        copies[2] = deepcopy(events[2])
        copies[2]["tags"][0][k] = v
        with pytest.raises(ValueError):
            score.audit(copies)


def test_all_cells_require_independent_verification_and_complete_coverage() -> None:
    from itertools import product

    from trial.width_score import audit, compare, load, qualifies

    events = load()
    observed = audit(events)
    assert len(observed) == 474 and len({e["event"] for e in events}) == 1422
    assert sum(len(s["missed"]) + len(s["spurious"]) for s in observed) == 0
    cells = compare(observed)
    assert len(cells) == 48
    assert sum(not s["failures"] for s in cells) == 16
    for arm, level in product(("grouped", "split"), LEVELS):
        group = [s for s in cells if s["arm"] == arm and s["level"] == level]
        assert len(group) == 8
        clear = [dict(r, failures=[]) for r in group]
        assert qualifies(clear, arm, level)
        assert not qualifies(clear[:-1], arm, level)
        assert not qualifies(clear[:-1] + clear[:1], arm, level)
        assert not qualifies(clear[:-1] + [dict(clear[-1], failures=["bytes"])], arm, level)
    assert [
        (a, level) for a, level in product(("grouped", "split"), LEVELS) if qualifies(cells, a, level)
    ] == []
