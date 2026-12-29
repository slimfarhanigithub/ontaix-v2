"""Reproduce the two complete development banks, repeats and decision."""

import json

import pytest

from trial import mention_replay as replay


@pytest.fixture(scope="module")
def records():
    return replay.decisions()


def test_development_includes_rejected_selections_and_all_repeats(records):
    assert len(records) == 39
    assert {i for i, r in enumerate(records) if r["kind"] == "sql"} == {4, 19, 23, 33, 36, 38}
    assert all(r["kind"] == "blocked" and r["attempted"] for r in records if r["index"] == 4)
    for r in records[-3:]:
        assert r["repeat"]
        prior = next(p for p in records[21:36] if (p["domain"], p["index"]) == (r["domain"], r["index"]))
        assert r["text_sha"] == prior["text_sha"] and r["status"] == prior["status"]


def test_reproduction_includes_all_nine_populations_per_admission(records):
    result = replay.observations(records)
    assert result["events"] == 379 and result["populations"] == 18
    assert len(result["cells"]) == 54
    assert result["correct"] == [4, 19, 23, 33, 36, 38]
    assert replay.evaluate(records, result) == dict(
        calculations=4,
        refusals=0,
        wording_calculations=2,
        wording_refusals=0,
        wrong=0,
        false_acceptances=6,
        advance=False,
    )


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


def test_replayed_approval_must_agree_with_selected_output(tmp_path, monkeypatch):
    raw = (replay.ROOT / "decisions.jsonl").read_text(encoding="utf-8")
    requests = (replay.ROOT / "requests.json").read_text(encoding="utf-8")
    lines = raw.splitlines()
    record = json.loads(lines[4])
    record["report"] = "cents"
    lines[4] = json.dumps(record)
    data = "\n".join(lines) + "\n"
    (tmp_path / "requests.json").write_text(requests, encoding="utf-8")
    (tmp_path / "decisions.jsonl").write_text(data, encoding="utf-8")
    monkeypatch.setattr(replay, "ROOT", tmp_path)
    monkeypatch.setattr(replay, "DECISIONS", replay._sha(data))
    with pytest.raises(ValueError):
        replay.decisions()
