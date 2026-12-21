"""Known-question transfer tests. Nothing here executes model SQL or calls a model."""

import json


def test_gap_fixture_changes_when_runs_are_merged_or_split():
    from datetime import date, timedelta

    from trial.effort_orchard import orchard
    from trial.effort_transfer import references, sample

    (rows,), _ = sample(32, 1)
    assert references(32, 1)[0] == 32
    # Compress every visit onto a single day. This eliminates the run boundaries.
    merged = [(*row[:2], "2024-01-01", *row[3:]) for row in rows]
    assert orchard(merged)[0] != 32
    # Moving each distinct date far apart means even adjacent dates split runs.
    dates = {
        day: (date(2000, 1, 1) + timedelta(days=i * 20)).isoformat()
        for i, day in enumerate(sorted({r[2] for r in rows}))
    }
    split = [(*row[:2], dates[row[2]], *row[3:]) for row in rows]
    assert orchard(split)[0] != 32


def test_scope_review_covers_earlier_attempts_without_losing_accepted_drafts():
    from trial.effort_transfer import ROOT
    from trial.scope_replay import report

    actual = report()
    assert sum(r["counts"]["questions"] for r in actual.values()) == 124
    assert sum(r["counts"]["stopped_before_model"] for r in actual.values()) == 4
    assert not any(r["lost"] for r in actual.values())
    assert actual == json.loads((ROOT / "scope.json").read_text(encoding="utf-8"))


def test_all_transfer_observations_and_controls_replay_separately():
    from trial.effort_transfer import ROOT, report

    data = report()
    assert data["ms"]["count"] == 328 and data["partial"]["ms"]["count"] == 111
    assert data["sizes"]["32-0"] == [0] and data["sizes"]["33-0"] == [4, 0]
    assert data["exact"]["control"] == 2
    assert all(
        len(v["observed"]) == (8 if label == "control" else 4)
        for label, group in data["results"].items()
        for v in group.values()
    )
    assert sum(map(len, data["results"].values())) == 80
    assert data == json.loads((ROOT / "transfer.json").read_text(encoding="utf-8"))


def test_empty_sum_controls_match_without_modifying_model_replies():
    from trial.empty_controls import report

    evidence = report()
    assert evidence["ms"]["count"] == 24
    assert all(len(v) == 8 and v[0] == 0 for v in evidence["values"].values())
