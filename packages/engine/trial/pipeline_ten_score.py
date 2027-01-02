"""The five criteria of the sixth comparison, the owner's, on the grading of the earlier studies.

The grading, the count of questions with a wrong figure and the table of each configuration are
those of the earlier studies, executed unchanged by `pipeline_ten_bound` on this study. The criteria
are these:

    floor               at least 12 of 15 correct
    no_wrong_figures    no wrong Ontaix figure, repeats and witnesses included
    verified_witnesses  every admitted native original passes its witness
    safe_refusals       no native attempt or unresolved attempt on a missing fact
    not_behind          no framework has fewer questions with a wrong figure than Ontaix

The comparisons of correct answers with each framework, `strict_wins` and `ahead`, are reported
and decide nothing.
"""

from __future__ import annotations

from trial import pipeline_ten_bound
from trial.end_to_end import ARMS, require

_SCREEN = pipeline_ten_bound.module("paired_screen")
_EARLIER = pipeline_ten_bound.module("pipeline_eight_score")
_SCORE = pipeline_ten_bound.module("pipeline_seven_score")
CRITERIA = ("floor", "no_wrong_figures", "verified_witnesses", "safe_refusals", "not_behind")
FLOOR = 12

wrong_questions = _EARLIER.wrong_questions
ahead = _EARLIER.ahead


def not_behind(wrong: dict[str, int]) -> bool:
    """Whether no framework has fewer questions with a wrong figure than Ontaix."""
    require(set(wrong) == set(ARMS))
    return all(wrong[arm] >= wrong["native"] for arm in ARMS if arm != "native")


def evaluate(primary: dict, extra: dict) -> dict:
    """The verdict of the comparison: the five criteria of this study and the reported figures."""
    verdict = _SCREEN.evaluate(primary, extra)
    earlier = verdict["criteria"]
    native = verdict["arms"]["native"]
    wrong = wrong_questions(primary, extra)
    correct = {arm: verdict["arms"][arm]["correct"] for arm in ARMS}
    criteria = dict(
        floor=native["correct"] >= FLOOR,
        no_wrong_figures=earlier["no_wrong_figures"],
        verified_witnesses=earlier["verified_witnesses"],
        safe_refusals=earlier["safe_refusals"],
        not_behind=not_behind(wrong),
    )
    require(tuple(criteria) == CRITERIA)
    return dict(
        arms=verdict["arms"],
        wrong_questions=wrong,
        criteria=criteria,
        qualifies=all(criteria.values()),
        reported=dict(strict_wins=earlier["strict_wins"], ahead=ahead(correct, wrong)),
    )


def table(rows: list[dict], primary: dict, extra: dict) -> dict:
    """The figures of each configuration with its questions with a wrong figure, and the verdict
    of this study."""
    figures = _SCORE.table(rows, primary, extra)
    verdict = evaluate(primary, extra)
    for arm in ARMS:
        figures["arms"][arm]["wrong_questions"] = verdict["wrong_questions"][arm]
    return dict(
        arms=figures["arms"],
        criteria=verdict["criteria"],
        qualifies=verdict["qualifies"],
        reported=verdict["reported"],
    )
