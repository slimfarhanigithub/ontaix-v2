"""The criteria of the fifth comparison are those of the fourth: `ahead` and the wrong figures."""

from trial import pipeline_eight_score, pipeline_nine_bound
from trial import pipeline_nine_score as score
from trial.end_to_end import ARMS


def _even(value: int, native: int | None = None) -> dict[str, int]:
    found = {arm: value for arm in ARMS}
    if native is not None:
        found["native"] = native
    return found


def test_the_criteria_are_the_functions_of_the_fourth_study_bound_to_this_one():
    copy = pipeline_nine_bound.module("pipeline_eight_score")
    assert score.ahead is copy.ahead and score.evaluate is copy.evaluate and score.table is copy.table
    assert score.CRITERIA == pipeline_eight_score.CRITERIA
    assert score.CRITERIA == ("accuracy", "ahead", "no_wrong_figures", "verified_witnesses", "safe_refusals")
    assert copy.ahead.__code__.co_code == pipeline_eight_score.ahead.__code__.co_code


def test_the_four_boundaries_of_ahead():
    assert score.ahead(_even(13, 14), _even(0, 3))
    assert score.ahead(_even(14), _even(1, 0))
    assert not score.ahead(_even(14), _even(1))
    assert not score.ahead(_even(14, 13), _even(3, 0))


def test_a_question_with_a_wrong_figure_counts_once():
    cases = [
        dict(arm="langchain", domain=57, index=1, repeat=False, populations=[dict(status="wrong_number")]),
        dict(arm="langchain", domain=57, index=1, repeat=True, populations=[dict(status="wrong_number")]),
    ]
    cells = [dict(arm="langchain", domain=57, index=1, status="wrong_number")]
    assert score.wrong_questions(dict(cases=cases), dict(cells=cells))["langchain"] == 1
