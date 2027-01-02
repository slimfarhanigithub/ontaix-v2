"""Layout and condition checks of the hand-written witness populations."""

import datetime
import importlib.util
import pathlib

import pytest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "trial" / "pipeline_nineteen_witnesses.py"
_SPEC = importlib.util.spec_from_file_location("pipeline_nineteen_witnesses", _PATH)
witnesses = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(witnesses)

_CODES = {87: {"Q", "L", "V", "D", "F"}, 88: {"B", "I", "K", "S", "X"}, 89: {"G", "F", "V", "R", "O"}}
_PLACES = {
    87: {"Cornhill", "Haymarket", "Shambles", "Butterwalk"},
    88: {"Thurso", "Berwick", "Tours"},
    89: {"Ure", "Swale", "Nidd", "Wharfe", "Aire"},
}
_REGIONS = {"Pennine", "Solway", "Severn", "Wessex"}
_LIMIT = 2**63


def _condition(domain: int, note: str | None) -> bool:
    if domain == 87:
        return note == "HOLD"
    if domain == 88:
        return note is None or note.strip(" \t") == ""
    return note is not None and "HOLD" in note.split("\n")


def _check_day(day: str) -> None:
    parsed = datetime.date.fromisoformat(day)
    assert parsed.isoformat() == day
    assert datetime.date(2019, 1, 1) <= parsed <= datetime.date(2026, 12, 31)


def _check_int(value: object) -> None:
    assert type(value) is int
    assert -_LIMIT <= value < _LIMIT


@pytest.mark.parametrize("domain", [87, 88, 89])
def test_detail_rows_follow_the_layout(domain: int) -> None:
    parents, details = witnesses.population(domain)
    assert 1 <= len(details) <= 80
    assert len({row[0] for row in details}) == len(details)
    for row in details:
        assert len(row) == 9
        for position in (0, 1, 4, 5):
            _check_int(row[position])
        _check_day(row[2])
        assert row[3] in _CODES[domain]
        assert row[6] is None or isinstance(row[6], str)
        assert isinstance(row[7], str)
        assert type(row[8]) is bool
        assert row[8] == _condition(domain, row[6])
    assert any(row[7] not in _PLACES[domain] for row in details)
    if domain != 88:
        assert parents == []


def test_lofts_follow_the_layout() -> None:
    parents, details = witnesses.population(88)
    assert 1 <= len(parents) <= 80
    assert len({row[0] for row in parents}) == len(parents)
    for row in parents:
        assert len(row) == 4
        _check_int(row[0])
        _check_day(row[1])
        _check_int(row[2])
        assert isinstance(row[3], str)
    assert any(row[3] not in _REGIONS for row in parents)
    loft_ids = {row[0] for row in parents}
    assert all(row[1] in loft_ids for row in details)


def test_unknown_domain_is_refused() -> None:
    with pytest.raises(ValueError):
        witnesses.population(90)
