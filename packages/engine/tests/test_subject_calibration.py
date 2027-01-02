"""Never let focus hints drop any prior failure or give credit for another prompt."""

from trial import business_calibration, subject_calibration
from trial.suggestion_catalog import compact


def test_all_prior_positions_have_new_assessment_requests():
    jobs, _, prior = business_calibration.registered()
    scheduled, bodies, pins = subject_calibration.registered()
    assert jobs == scheduled
    assert len(bodies) == len(scheduled) == 39
    assert len(set(pins["order"])) == 36
    assert set(pins["order"]).isdisjoint(prior["order"])
    for j, b in zip(scheduled, bodies, strict=True):
        assert len(compact(b).encode()) <= 8500
        assert b["messages"][-1]["content"].endswith(j["question"])
        if j["index"] == 4:
            forms = b["response_schema"]["oneOf"]
            assert len(forms) == 1
            choices = forms[0]["properties"]["missing"]["enum"]
            assert "" in choices and len(choices) > 1
