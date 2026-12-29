"""Prospective CPU generation protocol. No runtime or service is required for these checks."""

from collections import Counter

import pytest

from trial.framework_compare import payload
from trial.local_generation import ARMS, schedule, templates, validate


def test_order_and_inputs():
    jobs = schedule()
    assert len(jobs) == 60
    assert Counter(j["arm"] for j in jobs) == dict.fromkeys(ARMS, 12)
    assert len({(j["domain"], j["index"], j["arm"], j["repeat"]) for j in jobs}) == 60
    assert all(j["index"] == 1 for j in jobs[45:])
    assert all(not j["skip"] and j["repeat"] == (i >= 45) for i, j in enumerate(jobs))
    assert len({j["question"] for j in jobs}) == 9
    assert len({j["arm"] for j in jobs[::5]}) == 5
    with pytest.raises(ValueError):
        templates([dict(jobs[0], question="changed")], {})


def test_refuse_over_budget_or_cached():
    p = payload("REFUSE: fee")
    p["usage"] = dict(
        completion_tokens=10, prompt_tokens=100, total_tokens=110, prompt_tokens_details=dict(cached_tokens=0)
    )
    validate(p)
    for changes in (
        dict(completion_tokens=513, total_tokens=613),
        dict(prompt_tokens_details={"cached_tokens": 1}),
        dict(total_tokens=5),
    ):
        with pytest.raises(ValueError):
            validate(dict(p, usage={**p["usage"], **changes}))


def test_fractional_timings_survive_capture_without_rounding():
    import json

    from ontaix_engine.provider_json import decode_response
    from trial.local_generation import encode

    reply = decode_response('{"timings":{"elapsed":134.56123456789123456},"content":"value 5"}')
    assert json.loads(encode(reply)) == {
        "timings": {"elapsed": "134.56123456789123456"},
        "content": "value 5",
    }
    with pytest.raises(TypeError):
        encode({"invalid": object()})
