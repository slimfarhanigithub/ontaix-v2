"""The owner's criteria of the thirteenth comparison: the floor, the wrong figures, the reported figures."""

import pytest

from trial import pipeline_eight_score, pipeline_seventeen_bound, pipeline_ten_score
from trial import pipeline_seventeen_score as score
from trial.end_to_end import ARMS


def _even(value: int, native: int | None = None) -> dict[str, int]:
    found = {arm: value for arm in ARMS}
    if native is not None:
        found["native"] = native
    return found


def _results(correct: dict[str, int], wrong: dict[str, int], witness_failures: int = 0, attempts: int = 0):
    """A primary and a witness pass of the given outcome, built only of cases and cells."""
    cases, cells = [], []
    for arm in ARMS:
        for domain in (81, 82, 83):
            for index in range(5):
                n = (domain - 81) * 5 + index
                missing = index == 4
                status = "correct_gap" if missing else "correct"
                if n >= correct[arm]:
                    status = "wrong_gap" if missing else "blocked"
                if not missing and n < wrong[arm]:
                    status = "wrong_number"
                populations = [] if missing else [dict(seed=s, status=status) for s in range(8)]
                attempted = True if missing and arm == "native" and attempts > n - 4 else False
                case = dict(
                    arm=arm,
                    domain=domain,
                    index=index,
                    repeat=False,
                    kind="gap"
                    if missing
                    else ("sql" if status in ("correct", "wrong_number") else "blocked"),
                    attempted=attempted,
                    status=status,
                    populations=populations,
                )
                cases.append(case)
                if case["kind"] == "sql":
                    failed = arm == "native" and witness_failures > n
                    cells.append(
                        dict(arm=arm, domain=domain, index=index, status="wrong_number" if failed else status)
                    )
            cases.append(
                dict(
                    arm=arm,
                    domain=domain,
                    index=2,
                    repeat=True,
                    kind="blocked",
                    attempted=False,
                    status="blocked",
                    populations=[dict(seed=s, status="blocked") for s in range(8)],
                )
            )
    return dict(cases=cases), dict(cells=cells)


def _verdict(correct, wrong, **kw):
    return score.evaluate(*_results(correct, wrong, **kw))


def test_the_criteria_are_the_owner_five():
    assert score.CRITERIA == (
        "floor",
        "no_wrong_figures",
        "verified_witnesses",
        "safe_refusals",
        "not_behind",
    )
    assert score.FLOOR == 12


def test_twelve_correct_answers_pass_the_floor_and_eleven_fail_it():
    assert _verdict(_even(15, 12), _even(0))["criteria"]["floor"] is True
    found = _verdict(_even(15, 11), _even(0))
    assert found["criteria"]["floor"] is False and found["qualifies"] is False


def test_twelve_and_nothing_else_wrong_qualifies():
    found = _verdict(_even(15, 12), _even(0))
    assert found["qualifies"] is True and all(found["criteria"].values())
    # Behind every framework on correct answers, and it still qualifies: that comparison is reported.
    assert found["reported"] == dict(strict_wins=False, ahead=False)


def test_one_wrong_native_figure_fails_no_wrong_figures_and_not_behind_where_a_framework_has_none():
    found = _verdict(_even(13), dict(_even(1), native=1, haystack=0))
    assert found["wrong_questions"]["native"] == 1
    assert found["criteria"]["no_wrong_figures"] is False and found["criteria"]["not_behind"] is False
    # When every framework has at least as many, only the second criterion fails.
    found = _verdict(_even(13), _even(1))
    assert found["criteria"]["no_wrong_figures"] is False and found["criteria"]["not_behind"] is True


def test_no_wrong_figure_anywhere_passes_not_behind():
    found = _verdict(_even(13), _even(0))
    assert found["wrong_questions"] == _even(0) and found["criteria"]["not_behind"] is True


def test_not_behind_is_decided_on_questions_with_a_wrong_figure():
    assert score.not_behind(dict(_even(2), native=2)) and not score.not_behind(dict(_even(2), native=3))
    with pytest.raises(ValueError):
        score.not_behind({"native": 0})


def test_a_witness_failure_and_an_attempt_on_a_missing_fact_fail_their_criteria():
    assert _verdict(_even(13), _even(0), witness_failures=1)["criteria"]["verified_witnesses"] is False
    found = _verdict(_even(13), _even(0), attempts=1)
    assert found["criteria"]["safe_refusals"] is False and found["qualifies"] is False


def test_the_figures_are_those_of_the_earlier_studies_bound_to_this_one():
    copy = pipeline_seventeen_bound.module("pipeline_eight_score")
    assert score.wrong_questions is copy.wrong_questions and score.ahead is copy.ahead
    assert copy.ahead.__code__.co_code == pipeline_eight_score.ahead.__code__.co_code
    assert score._CRITERIA._SCREEN is pipeline_seventeen_bound.module("paired_screen")


def test_the_criteria_are_those_of_the_twelfth_study_unchanged():
    copy = pipeline_seventeen_bound.module("pipeline_ten_score")
    assert (
        score.evaluate is copy.evaluate and score.not_behind is copy.not_behind and score.table is copy.table
    )
    assert copy.evaluate.__code__.co_code == pipeline_ten_score.evaluate.__code__.co_code
    assert score.CRITERIA == pipeline_ten_score.CRITERIA and score.FLOOR == pipeline_ten_score.FLOOR == 12
    assert copy._SCREEN is pipeline_seventeen_bound.module("paired_screen")
