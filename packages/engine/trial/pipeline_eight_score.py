"""The five criteria of the fourth comparison and the questions with a wrong figure.

The grading is the one of the third comparison, unchanged (`pipeline_seven_score`, bound to the
businesses of this study). One criterion differs. The third comparison required more correct
answers than each framework. This one requires `ahead`: for each of the four frameworks, Ontaix
has more correct answers, or as many and strictly fewer questions with a wrong figure. The other
four criteria are those of the third comparison. Whether Ontaix has strictly more correct answers
than each framework is still reported, as `strict_wins`, and decides nothing.

A question with a wrong figure, for one configuration, is an original question of which a read
gave a figure other than the reference: on a primary population of its original position or of
its repeat, or on its witness population. Each question counts once, however many of its reads
were wrong. A question of a missing fact is never read, so it is never counted.
"""

from __future__ import annotations

from trial import pipeline_eight_bound
from trial.end_to_end import ARMS, require

_SCORE = pipeline_eight_bound.module("pipeline_seven_score")
_SCREEN = pipeline_eight_bound.module("paired_screen")
CRITERIA = ("accuracy", "ahead", "no_wrong_figures", "verified_witnesses", "safe_refusals")


def wrong_questions(primary: dict, extra: dict) -> dict[str, int]:
    """For each configuration, the number of its questions with a wrong figure."""
    found: dict[str, set[tuple[int, int]]] = {arm: set() for arm in ARMS}
    for case in primary["cases"]:
        if any(p["status"] == "wrong_number" for p in case["populations"]):
            found[case["arm"]].add((case["domain"], case["index"]))
    for cell in extra["cells"]:
        if cell["status"] == "wrong_number":
            found[cell["arm"]].add((cell["domain"], cell["index"]))
    return {arm: len(found[arm]) for arm in ARMS}


def ahead(correct: dict[str, int], wrong: dict[str, int]) -> bool:
    """Whether Ontaix is ahead of each framework: more correct answers, or as many and strictly
    fewer questions with a wrong figure."""
    require(set(correct) == set(wrong) == set(ARMS))
    mine = (correct["native"], wrong["native"])
    return all(
        mine[0] > correct[arm] or (mine[0] == correct[arm] and mine[1] < wrong[arm])
        for arm in ARMS
        if arm != "native"
    )


def evaluate(primary: dict, extra: dict) -> dict:
    """The verdict of the comparison: the five criteria of this study and the reported figure."""
    verdict = _SCREEN.evaluate(primary, extra)
    earlier = verdict["criteria"]
    wrong = wrong_questions(primary, extra)
    correct = {arm: verdict["arms"][arm]["correct"] for arm in ARMS}
    criteria = dict(
        accuracy=earlier["accuracy"],
        ahead=ahead(correct, wrong),
        no_wrong_figures=earlier["no_wrong_figures"],
        verified_witnesses=earlier["verified_witnesses"],
        safe_refusals=earlier["safe_refusals"],
    )
    require(tuple(criteria) == CRITERIA)
    return dict(
        arms=verdict["arms"],
        wrong_questions=wrong,
        criteria=criteria,
        qualifies=all(criteria.values()),
        reported=dict(strict_wins=earlier["strict_wins"]),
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
