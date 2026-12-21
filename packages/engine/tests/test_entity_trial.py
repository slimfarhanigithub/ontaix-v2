"""Verify numerical agreement on old and new synthetic populations."""

from ontaix_engine.analytics.entity_measures import options
from trial.entity_trial import fixture, matrix, reference
from trial.integer_requests import DOMAINS, binding


def test_target_cross_checks_and_preflight_never_drop_an_operation():
    cells = list(matrix())
    assert len({(d, seed, k) for d, seed, k, _, _ in cells}) == 350
    assert {n for _, seed, _, _, n in cells if seed == 0} == {0}
    assert min(n for _, seed, _, _, n in cells if seed >= 8) < 0


def test_input_order_cannot_choose_a_different_amount():
    for d in DOMAINS:
        for i in range(10):
            scoped, _ = fixture(d, i)
            other = tuple(list(reversed(t)) for t in scoped)
            for plan, _ in options(binding(d)).values():
                assert reference(scoped, plan) == reference(other, plan)


def test_all_audited_measures_and_both_failed_operations_have_fresh_matches():
    from trial.entity_trial import audit

    result = audit()
    assert result["events"] == 1531
    assert len(result["cells"]) == 350
    assert all(x["verdict"] == "correct" for x in result["cells"])
    for d, key in [(39, "after"), (40, "max:H")]:
        at_issue = [r for r in result["cells"] if r["domain"] == d and r["choice"] == key]
        assert [x["seed"] for x in at_issue] == list(range(10))
