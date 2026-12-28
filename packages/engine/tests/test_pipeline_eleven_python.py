"""Tests of the plain Python reference of the seventh multistage study on small invented rows."""

import pytest

from trial.pipeline_eleven_python import answer


def _ice(sid, club, day, code, skaters, cents, arena, note=None):
    return (sid, club, day, code, skaters, cents, note, arena, note is None)


def _call(cid, lease, day, code, crew, dues, marina, note=None):
    return (cid, lease, day, code, crew, dues, note, marina, note == "HOLD")


def _tune(tid, piano, day, code, strings, cents, studio, note=None):
    return (tid, piano, day, code, strings, cents, note, studio, note is None or note.strip(" \t") == "")


def _check(domain, index, visible, expected):
    result = answer(domain, index, visible)
    reversed_result = answer(domain, index, tuple(list(reversed(table)) for table in visible))
    assert type(result) is int
    assert result == expected
    assert reversed_result == expected


ICE = [
    _ice(1, 10, "2024-01-01", "O", 5, 5000, "Aurora"),
    _ice(2, 10, "2024-01-01", "O", -2, 7000, "Aurora"),
    _ice(3, 11, "2024-01-02", "O", 9, 4999, "Aurora"),
    _ice(4, 11, "2024-01-02", "O", 3, 6000, "Aurora"),
    _ice(5, 12, "2024-01-03", "H", 1, 300, "Frost"),
    _ice(6, 13, "2024-01-03", "H", 1, 150, "Frost"),
    _ice(7, 14, "2024-01-03", "H", 1, 500, "Glacier"),
    _ice(8, 15, "2024-01-03", "H", 1, 500, "Glacier"),
    _ice(9, 16, "2024-01-03", "N", 4, 100, "Boreal"),
    _ice(10, 16, "2024-01-03", "N", 4, 100, "Boreal"),
]


def test_ice_lower_median_even_count_takes_smaller_middle():
    _check(63, 0, (ICE,), 3)


def test_ice_dominated_arena_counts_frost_only():
    _check(63, 1, (ICE,), 1)


def test_ice_busy_club_days_leave_out_cancelled():
    _check(63, 2, (ICE,), 15)


def test_ice_away_from_home():
    rows = [
        _ice(1, 1, "2024-01-01", "Z", 1, 100, "Frost"),
        _ice(2, 1, "2024-01-01", "N", 1, 40, "Glacier"),
        _ice(3, 2, "2024-01-01", "O", 1, 50, "Frost"),
        _ice(4, 2, "2024-01-01", "O", 1, 50, "Glacier"),
        _ice(5, 2, "2024-01-01", "O", 1, 7, "Aurora"),
        _ice(6, 3, "2024-01-01", "O", 1, 900, "Boreal"),
    ]
    _check(63, 3, (rows,), 40)


LEASES = [
    (1, "2024-01-01", 100, "Avonshire"),
    (2, "2024-01-01", 100, "Avonshire"),
    (3, "2024-01-01", 100, "Brackley"),
]
CALLS = [
    _call(1, 1, "2024-02-01", "M", 3, 100, "Gannet"),
    _call(2, 1, "2024-02-01", "M", 8, -10, "Puffin"),
    _call(3, 1, "2024-02-02", "M", 9, 100, "Cormorant"),
    _call(4, 1, "2024-02-02", "M", 4, 100, "Gannet", "HOLD"),
    _call(5, 3, "2024-02-03", "A", 4, 70, "Gannet", " HOLD"),
]


def test_harbour_moored_crew_cents():
    _check(64, 0, (LEASES, CALLS), 220)


def test_harbour_counties_complete_over_idle_ties_do_not_count():
    _check(64, 1, (LEASES, CALLS), 0)
    _check(64, 1, (LEASES[:1], CALLS), 1)


def test_harbour_multi_marina_days():
    _check(64, 2, (LEASES, CALLS), 2)


def test_harbour_dues_away_from_holds():
    _check(64, 3, (LEASES, CALLS), 90)


TUNINGS = [
    _tune(1, 1, "2024-10-01", "T", 88, 8000, "Allegro"),
    _tune(2, 1, "2024-03-31", "T", 85, 9000, "Vivace"),
    _tune(3, 2, "2024-04-01", "T", 85, 100, "Allegro"),
    _tune(4, 2, "2024-09-30", "V", 88, 9000, "Largo"),
    _tune(5, 3, "2024-12-01", "T", 88, 7999, "Adagio"),
    _tune(6, 3, "2024-12-01", "R", 1, 1, "Adagio"),
]


def test_piano_mode_tie_takes_lowest():
    _check(65, 0, (TUNINGS,), 85)


def test_piano_largest_home_count():
    _check(65, 1, (TUNINGS,), 2)


def test_piano_winter_minus_summer():
    _check(65, 2, (TUNINGS,), 1)


def test_piano_pianos_above_median():
    _check(65, 3, (TUNINGS,), 1)


def test_empty_populations_give_zero():
    for index in range(4):
        _check(63, index, ([],), 0)
        _check(64, index, ([], []), 0)
        _check(65, index, ([],), 0)


def test_unknown_question_raises():
    with pytest.raises(ValueError):
        answer(63, 4, ([],))
    with pytest.raises(ValueError):
        answer(66, 0, ([],))
