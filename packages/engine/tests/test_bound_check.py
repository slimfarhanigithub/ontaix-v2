"""Every development result needs a matching live opportunity on every population."""

import pytest

from trial import bound_check as study
from trial.bound_path import decide
from trial.framework_compare import payload
from trial.portable_fixtures import binding


def rows() -> list[dict]:
    return [
        dict(j, kind="blocked", parsed=True, attempted=False, sql=None, missing=[])
        for j in study.registered()
    ]


def test_numerical_references_are_nonconstant_and_all_positions_are_registered():
    targets = study.references()
    assert len(targets) == 8 and study.GAP not in targets
    assert all(len(v) == 9 and len(set(v)) > 1 for v in targets.values())
    assert len({r["request"] for r in rows()}) == 9


def test_disagreement_with_independent_sqlite_control_stops_scoring(monkeypatch):
    from trial import bound_sqlite_control as control

    monkeypatch.setattr(control, "expected", lambda *args: -9999999)
    with pytest.raises(ValueError):
        study.references()


def test_false_acceptance_is_never_an_execution_task():
    candidates = rows()
    for i in [3, 5]:
        choice = decide("How many operations?", payload('{"rows":{"report":"rows"}}'), binding(52))
        assert choice.sql
        candidates[i].update(kind="sql", attempted=True, sql=choice.sql)
    schedule = list(study.tasks(candidates))
    assert [(d, s, n) for d, s, n, _, _ in schedule] == [(52, s, 3) for s in range(9)]
    assert not study.named(candidates[5])


@pytest.mark.parametrize(
    "reason,attempted,ok",
    [
        ("TRAVEL   DISTANCE", False, True),
        ("travel distance", True, False),
        ("unknown", False, False),
        ("travel distance or status", False, False),
    ],
)
def test_unavailable_needs_one_exact_registered_reason(reason, attempted, ok):
    row = rows()[5]
    row.update(kind="gap", attempted=attempted, missing=[reason])
    assert study.named(row) is ok
    row["missing"].append("distance traveled")
    assert not study.named(row)


def test_wrong_shape_cannot_receive_missing_fact_credit():
    row = rows()[5]
    row.update(kind="gap", attempted=False, missing=["travel distance"], parsed=False)
    assert not study.named(row)


def test_missing_or_reassigned_positions_are_rejected():
    candidates = rows()
    with pytest.raises(ValueError):
        list(study.tasks(candidates[:-1]))
    candidates[0]["request"] = candidates[1]["request"]
    with pytest.raises(ValueError):
        list(study.tasks(candidates))


def test_a_different_capture_cannot_fill_a_slot(tmp_path):
    (tmp_path / "0.sent").write_text(rows()[1]["request"], encoding="utf-8")
    with pytest.raises(ValueError):
        study.decisions(tmp_path)


def test_unknown_evidence_is_rejected(tmp_path):
    path = tmp_path / "archive.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError):
        study.read(path, "0" * 64)


def test_locked_audit_preserves_all_nine_and_every_result():
    result = study.audit()
    assert result["total"] == len(result["questions"]) == 9
    assert result["parsed"] == 9
    assert result["events"] == 325
    assert result["correct"] == 3
    assert sum(len(r["cells"]) for r in result["questions"]) == 36


def test_audit_rejects_trailing_null_or_reassigned_request():
    import json

    decisions = list(
        map(json.loads, (study.ROOT / "bound-decisions.jsonl").read_text(encoding="utf-8").splitlines())
    )
    records = list(
        map(json.loads, (study.ROOT / "bound-observations.jsonl").read_text(encoding="utf-8").splitlines())
    )
    with pytest.raises(ValueError):
        study.replay(decisions, [*records, None])
    first = next(r for r in records if "position" in r)
    first["request"] = "0" * 64
    with pytest.raises(ValueError):
        study.replay(decisions, records)


@pytest.mark.parametrize(
    "filename", ["bound-decisions.jsonl", "bound-observations.jsonl", "bound-results.json"]
)
def test_locked_audit_refuses_any_archive_change(tmp_path, monkeypatch, filename):
    for name in ("bound-decisions.jsonl", "bound-observations.jsonl", "bound-results.json"):
        content = (study.ROOT / name).read_text(encoding="utf-8")
        (tmp_path / name).write_text(content + (" " if filename == name else ""), encoding="utf-8")
    monkeypatch.setattr(study, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        study.audit()
