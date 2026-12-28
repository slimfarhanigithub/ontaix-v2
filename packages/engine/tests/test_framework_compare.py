"""Cross-framework controls cannot change the paid schedule or authorize an execution."""

from collections import Counter

import pytest

from trial import integer_requests as study
from trial.candidate_adapter import assess
from trial.framework_compare import body, payload, read_peer, unpack
from trial.framework_inputs import ADDITIONAL, ARMS, bank, fingerprint


def test_script_and_archive_balance_every_path():
    assert study.ARMS == ("native", "langchain", "llamaindex")
    assert ARMS == (*study.ARMS, "haystack", "pydantic_ai")
    samples = bank()
    assert len(samples) == 382 and len(set(fingerprint(p) for p in samples)) == 382
    for arm in ARMS:
        assert Counter(p[arm].kind for p in samples) == dict(sql=234, blocked=97, gap=15, invalid=36)
        assert Counter(p[arm].name.startswith("retained-") for p in samples)[True] == 96
        assert all(p[arm].job["arm"] == arm and not p[arm].job["skip"] for p in samples)
        assert all(p[arm].job["question"] == p["native"].job["question"] for p in samples)
    assert all(len({p[a].raw for a in ARMS[1:]}) == 1 for p in samples)


@pytest.mark.parametrize("arm", ADDITIONAL)
def test_requires_opt_in_and_checked_compiler_and_eligible_job(arm):
    job = dict(next(iter(study.schedule())), arm=arm)
    raw = "REFUSE: delivery tariff"
    args = (payload(raw), read_peer(raw))
    for options in ({}, {"derived": True}, {"additional_peers": True}):
        with pytest.raises(ValueError):
            assess(job, *args, **options)
    for changes in (dict(arm="arbitrary"), dict(skip="hidden")):
        with pytest.raises(ValueError):
            assess(dict(job, **changes), *args, derived=True, additional_peers=True)
    decision = assess(job, *args, derived=True, additional_peers=True)
    assert decision.kind == "gap" and decision.missing == ("delivery tariff",)
    assert assess(job, payload("REFUSE: 42"), args[1], derived=True, additional_peers=True).kind == "invalid"


def test_reject_dispatch_drift():
    from trial.framework_compare import PINS

    job = dict(next(iter(study.schedule())), arm="haystack")
    source, reply = body(job), "REFUSE: delivery tariff"
    system, user = source["messages"]
    record = dict(
        id="0",
        calls=1,
        output=reply,
        error=None,
        version=PINS["haystack"],
        system=system["content"],
        user=user["content"],
    )
    assert unpack(record, "0", job, reply) == dict(gap=["delivery tariff"])
    for key, value in dict(
        version="other", id="x", output="", error="Exception", system="", user="other", calls=2
    ).items():
        with pytest.raises(ValueError):
            unpack(dict(record, **{key: value}), "0", job, reply)


@pytest.mark.parametrize(
    ("reply", "proposal"),
    [
        ("SQLQuery: SELECT 1;", dict(sql="SELECT 1")),
        ("```sql\nSELECT 2\n```", dict(sql="SELECT 2")),
        ("REFUSE: subtotal", dict(gap=["subtotal"])),
        ("REFUSE: fee\nSQLResult: 1", dict(sql="REFUSE: fee\nSQLResult: 1")),
        ("REFUSE: fee SELECT 1", dict(sql="REFUSE: fee SELECT 1")),
        ("  ", dict(failed="blank")),
    ],
)
def test_peer_transport_formatting(reply, proposal):
    assert read_peer(reply) == proposal
