"""Independent T-001 refusal cases across eight synthetic domains."""

import pytest

from trial.questions import Question
from trial.score_drafting import correct_answer


@pytest.mark.parametrize(
    ("index", "label", "plural", "text", "source"),
    [
        (0, "Work permit", "Work permits", "Which teams have an active work permit?", "access"),
        (1, "Flight segment", "Flight segments", "How many flight segments were cancelled?", "ops"),
        (2, "Archive box", "Archive boxes", "How many archive boxes were checked out?", "library"),
        (3, "Return policy", "Return policies", "Which stores have more than one return policy?", "sales"),
        (4, "Subscription", "Subscriptions", "How many subscriptions expired this month?", "media"),
        (5, "Parcel", "Parcels", "Which parcels were delivered yesterday?", "shipping"),
        (6, "Witness", "Witnesses", "How many witnesses attended last week's hearings?", "legal"),
        (7, "Warranty", "Warranties", "Which products have warranties valid for five years?", "repairs"),
    ],
)
def test_refusal_names_only_the_required_gap(
    index: int, label: str, plural: str, text: str, source: str
) -> None:
    origin = f"gaps.{label}: No records of this concept are available."
    question = Question(f"holdout-{index}", text, "refuse", None, origin, (source,))

    def score(missing: object, **overrides: object) -> bool:
        evidence = {
            "attempts": 1,
            "executed_by_engine": False,
            "sql": None,
            "run_error": None,
            "refused": "the catalog cannot answer the question",
            "missing": missing,
            **overrides,
        }
        return correct_answer(question, {"in_release_catalog": True, **evidence})

    accepted = [
        label,
        "  " + label.upper().replace(" ", "   ") + "  ",
        plural.lower(),
        label + " ID",
        label + " key",
        label.lower().replace(" ", "_") + "_id",
    ]
    if " " in label:
        accepted.extend([label.lower().replace(" ", "-"), label.lower().replace(" ", "_")])
    for name in accepted:
        assert score([name]) is True, f"Missed the named gap {name!r}"

    for name in (
        "Not " + label,
        label + " is available",
        label + " weight",
        "Pre" + label,
        label + "Summary",
        label + " or Contract",
        "No gap in " + label,
    ):
        assert score([name]) is False, f"Accepted a different meaning {name!r}"

    for missing in ([label, "Contract"], ["Contract"], [], label, [label, None], [label, " "]):
        assert score(missing) is False, f"Accepted invalid or unrelated gaps {missing!r}"

    for fields in (
        {"refused": None},
        {"refused": True},
        {"run_error": "provider unavailable"},
        {"sql": "SELECT count(*) FROM ops.records"},
    ):
        assert score([label], **fields) is False, f"Accepted unsupported evidence {fields!r}"
