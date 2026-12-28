"""Verify the frozen paired result, including zero primary vectors and failed witnesses."""

import json

import pytest

from trial import paired_replay as replay
from trial.paired_screen import evaluate


@pytest.fixture(scope="module")
def result():
    return replay.audit()


def test_preserve_all_five_scores_and_evidence_of_repeated_errors(result):
    main, extra = result
    summary = evaluate(main, extra)
    assert not summary["qualifies"]
    assert len(main["cases"]) == 90 and len(extra["cells"]) == 18
    assert (main["events"], extra["events"]) == (833, 98)
    assert (main["actual_reads"], extra["actual_reads"]) == (144, 16)
    assert (main["populations"], extra["populations"]) == (24, 3)
    for arm, expected in {
        "native": (0, 0, 0, 0, 0),
        "langchain": (1, 1, 3, 7, 15),
        "llamaindex": (1, 1, 3, 7, 30),
        "haystack": (3, 2, 3, 0, 15),
        "pydantic_ai": (3, 2, 3, 0, 15),
    }.items():
        record = summary["arms"][arm]
        assert (
            tuple(
                record[k]
                for k in (
                    "correct",
                    "including_witness",
                    "false_acceptances",
                    "wrong_repeat",
                    "wrong_figures",
                )
            )
            == expected
        )
        assert main["arms"][arm]["repeat_text"] == main["arms"][arm]["repeat_status_and_values"] == 3
        assert main["arms"][arm]["correct_twice"] == 0


def test_all_zero_primary_vector_requires_diagnostic_reporting(result):
    primary, extra = result
    for arm in ("haystack", "pydantic_ai"):
        initial = next(c for c in primary["cases"] if (c["arm"], c["domain"], c["index"]) == (arm, 51, 0))
        assert initial["status"] == "correct"
        assert [p["observed"] for p in initial["populations"]] == [0] * 8
        other = next(c for c in extra["cells"] if (c["arm"], c["domain"], c["index"]) == (arm, 51, 0))
        assert (other["status"], other["observed"], other["expected"]) == ("wrong_number", 0, 20)


def test_no_query_on_missing_fact_even_when_the_authorizer_would_allow_it(result):
    primary, extra = result
    gaps = [c for c in primary["cases"] if c["index"] == 4]
    assert len(gaps) == 15 and sum(c["kind"] == "sql" for c in gaps) == 8
    assert all(not c["populations"] for c in gaps)
    assert all(c["index"] != 4 for c in extra["cells"])


def test_a_moved_read_invalidates_the_audit():
    raw = (replay.ROOT / "decisions.jsonl").read_text(encoding="utf-8")
    events = list(
        map(json.loads, (replay.ROOT / "observations.jsonl").read_text(encoding="utf-8").splitlines())
    )
    first = next(r for r in events if "position" in r)
    first["position"] += 1
    with pytest.raises(ValueError):
        replay.reproduce(raw, replay.PINS["decisions.jsonl"], events, replay.SPLIT)
