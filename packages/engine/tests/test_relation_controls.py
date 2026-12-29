"""Known-question development checks. No model is run or credited."""

import pytest

from trial import relation_controls as controls
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.relation_path import decide


def test_admission_keeps_all_originals_and_excludes_all_unavailable_facts():
    rows = controls.schedule()
    assert len(rows) == 270
    assert {row[:2] for row in rows} == {(d, s) for d in (51, 52, 53) for s in range(19)}
    assert len({item["job"] for *_, item in rows}) == 30
    assert all(type(item["expected"]) is int for *_, item in rows)


def test_control_identities_are_distinct():
    for d in (51, 52, 53):
        sets = [controls.fixture(d, s)[0] for s in range(19)]
        assert sets[0] == sets[10]
        assert all(sets[i] != sets[10 + i] for i in range(1, 8))
        assert sets[8] != sets[9] != sets[18]


@pytest.mark.parametrize(
    ("d", "index", "name", "expected"),
    [
        (51, 4, "customer_id", ("customer id",)),
        (53, 4, "field_technician_id", ("field technician id",)),
        (52, 4, "request_day", ()),
        (52, 4, "approval from a regional manager", ("approval from a regional manager",)),
        (51, 0, "credits", ()),
        (53, 0, "reading_count", ()),
    ],
)
def test_known_reason_spellings_are_checked_against_unresolved_terms(d, index, name, expected):
    from trial.semantic_inputs import registered

    jobs, _ = registered()
    q = next(j["question"] for j in jobs if j["domain"] == d and j["index"] == index)
    result = decide(q, payload('{"missing":"' + name + '"}'), binding(d))
    assert not result.sql and result.missing == expected


PIN = "1c3d44d56d4a3b7f1bbd738e9b712342a1fa7032c2ab281136c5e9a542cd1ca7"


def archive():
    from trial.portable_truth import BASE

    return (BASE / "docs/trials/T-001/relational-clauses/controls.jsonl").read_text(encoding="utf-8")


def test_closed_controls_recompile_both_plans_and_match_each_value():
    assert controls.verify(archive(), PIN) == {
        "events": 1723,
        "populations": 57,
        "outcomes": {"correct": 270},
    }


def test_unbound_tail_must_fail_even_if_null(monkeypatch):
    raw = archive().splitlines()[0] + "\nnull\n{}\n"
    monkeypatch.setattr(controls, "schedule", lambda: [])
    with pytest.raises(ValueError):
        controls.verify(raw, controls._sha(raw))


@pytest.mark.parametrize("line", [1, 2])
def test_unbound_events_in_setup_or_read_fail_even_if_repinned(line):
    import json

    rows = archive().splitlines()
    item = json.loads(rows[line])
    item["audit"].extend([None, item["audit"][0]])
    rows[line] = json.dumps(item)
    raw = "\n".join(rows) + "\n"
    with pytest.raises(ValueError):
        controls.verify(raw, controls._sha(raw))


def test_independent_language_diagnostic_reproduces_its_recorded_failure():
    """Reproduce the rejection of this frozen planner. No score or inference."""
    import json
    from pathlib import Path

    from trial.grounded_five import _locked
    from trial.portable_truth import BASE
    from trial.relation_path import request

    root = BASE / "docs/trials/T-001/relational-clauses"
    registration = (root / "language-registration.json").read_text(encoding="utf-8")
    questions = (root / "language-questions.json").read_text(encoding="utf-8")
    assert controls._sha(registration) == "8f093f75e0fa488e3147fad98acbd1d7f12e29bcbaf31a0e276409d269713ee4"
    assert controls._sha(questions) == "e956c5ec65b43a3814a1a46bc8bd2b9410ae632626643994b33477c7c356b135"
    lock = json.loads(registration)
    for name, pin in lock["source"].items():
        source = Path(controls.__file__).with_name(name)
        data = source.read_text(encoding="utf-8")
        if name == "relation_controls.py":
            # The replay helper's row type check was split for static narrowing
            # after registration. Reconstruct the frozen spelling for its pin.
            data = data.replace(
                "        if type(row) is not dict:\n"
                '            raise ValueError("Missing or malformed event")\n'
                '        require(type(row.get("audit")) is list)',
                '        require(type(row) is dict and type(row.get("audit")) is list)',
            )
        assert controls._sha(data) == pin
    rows = json.loads(questions)
    assert len({r["question"] for r in rows}) == 21
    assert [(r["domain"], r["index"], r["variant"]) for r in rows] == [
        (d, i, v) for d in lock["domains"] for i, v in lock["ordered"]
    ]
    for row in rows:
        q, r = row["question"], binding(row["domain"])
        body = _locked(request(q, r))
        assert "accept" not in str(body["response_schema"])
        result = decide(q, payload('{"accept":true}'), r)
        assert result.attempted and result.sql is None and not result.missing
