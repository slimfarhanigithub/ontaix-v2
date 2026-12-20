"""Independent checks for the catalog history experiment."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from trial import history_study as study
from trial import suggestion_catalog as catalog


def test_preparation_does_not_read_judgments_or_responses(monkeypatch: pytest.MonkeyPatch) -> None:
    read = Path.read_text

    def inspect(path: Path, *args, **kwargs) -> str:
        assert path.name not in {"calls.json", "labels.json"}
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", inspect)
    jobs = study.schedule(study.measure())
    assert len(jobs) == 72 and len({j["scope_sha256"] for j in jobs}) == 24
    assert Counter((j["arm"], j["history"]) for j in jobs) == {
        (arm, b): 12 for arm in catalog.ARMS for b in (False, True)
    }
    for i, job in enumerate(jobs):
        assert job["history"] is (i % 2 != (i // 2) % 2)
        other = jobs[-1 - i]
        assert job["reverse"] is (i >= 36)
        for key in ("arm", "history", "domain", "instruction", "question"):
            assert job[key] == other[key]
        assert job["documents"] == other["documents"][::-1]


def test_both_conditions_match_the_original_inputs_and_every_peer_sees_the_same_context() -> None:
    specs = json.loads((study.ROOT / "catalogs.json").read_text(encoding="utf-8"))
    data = json.loads((study.ROOT / "history.json").read_text(encoding="utf-8"))
    assert [s[:2] for s in specs] == [h[:2] for h in data] and len(data) == 96
    assert sum(s[2] for s in specs) == 40833
    assert Counter(d for d, _, _, _, n in data if n is None) == {d: 4 for d, *_ in specs}
    lookup = {(d, t): (o, p, n) for d, t, o, p, n in data}
    scopes = study.measure()
    jobs = study.schedule(scopes)
    for position, plain in enumerate(catalog.schedule(scopes)):
        pair = jobs[2 * position : 2 * position + 2]
        basic, extra = sorted(pair, key=lambda j: j["history"])
        assert basic == dict(plain, history=False)
        domain = plain["domain"]
        order = plain["reverse"]
        scope = scopes[domain, order]
        tables = sorted((r for r in specs if r[0] == domain), reverse=order)
        assert [(t.name, t.rows) for t in scope.tables] == [(r[1], r[2]) for r in tables]
        assert scope.sql_count == 32 and scope.ns > 0
        assert list(scope.native) == [i for i, r in enumerate(tables) if r[2] > 0]
        expected = []
        for line, table in zip(plain["documents"], scope.tables, strict=True):
            owner, producer, n = lookup[domain, table.name]
            count = "unknown" if n is None else n
            expected.append(
                f"{line} | owner {owner or 'unknown'} | producer {producer or 'unknown'}"
                f" | distinct readers in 30 days {count}"
            )
        assert extra == dict(
            plain, history=True, documents=expected, scope_sha256=catalog.digest(catalog.compact(expected))
        )


def test_original_assignments_are_reassembled_and_unknown_does_not_mean_negative() -> None:
    truth = study.labels()
    assert len(truth) == 96
    data = json.loads((study.ROOT / "history.json").read_text(encoding="utf-8"))
    hidden = Counter((d, truth[d, t]) for d, t, _, _, n in data if n is None)
    assert hidden == {(d, k): 2 for d, _ in truth for k in (0, 1)}
    specs = json.loads((study.ROOT / "catalogs.json").read_text(encoding="utf-8"))
    empty = {(d, truth[d, t]) for d, t, n, *_ in specs if n == 0}
    assert empty == set(hidden)


@pytest.fixture(scope="module")
def observed() -> dict[tuple[str, bool], catalog.Scope]:
    return study.measure()


@pytest.mark.parametrize(
    ("index", "field", "value"),
    [
        (0, "reverse", 0),
        (0, "sql", 31),
        (0, "ids", []),
        (1, "scope_sha256", "other"),
        (12, "history", 0),
        (12, "history", True),
        (13, "ns", 0),
        (13, "ns", 1),
        (12, "prompt_sha256", "wrong"),
        (12, "scope_sha256", "wrong"),
        (12, "at", "2026-12-01"),
        (13, "status", 500),
        (13, "index", False),
        (13, "input", False),
        (13, "cached", 12001),
        (13, "output", 801),
        (13, "model", "another"),
        (13, "ids", list(range(16))),
        (13, "failed", True),
        (13, "ids", [0] * 16),
        (13, "ids", [False]),
        (13, "extra", "detail"),
    ],
)
def test_changed_observation_is_rejected(observed: dict, index: int, field: str, value: object) -> None:
    events = study.load_calls()
    assert catalog.compact(events[index].get(field)) != catalog.compact(value)
    events[index][field] = value
    with pytest.raises(ValueError):
        study.audit(observed, events)


@pytest.mark.parametrize(
    "filename", ["labels.json", "history.json", "catalogs.json", "calls.json", "protocol.md"]
)
def test_locked_inputs(monkeypatch: pytest.MonkeyPatch, observed: dict, filename: str) -> None:
    read = Path.read_text

    def changed(path: Path, *args, **kwargs) -> str:
        return read(path, *args, **kwargs) + (" " if path.name == filename else "")

    monkeypatch.setattr(Path, "read_text", changed)
    with pytest.raises(ValueError):
        study.audit(observed, study.load_calls())


def test_no_scope_can_be_dropped_or_substituted(observed: dict) -> None:
    events = study.load_calls()
    with pytest.raises(ValueError):
        study.audit(observed, events[:-2])
    with pytest.raises(ValueError):
        study.audit(observed, events[:14] + events[12:14] + events[16:])
    with pytest.raises(ValueError):
        study.audit({key: observed[key[0], not key[1]] for key in observed}, events)


def test_scores_and_timing_against_independent_ordinal_counts(observed: dict) -> None:
    from statistics import median

    # Decode ordinals straight from the paired files, without the study's ranking or scoring helpers.
    specs = json.loads((study.ROOT / "catalogs.json").read_text(encoding="utf-8"))
    labels = json.loads((study.ROOT / "labels.json").read_text(encoding="utf-8"))
    wanted = {(d, t) for d, t, label, _ in labels if label}
    unknown = {
        (d, t)
        for d, t, _, _, n in json.loads((study.ROOT / "history.json").read_text(encoding="utf-8"))
        if n is None
    }
    zero = {(d, t) for d, t, n, *_ in specs if n == 0}
    assert (len(wanted), len(wanted & zero), len(wanted & unknown)) == (48, 6, 12)
    events = study.load_calls()
    summary = study.summary(study.audit(observed, events))
    assert summary["schema"]["native"] == summary["history"]["native"]
    assert summary["schema"]["native"]["sensitivity"] == {4: 23, 6: 36, 8: 48}
    expected = {"candidate": (68, 69, 14, 13), "langchain": (64, 65, 18, 17), "llamaindex": (69, 68, 10, 11)}
    for arm, (plain, history, gained, lost) in expected.items():
        seen = []
        for flag, condition, total in ((False, "schema", plain), (True, "history", history)):
            pairs = [
                (s, e)
                for s, e in zip(events[12::2], events[13::2], strict=True)
                if s["arm"] == arm and s["history"] is flag
            ]
            assert len(pairs) == 12
            slots = []
            for start, end in pairs:
                domain = start["domain"]
                order = start["reverse"]
                names = sorted([t for d, t, *_ in specs if d == domain], reverse=order)
                for pos, idx in enumerate(end["ids"][:8]):
                    slots.append((pos, (domain, names[idx]), order))
            report = summary[condition][arm]
            assert report["sensitivity"] == {
                k: sum(t in wanted for i, t, _ in slots if i < k) for k in (4, 6, 8)
            }
            correct = {(t, b) for i, t, b in slots if i < 6 and t in wanted}
            chosen = {t for t, b in correct}
            seen.append(correct)
            assert len(correct) == total
            assert report["incorrect"] == 72 - total
            assert report["missed"] == 96 - total
            assert report["failed"] == report["vacant"] == 0
            assert report["distinct_hits"] == len(chosen)
            assert report["distinct_empty"] == len(chosen & zero)
            assert report["unknown_hits"] == sum(t in unknown for t, _ in correct)
            assert report["orders"] == [sum(b is flag for _, b in correct) for flag in (False, True)]
            times = [e["ns"] / 1e6 for _, e in pairs]
            assert report["median_ms"] == round(median(times), 2)
            assert report["p95_ms"] == round(max(times), 2)
            assert report["eur"] == round(
                sum((e["input"] * 2.187685 + e["output"] * 10.938426) / 1e6 for _, e in pairs), 6
            )
        evidence = summary["comparison"][arm]
        assert evidence["gained"] == len(seen[1] - seen[0]) == gained
        assert evidence["lost"] == len(seen[0] - seen[1]) == lost
        assert not evidence["advance"] and not evidence["checks"]["both_orders"]
        assert not evidence["checks"]["domains"]
    assert summary["comparison"]["candidate"]["lost_empty"] == [("ferry_passage", "claims_in")]
