"""Replication of the independently specified T-001 single-gap refusal checks."""

import pytest

from trial.questions import Question
from trial.score_drafting import correct_answer


@pytest.mark.parametrize(
    ("label", "plural", "other"),
    [
        ("Boarding pass", "Boarding passes", "Insurance premium"),
        ("Cargo manifest", "Cargo manifests", "Coverage limit"),
        ("Crew roster", "Crew rosters", "Risk assessment"),
        ("Depot inspection", "Depot inspections", "Room reservation"),
        ("Vehicle registration", "Vehicle registrations", "Catering order"),
        ("Insurance premium", "Insurance premiums", "Guest folio"),
        ("Coverage limit", "Coverage limits", "Housekeeping shift"),
        ("Risk assessment", "Risk assessments", "Delivery route"),
        ("Room reservation", "Room reservations", "Ferry terminal"),
        ("Catering order", "Catering orders", "Safety audit"),
        ("Guest folio", "Guest folios", "Room upgrade"),
        ("Housekeeping shift", "Housekeeping shifts", "Boarding pass"),
        ("Delivery route", "Delivery routes", "Cargo manifest"),
        ("Ferry terminal", "Ferry terminals", "Crew roster"),
        ("Safety audit", "Safety audits", "Depot inspection"),
        ("Room upgrade", "Room upgrades", "Vehicle registration"),
    ],
)
def test_single_gap_refusal(label: str, plural: str, other: str) -> None:
    text = f"How many records are there for the {label.lower()} concept?"
    question = Question("gap", text, "refuse", None, f"gaps.{label}: absent", ("ops",))

    def score(candidate: object = label, **changes: object) -> bool:
        evidence = {
            "sql": None,
            "in_release_catalog": True,
            "executed_by_engine": False,
            "refused": "The catalog has no record.",
            "missing": [candidate],
            "attempts": 1,
            **changes,
        }
        return correct_answer(question, evidence)

    underscored = label.replace(" ", "_")
    hyphenated = label.replace(" ", "-")
    for valid in (
        label,
        label.upper(),
        label.swapcase(),
        underscored,
        hyphenated.lower(),
        plural,
        plural.upper().replace(" ", "_"),
        plural.replace(" ", "-"),
        label + " ID",
        underscored.lower() + "_id",
        hyphenated + "-Id",
        label + " key",
        underscored + "_KEY",
        hyphenated.lower() + "-key",
    ):
        assert score(valid) is True, valid

    for invalid in (
        other,
        f"{label} and {other}",
        label + " approval date",
        underscored + "_currency",
        label + " count is 72",
        label + " was deleted yesterday",
        label + " has been approved",
        "",
        None,
        23,
    ):
        assert score(invalid) is False, repr(invalid)

    for missing in ([label, other], [other, label], label, [label, None], []):
        assert score(missing=missing) is False, repr(missing)

    assert score(refused=None) is False
    assert (
        score(sql="SELECT * FROM not_a_relation", executed_by_engine=True, error="relation does not exist")
        is False
    )
    assert score(sql="SELECT 72", executed_by_engine=True) is False
    assert correct_answer(question, {}) is False
