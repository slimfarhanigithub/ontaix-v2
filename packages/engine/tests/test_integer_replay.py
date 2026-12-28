"""Verify the frozen primary and repeat studies using the archived evidence only."""

import json
import re
from hashlib import sha256
from pathlib import Path

import pytest

from trial import integer_score as score
from trial.integer_requests import ROOT


def test_scorer_was_frozen_before_dispatch():
    original = Path(score.__file__).read_text(encoding="utf-8")
    unpinned, n = re.subn(
        r'^(MANIFEST|CALLS|READS) = "[a-f0-9]{64}"$',
        r'\1 = "TBD_\1"',
        original,
        flags=re.MULTILINE,
    )
    assert n == 3
    assert sha256(unpinned.encode()).hexdigest() == score.manifest()["scorer_with_TBD_pins"]


@pytest.mark.parametrize(
    ("rows", "result"),
    [
        ([[0]], "correct"),
        ([[1]], "wrong_number"),
        ([[None]], "null"),
        ([[False]], "shape"),
        ([["0"]], "shape"),
        ([[0.01]], "shape"),
        ([[0, 0]], "shape"),
        ([[0], [0]], "shape"),
        ([], "shape"),
    ],
)
def test_one_exact_integral_cell_only(rows, result):
    assert score.numeric(rows, 0) == result


@pytest.mark.parametrize("i", [0, 5])
def test_one_wrong_or_null_cell_disqualifies_a_question(i):
    job = dict(domain=38, id="38-00")
    evidence = [dict(rows=[[v]], audit=[dict(ns=1, error=None)]) for v in score.answers(job)]
    proposals = [dict(sql="SELECT 0")] * 6

    def outcome():
        return score.grade(job, {}, evidence, proposals)["verdict"]

    assert outcome() == "correct"
    evidence[i]["rows"][0][0] += 1
    assert outcome() == "wrong_number"
    evidence[i]["rows"] = [[None]]
    assert outcome() == "null"


def test_competing_attempt_overrides_even_a_named_refusal():
    j = dict(domain=40, id="40-10", skip=None)
    assert score.gap(j, dict(attempted=True), {"gap": ["Museum"]}) == "false_acceptance"
    assert score.gap(j, dict(attempted=False), {"gap": ["Museum"]}) == "correct_gap"
    assert score.gap(j, dict(attempted=False), {"gap": ["unknown"]}) == "wrong_gap"


def test_all_qualification_gates():
    native = dict(
        correct=25,
        supported=27,
        unsupported=6,
        gap_verdicts=dict(correct_gap=6),
        wrong_or_invalid=0,
        false_acceptances=[],
    )
    first = dict(native=native, langchain=dict(correct=24), llamaindex=dict(correct=23))
    sample = dict(native=dict(supported=3, unsupported=0, wrong_or_invalid=0, false_acceptances=[]))
    assert score.qualifies(first, sample)
    for k, v in (
        ("supported", 26),
        ("correct", 24),
        ("wrong_or_invalid", 1),
        ("false_acceptances", ["x"]),
        ("gap_verdicts", {"correct_gap": 5}),
    ):
        assert not score.qualifies(dict(first, native={**native, k: v}), sample)
    for arm in ("langchain", "llamaindex"):
        assert not score.qualifies({**first, arm: dict(correct=25)}, sample)
    assert not score.qualifies(first, dict(native=dict(sample["native"], wrong_or_invalid=1)))


def test_closed_study_offline():
    rows, meters = score.replay(peers=False)
    assert len(rows) == 108 and meters["requests"] == 102 and meters["prechecked"] == 6
    assert meters["eur"] <= meters["peak"] <= 0.84 and meters["series_eur"] <= 11.15
    assert meters["events"] == 2017 and meters["reads"] == 504
    unavailable = [r for r in rows if not r["supported"]]
    assert len(unavailable) == 18 and all(not r["values"] and not r["read_ms"] for r in unavailable)
    summary = score.report(rows, meters)
    assert {arm: item["correct"] for arm, item in summary["first"].items()} == {
        "native": 25,
        "langchain": 25,
        "llamaindex": 25,
    }
    assert summary["qualifies"] is False
    assert json.loads(json.dumps(summary, allow_nan=False)) == json.loads(
        (ROOT / "results.json").read_text(encoding="utf-8")
    )
