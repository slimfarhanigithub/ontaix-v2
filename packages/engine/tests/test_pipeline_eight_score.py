"""The criterion `ahead` of the fourth comparison and its count of questions with a wrong figure."""

import json

import pytest

from trial import pipeline_eight_score as score
from trial import pipeline_seven_inputs
from trial.end_to_end import ARMS

FRAMEWORKS = [arm for arm in ARMS if arm != "native"]


def _even(value: int, native: int | None = None) -> dict[str, int]:
    found = {arm: value for arm in ARMS}
    if native is not None:
        found["native"] = native
    return found


def test_more_correct_answers_is_ahead_whatever_the_wrong_figures():
    assert score.ahead(_even(13, 14), _even(0, 3))


def test_as_many_correct_answers_and_fewer_questions_with_a_wrong_figure_is_ahead():
    assert score.ahead(_even(14), _even(1, 0))


def test_as_many_correct_answers_and_as_many_wrong_figures_is_not_ahead():
    assert not score.ahead(_even(14), _even(1))
    assert not score.ahead(_even(14), _even(0))


def test_fewer_correct_answers_is_not_ahead_even_without_a_wrong_figure():
    assert not score.ahead(_even(14, 13), _even(3, 0))


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_one_framework_that_ties_on_both_counts_is_enough_to_fail(arm):
    wrong = _even(2, 1)
    wrong[arm] = 1
    assert not score.ahead(_even(14), wrong)
    wrong[arm] = 2
    assert score.ahead(_even(14), wrong)


def test_the_criterion_takes_every_configuration():
    with pytest.raises(ValueError):
        score.ahead({"native": 14}, {"native": 0})


def test_the_count_is_the_one_the_third_study_reported():
    folder = pipeline_seven_inputs.ROOT
    primary = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    extra = json.loads((folder / "stress.json").read_text(encoding="utf-8"))
    wrong = score.wrong_questions(primary, extra)
    assert wrong == dict(native=0, langchain=2, llamaindex=1, haystack=1, pydantic_ai=1)
    correct = {arm: primary["arms"][arm]["correct"] for arm in ARMS}
    assert correct == dict(native=14, langchain=12, llamaindex=14, haystack=14, pydantic_ai=14)


def _case(arm, domain, index, statuses, repeat=False):
    populations = [dict(seed=s, status=status) for s, status in enumerate(statuses)]
    return dict(arm=arm, domain=domain, index=index, repeat=repeat, populations=populations)


def test_a_question_counts_once_whether_its_original_its_repeat_or_its_witness_was_wrong():
    cases = [
        _case("langchain", 54, 2, ["correct"] * 7 + ["wrong_number"]),
        _case("langchain", 54, 2, ["wrong_number"] * 8, repeat=True),
        _case("llamaindex", 54, 2, ["correct"] * 8),
        _case("llamaindex", 54, 2, ["wrong_number"] + ["correct"] * 7, repeat=True),
        _case(
            "haystack", 55, 0, ["shape", "null", "plan", "read", "timeout", "blocked", "correct", "correct"]
        ),
        _case("native", 56, 4, []),
    ]
    cells = [
        dict(arm="pydantic_ai", domain=56, index=1, status="wrong_number"),
        dict(arm="langchain", domain=54, index=2, status="wrong_number"),
        dict(arm="haystack", domain=55, index=0, status="correct"),
    ]
    wrong = score.wrong_questions(dict(cases=cases), dict(cells=cells))
    assert wrong == dict(native=0, langchain=1, llamaindex=1, haystack=0, pydantic_ai=1)
