"""Tests of the SQLite reference on small invented rows."""

import pytest

from trial.pipeline_eleven_sqlite import answer

_N = 0


def _row(entity: int, day: str, code: str, qty: int, cents: int, place: str, cond: bool = False) -> tuple:
    global _N
    _N += 1
    return (_N, entity, day, code, qty, cents, None, place, cond)


def _check(domain: int, index: int, visible: tuple[list[tuple], ...], expected: int) -> None:
    result = answer(domain, index, visible)
    assert type(result) is int
    assert result == expected
    reversed_visible = tuple(list(reversed(table)) for table in visible)
    assert answer(domain, index, reversed_visible) == expected


def test_63_0_lower_median() -> None:
    rows = [
        _row(1, "2024-01-01", "O", 5, 5000, "Aurora"),
        _row(1, "2024-01-02", "O", -2, 6000, "Aurora"),
        _row(2, "2024-01-03", "O", 7, 9000, "Aurora"),
        _row(2, "2024-01-04", "O", 3, 5001, "Aurora"),
        _row(2, "2024-01-05", "O", -100, 4999, "Aurora"),
        _row(2, "2024-01-06", "H", -100, 9999, "Aurora"),
        _row(3, "2024-01-07", "O", -50, 9999, "Frost"),
    ]
    _check(63, 0, (rows,), 3)
    _check(63, 0, ([],), 0)


def test_63_1_dominated_arenas() -> None:
    rows = [
        _row(1, "2024-01-01", "H", 0, 100, "Glacier"),
        _row(2, "2024-01-01", "H", 0, 50, "Glacier"),
        _row(1, "2024-01-01", "H", 0, 100, "Frost"),
        _row(2, "2024-01-01", "H", 0, 100, "Frost"),
        _row(1, "2024-01-01", "H", 0, 100, "Aurora"),
        _row(2, "2024-01-01", "H", 0, 60, "Aurora"),
        _row(3, "2024-01-01", "H", 0, -10, "Aurora"),
        _row(1, "2024-01-01", "H", 0, 30, "Boreal"),
        _row(2, "2024-01-01", "H", 0, -5, "Boreal"),
        _row(2, "2024-01-01", "O", 0, 1, "Boreal"),
    ]
    _check(63, 1, (rows,), 1)


def test_63_2_club_days() -> None:
    rows = [
        _row(1, "2024-01-01", "O", 3, 0, "Glacier"),
        _row(1, "2024-01-01", "N", 10, 0, "Glacier"),
        _row(1, "2024-01-01", "Z", -1, 0, "Glacier"),
        _row(1, "2024-01-02", "O", 4, 0, "Glacier"),
        _row(1, "2024-01-02", "N", 5, 0, "Glacier"),
        _row(2, "2024-01-01", "H", 6, 0, "Glacier"),
        _row(2, "2024-01-01", "E", 7, 0, "Frost"),
    ]
    _check(63, 2, (rows,), 15)


def test_63_3_away_from_home() -> None:
    rows = [
        _row(1, "2024-01-01", "O", 0, 100, "Glacier"),
        _row(1, "2024-01-01", "N", 0, 50, "Glacier"),
        _row(1, "2024-01-01", "Z", 0, 30, "Frost"),
        _row(1, "2024-01-01", "Z", 0, -5, "Boreal"),
        _row(2, "2024-01-01", "O", 0, 100, "Glacier"),
        _row(2, "2024-01-01", "O", 0, 100, "Frost"),
        _row(3, "2024-01-01", "O", 0, 500, "Aurora"),
    ]
    _check(63, 3, (rows,), 25)


def _lease(lease_id: int, county: str) -> tuple:
    return (lease_id, "2024-01-01", 0, county)


def test_64_0_crew_cents() -> None:
    calls = [
        _row(1, "2024-01-01", "M", 3, -10, "Puffin"),
        _row(1, "2024-01-01", "M", 8, 5, "Gannet"),
        _row(1, "2024-01-01", "M", 9, 5, "Gannet"),
        _row(1, "2024-01-01", "M", 4, 5, "Gannet", True),
        _row(1, "2024-01-01", "M", 4, 5, "Cormorant"),
        _row(1, "2024-01-01", "A", 4, 5, "Puffin"),
    ]
    _check(64, 0, ([_lease(1, "Avonshire")], calls), 10)


def test_64_1_counties() -> None:
    leases = [
        _lease(1, "Avonshire"),
        _lease(2, "Avonshire"),
        _lease(3, "Brackley"),
        _lease(4, "Cresswell"),
    ]
    calls = [
        _row(1, "2024-01-01", "A", 1, 1, "Gannet"),
        _row(1, "2024-01-02", "D", 1, 1, "Puffin"),
        _row(1, "2024-01-03", "O", 1, 1, "Cormorant", True),
        _row(3, "2024-01-01", "A", 1, 1, "Gannet"),
        _row(3, "2024-01-01", "A", 1, 1, "Puffin"),
        _row(3, "2024-01-01", "A", 1, 1, "Cormorant"),
    ]
    _check(64, 1, (leases, calls), 1)


def test_64_2_two_marinas_one_day() -> None:
    calls = [
        _row(1, "2024-01-01", "A", 1, 1, "Gannet"),
        _row(1, "2024-01-01", "M", 1, 1, "Gannet"),
        _row(1, "2024-01-02", "A", 1, 1, "Gannet"),
        _row(1, "2024-01-02", "A", 1, 1, "Puffin"),
        _row(1, "2024-01-02", "D", 1, 1, "Puffin"),
        _row(2, "2024-01-02", "A", 1, 1, "Cormorant"),
        _row(2, "2024-01-02", "A", 1, 1, "Gannet"),
    ]
    _check(64, 2, ([_lease(1, "Avonshire"), _lease(2, "Brackley")], calls), 2)


def test_64_3_dues_away_from_held_marinas() -> None:
    calls = [
        _row(1, "2024-01-01", "M", 1, 7, "Gannet", True),
        _row(1, "2024-01-01", "M", 1, 100, "Gannet"),
        _row(1, "2024-01-01", "A", 1, 20, "Puffin"),
        _row(1, "2024-01-01", "D", 1, -5, "Puffin"),
        _row(2, "2024-01-01", "D", 1, 1000, "Puffin"),
    ]
    _check(64, 3, ([_lease(1, "Avonshire"), _lease(2, "Brackley")], calls), 15)


def test_65_0_mode_string_count() -> None:
    rows = [
        _row(1, "2024-01-01", "T", 88, 8000, "Allegro"),
        _row(1, "2024-01-01", "T", 88, 9000, "Vivace"),
        _row(1, "2024-01-01", "T", 85, 8000, "Allegro"),
        _row(1, "2024-01-01", "T", 85, 8500, "Vivace"),
        _row(1, "2024-01-01", "T", -3, 8500, "Vivace"),
        _row(1, "2024-01-01", "T", 90, 7999, "Vivace"),
        _row(1, "2024-01-01", "T", 90, 9000, "Largo"),
        _row(1, "2024-01-01", "V", 90, 9000, "Allegro"),
    ]
    _check(65, 0, (rows,), 85)
    _check(65, 0, ([],), 0)


def test_65_1_home_studio() -> None:
    rows = [
        _row(1, "2024-01-01", "T", 1, 1, "Largo"),
        _row(1, "2024-01-01", "X", 1, 1, "Largo"),
        _row(1, "2024-01-01", "F", 1, 1, "Adagio"),
        _row(1, "2024-01-01", "T", 1, 1, "Adagio"),
        _row(2, "2024-01-01", "T", 1, 1, "Adagio"),
        _row(3, "2024-01-01", "T", 1, 1, "Presto"),
        _row(3, "2024-01-01", "T", 1, 1, "Presto"),
        _row(3, "2024-01-01", "T", 1, 1, "Presto"),
    ]
    _check(65, 1, (rows,), 2)
    _check(65, 1, ([],), 0)


def test_65_2_winter_minus_summer() -> None:
    rows = [
        _row(1, "2024-01-31", "T", 1, 1, "Largo"),
        _row(1, "2024-10-01", "V", 1, 1, "Largo"),
        _row(1, "2024-04-01", "T", 1, 1, "Largo"),
        _row(1, "2024-12-01", "F", 1, 1, "Largo"),
        _row(1, "2024-09-30", "V", 1, 1, "Largo"),
        _row(1, "2023-09-01", "V", -4, -1, "Largo"),
    ]
    _check(65, 2, (rows,), -1)


def test_65_3_pianos_above_median() -> None:
    rows = [
        _row(1, "2024-01-01", "T", 1, 30, "Largo"),
        _row(1, "2024-01-01", "T", 1, 40, "Largo"),
        _row(2, "2024-01-01", "T", 1, 10, "Largo"),
        _row(2, "2024-01-01", "T", 1, 20, "Largo"),
        _row(3, "2024-01-01", "F", 1, 1000, "Largo"),
    ]
    _check(65, 3, (rows,), 1)
    _check(65, 3, ([],), 0)


def test_unknown_question_raises() -> None:
    with pytest.raises(ValueError):
        answer(63, 4, ([],))
    with pytest.raises(ValueError):
        answer(66, 0, ([],))
