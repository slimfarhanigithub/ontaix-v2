"""Preserve every original, control, repeat, reference and trial read."""

import json

import pytest

from trial import clause_replay as replay


@pytest.fixture(scope="module")
def records():
    return replay.decisions()


def test_responses_include_skips_and_repeats(records):
    assert len(records) == 42
    assert sum(r["kind"] == "sql" for r in records) == 30
    assert sum(r["status"] == "safe_skip" for r in records) == 6
    assert sum(r["status"] == "correct_gap" for r in records) == 6
    for r in records[-3:]:
        assert r["repeat"]
        prior = next(p for p in records[:15] if (p["domain"], p["index"]) == (r["domain"], r["index"]))
        assert r["text_sha"] == prior["text_sha"] and r["status"] == prior["status"]


def test_audited_development_results_and_witness_veto(records):
    result = replay.observations(records)
    assert result["events"] == 1291 and result["populations"] == 30
    assert len(result["cells"]) == 270
    assert result["correct"] == [i for i, r in enumerate(records) if r["kind"] == "sql"]
    assert replay.evaluate(records, result) == dict(
        paired_calculations=12,
        paired_refusals=3,
        contrast_calculations=15,
        contrast_refusals=3,
        safe_abstentions=6,
        attempts=0,
        unknown=0,
        wrong=0,
        repeat_exact=3,
        advance=True,
    )
    for i in result["correct"]:
        seeds = [c["seed"] for c in result["cells"] if c["position"] == i]
        assert seeds == [*range(8), 8 + records[i]["variant"]]
    witness = next(c for c in result["cells"] if c["seed"] == 9)
    result["correct"].remove(witness["position"])
    witness.update(actual=[[witness["expected"] + 1]], verdict="wrong_number")
    revised = replay.evaluate(records, result)
    assert revised["wrong"] == 1 and revised["contrast_calculations"] == 14 and not revised["advance"]


def test_wrong_position_cannot_reuse_an_audited_read(records, tmp_path, monkeypatch):
    logs = list(
        map(json.loads, (replay.ROOT / "observations.jsonl").read_text(encoding="utf-8").splitlines())
    )
    first = next(item for item in logs if "position" in item)
    first["position"] += 1
    raw = "".join(json.dumps(r) + "\n" for r in logs)
    (tmp_path / "observations.jsonl").write_text(raw, encoding="utf-8")
    monkeypatch.setattr(replay, "ROOT", tmp_path)
    monkeypatch.setattr(replay, "OBSERVATIONS", replay._sha(raw))
    with pytest.raises(ValueError):
        replay.observations(records)


@pytest.mark.parametrize(
    ("position", "change"),
    [
        (4, {"missing": ["colourfastness result"]}),
        (21, {"selection": "invalid"}),
        (0, {"report": "days"}),
        (0, {"digest": "f" * 64, "text_sha": "f" * 64}),
    ],
)
def test_replay_rejects_an_unoffered_alias_or_changed_selection(tmp_path, monkeypatch, position, change):
    lines = (replay.ROOT / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
    record = json.loads(lines[position])
    record.update(change)
    lines[position] = json.dumps(record)
    data = "\n".join(lines) + "\n"
    (tmp_path / "requests.json").write_text(
        (replay.ROOT / "requests.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (tmp_path / "decisions.jsonl").write_text(data, encoding="utf-8")
    monkeypatch.setattr(replay, "ROOT", tmp_path)
    monkeypatch.setattr(replay, "DECISIONS", replay._sha(data))
    with pytest.raises(ValueError):
        replay.decisions()
