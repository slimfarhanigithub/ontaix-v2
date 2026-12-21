"""Verify old answers and new near ties of signed totals without running Trino."""

import pytest

from trial.mean_study import controls, plans, populations, targets


@pytest.mark.parametrize("d", range(34, 41))
def test_new_signed_near_ties(d):
    assert [targets(d, s)["lower"] for s in range(60, 70)] == [13] * 4 + [0] * 6
    assert [targets(d, s)["higher"] for s in range(60, 70)] == [0] * 4 + [13] * 4 + [0] * 2
    assert targets(d, 68)["same"] == 9 and targets(d, 71)["lower"] == 32
    assert len(plans(d)) == (9 if d == 36 else 3)


@pytest.mark.parametrize("d,s", [(d, s) for d, s, _ in populations()])
def test_targets(d, s):
    assert set(targets(d, s)) == set(controls())


@pytest.mark.parametrize("d", [38, 39, 40])
def test_three_handlers(d):
    from trial.candidate_adapter import assess
    from trial.integer_requests import ARMS
    from trial.mean_preflight import examples

    by_name = {}
    for arm in ARMS:
        item = dict(arm=arm, domain=d, question="Compare exact conditional averages", skip=None)
        for p in examples(item):
            payload = dict(
                choices=[dict(message=dict(role="assistant", content=p.raw), finish_reason="stop")]
            )
            parsed = None if arm == "native" else dict(sql=p.raw)
            result = assess(item, payload, parsed, means=True)
            assert result.kind == p.kind and result.sql == p.expected
            by_name.setdefault(p.name, []).append(result.sql)
    assert len(by_name) == 3 and all(len(r) == 3 and len(set(r)) == 1 for r in by_name.values())
