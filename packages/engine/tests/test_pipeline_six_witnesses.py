"""Acceptance rules of the hand-written witness populations."""

from datetime import date
from pathlib import Path

import pytest

from trial import pipeline_six_witnesses

PLACES = {
    51: {"Amber", "Madder", "Lichen", "Flax"},
    52: {"Spindle", "Pulley", "Piston"},
    53: {"Dune", "Marsh", "Ridge", "Prairie", "Estuary"},
}
CODES = {
    51: {"S", "B", "T", "R", "X"},
    52: {"Q", "A", "P", "C", "K"},
    53: {"V", "L", "D", "E", "W"},
}
REGIONS = {"Iron Valley", "Basin", "Orchard", "Heath"}
INT64 = range(-(2**63), 2**63)


def _definition(domain: int, note: str | None) -> bool:
    if domain == 51:
        return note is not None and any(line == "HOLD" for line in note.split("\n"))
    if domain == 52:
        return note is None or all(char in " \t" for char in note)
    return note == "HOLD"


@pytest.mark.parametrize("domain", [51, 52, 53])
def test_details_meet_the_acceptance_rules(domain: int) -> None:
    parents, details = pipeline_six_witnesses.population(domain)
    assert 1 <= len(details) <= 80
    assert len({row[0] for row in details}) == len(details)
    for row in details:
        assert len(row) == 9
        identifier, entity, day, code, quantity, cents, note, place, condition = row
        assert all(type(value) is int and value in INT64 for value in (identifier, entity, quantity, cents))
        assert date.fromisoformat(day).isoformat() == day
        assert code in CODES[domain]
        assert note is None or isinstance(note, str)
        assert type(condition) is bool
        assert condition == _definition(domain, note)
    assert any(row[7] not in PLACES[domain] for row in details)
    if domain != 52:
        assert parents == []


def test_work_orders_meet_the_acceptance_rules() -> None:
    parents, details = pipeline_six_witnesses.population(52)
    assert 1 <= len(parents) <= 80
    assert len({row[0] for row in parents}) == len(parents)
    for row in parents:
        assert len(row) == 4
        identifier, day, cents, _region = row
        assert type(identifier) is int and identifier in INT64
        assert type(cents) is int and cents in INT64
        assert date.fromisoformat(day).isoformat() == day
    assert any(row[3] not in REGIONS for row in parents)
    identifiers = {row[0] for row in parents}
    assert all(row[1] in identifiers for row in details)


def test_unknown_domain_is_refused() -> None:
    with pytest.raises(ValueError):
        pipeline_six_witnesses.population(54)


def test_lines_are_short() -> None:
    source = Path(pipeline_six_witnesses.__file__).read_text(encoding="utf-8")
    assert all(len(line) <= 110 for line in source.splitlines())
