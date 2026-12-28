"""Independent replay of scored and adversarial answer populations, with no hosted calls."""

import pytest

from trial.end_replay import inputs, population, targets


def test_references_agree_on_all_original_and_additional_populations():
    bank, gaps = inputs()
    assert len(bank) == 15 and len(gaps) == 3
    normal = targets(False)
    extra = targets(True)
    assert len(normal) == 72 and len(extra) == 24 and not set(normal) & set(extra)
    for (_, _, seed), (left, right) in {**normal, **extra}.items():
        assert type(left) is type(right) is int and left == right
        if not seed:
            assert left == 0
    assert len({tuple(normal[d, i, s][0] for s in range(6)) for d in (38, 39, 40) for i in range(4)}) == 12
    with pytest.raises(ValueError):
        population(38, 8)


def test_extra_inputs_distinguish_tie_breaks_duplicates_and_denied_rows():
    for seed in (6, 7):
        (steps,), _ = population(38, seed)
        assert not any(r[7] == "Cobalt" for r in steps)
        assert sum(r[3] in ("R", "W") and r[1] == 1 and r[7] in ("Alto", "Indigo") for r in steps) >= 2
        (parents, entries), _ = population(39, seed)
        assert len({r[2] for r in parents if r[0] in (1, 2)}) == 1
        assert all(r[1] < 910 and r[7] != "Calder" for r in entries)
        assert {r[0] for r in parents} - {r[1] for r in entries} >= {5, 6}
        (sessions,), _ = population(40, seed)
        assert not any(r[7] == "Museum" for r in sessions)
        assert len({r[2] for r in sessions if r[1] == seed - 5 and r[3] == "T"}) >= 2
        assert len([r for r in sessions if r[1] == seed - 5 and r[3] == "H"]) >= 3


def test_one_correct_request_hash_cannot_replace_the_other_opportunities():
    from trial.end_replay import requests, verify_requests

    pins = requests()
    assert len(pins) == 90
    verify_requests([dict(request=p) for p in pins])
    for altered in ([pins[0]] * 90, pins[:-1], list(reversed(pins))):
        with pytest.raises(ValueError):
            verify_requests([dict(request=x) for x in altered])


def test_all_ninety_opportunities_are_graded_from_their_actual_read_audits():
    from trial.end_replay import audit

    results, extra = audit()
    assert results["actual_reads"] == 198
    assert results["events"] == 895 and extra["events"] == 292
    assert len(results["cases"]) == 90 and len(extra["cells"]) == 68
    scores = results["arms"]
    assert {k: v["correct"] for k, v in scores.items()} == dict(
        native=5, langchain=6, llamaindex=7, haystack=7, pydantic_ai=7
    )
    assert all(v["admitted_on_missing"] == 1 for v in scores.values())
    assert sum(v["primary_reads"] for v in scores.values()) == 192
    assert sum(v["wrong_cells"] for v in scores.values()) == 30
    assert all(v["correct_twice"] == 0 for v in scores.values())
    assert sum(c["status"] == "wrong_number" for c in extra["cells"]) == 15
