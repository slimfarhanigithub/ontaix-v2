"""Tests of the SQLite reference of the fifth multistage study, on small invented rows."""

import pytest

from trial.pipeline_nine_sqlite import answer


def _row57(i, washer, day, code, cents, place="Alder", qty=1, note=None):
    return (i, washer, day, code, qty, cents, note, place, note is None or note.strip(" \t") == "")


def _row59(i, garment, day, code, cents, place="Linnet", note=None):
    return (i, garment, day, code, 1, cents, note, place, note is None)


def _trip(i, job, day, code, boxes, cents=0, place="Quarry", note=None):
    held = note is not None and "HOLD" in note.split("\n")
    return (i, job, day, code, boxes, cents, note, place, held)


def _check(domain, index, visible, expected):
    assert answer(domain, index, visible) == expected
    reversed_visible = tuple(list(reversed(table)) for table in visible)
    result = answer(domain, index, reversed_visible)
    assert result == expected
    assert type(result) is int


def test_57_0_counts_only_the_part_above_the_boundary():
    rows = [
        _row57(1, 1, "2024-01-01", "W", 4000),
        _row57(2, 1, "2024-01-01", "W", 4500),
        _row57(3, 2, "2024-01-01", "W", 4001, "Briar"),
        _row57(4, 2, "2024-01-01", "W", 9000, "Cobble"),
        _row57(5, 2, "2024-01-01", "P", 9000),
        _row57(6, 2, "2024-01-01", "W", -9000),
    ]
    _check(57, 0, (rows,), 501)
    _check(57, 0, ([],), 0)


def test_57_1_removes_one_copy_of_the_maximum():
    rows = [
        _row57(1, 1, "2024-01-01", "W", 100),
        _row57(2, 1, "2024-01-02", "S", 100),
        _row57(3, 2, "2024-01-01", "W", 100, "Briar"),
        _row57(4, 2, "2024-01-02", "W", 60, "Cobble"),
        _row57(5, 2, "2024-01-02", "W", -20),
        _row57(6, 3, "2024-01-01", "W", 5),
        _row57(7, 4, "2024-01-01", "W", 0),
        _row57(8, 5, "2024-01-01", "W", -5),
    ]
    _check(57, 1, (rows,), 2)


def test_57_2_counts_washer_month_pairs_in_the_first_half():
    rows = [
        _row57(1, 1, "2024-01-15", "W", 1),
        _row57(2, 1, "2024-01-01", "P", 1),
        _row57(3, 1, "2024-01-16", "W", 1),
        _row57(4, 1, "2025-01-03", "W", 1),
        _row57(5, 2, "2024-02-10", "R", 1),
        _row57(6, 2, "2024-02-29", "W", 1),
        _row57(7, 2, "2024-03-09", "P", 1, "Dunmore"),
    ]
    _check(57, 2, (rows,), 3)


def test_57_3_counts_rewashes_strictly_after_the_first_damage():
    rows = [
        _row57(1, 1, "2024-01-05", "R", 1),
        _row57(2, 1, "2024-01-05", "D", 1),
        _row57(3, 1, "2024-01-09", "D", 1),
        _row57(4, 1, "2024-01-06", "R", 1),
        _row57(5, 1, "2024-02-01", "R", 1),
        _row57(6, 2, "2024-03-01", "R", 1),
    ]
    _check(57, 3, (rows,), 2)


def test_58_0_rounds_down_toward_the_lower_number():
    trips = [
        _trip(1, 1, "2024-01-01", "U", 3, -10),
        _trip(2, 1, "2024-01-01", "U", 41, 1000),
        _trip(3, 1, "2024-01-01", "U", 0, 1000),
        _trip(4, 1, "2024-01-01", "L", 2, 1000),
        _trip(5, 1, "2024-01-01", "U", 2, 1000, "Moss"),
    ]
    jobs = [(1, "2024-01-01", 0, "Eastgate")]
    _check(58, 0, (jobs, trips), -4)
    positive = [_trip(1, 1, "2024-01-01", "U", 3, 10), _trip(2, 1, "2024-01-01", "U", 1, 1)]
    _check(58, 0, (jobs, positive), 2)
    _check(58, 0, (jobs, []), 0)


def test_58_1_compares_the_two_rankings():
    jobs = [
        (1, "2024-01-01", 500, "Eastgate"),
        (2, "2024-01-01", 300, "Millbrook"),
        (3, "2024-01-01", 300, "Millbrook"),
        (4, "2024-01-01", 100, "Southfield"),
    ]
    trips = [
        _trip(1, 1, "2024-01-01", "U", 10),
        _trip(2, 2, "2024-01-01", "L", 4),
        _trip(3, 3, "2024-01-01", "N", 4, place="Larch"),
        _trip(4, 4, "2024-01-01", "U", 20),
    ]
    # Quotes: E 500, M 600, S 100, W 0 -> M, E, S, W. Boxes: E 10, M 8, S 20, W 0 -> S, E, M, W.
    _check(58, 1, (jobs, trips), 2)


def test_58_2_fills_empty_months_with_zero():
    jobs = [(1, "2024-01-01", 0, "Eastgate")]
    trips = [
        _trip(1, 1, "2023-11-03", "U", 5),
        _trip(2, 1, "2023-12-31", "U", 6),
        _trip(3, 1, "2024-02-01", "U", 1),
        _trip(4, 1, "2024-03-01", "U", 1),
        _trip(5, 1, "2024-04-01", "U", 2),
        _trip(6, 1, "2024-04-02", "U", -1),
        _trip(7, 1, "2024-01-15", "L", 50),
    ]
    _check(58, 2, (jobs, trips), 2)
    _check(58, 2, (jobs, [_trip(1, 1, "2024-01-01", "U", 3)]), 0)
    _check(58, 2, (jobs, []), 0)


def test_58_3_takes_the_ten_highest_quotes_and_skips_held_trips():
    jobs = [(j, "2024-01-01", 100 if j > 1 else 50, "Eastgate") for j in range(1, 13)]
    trips = [
        _trip(1, 1, "2024-01-01", "U", 1000),
        _trip(2, 2, "2024-01-01", "U", 7),
        _trip(3, 11, "2024-01-01", "U", -2),
        _trip(4, 12, "2024-01-01", "U", 1000),
        _trip(5, 3, "2024-01-01", "U", 5, note="x\nHOLD"),
        _trip(6, 3, "2024-01-01", "U", 4, note="hold"),
    ]
    _check(58, 3, (jobs, trips), 9)


def test_59_0_counts_garments_with_sewn_totals_in_range():
    rows = [
        _row59(1, 1, "2024-01-01", "W", 5000),
        _row59(2, 2, "2024-01-01", "W", 25000),
        _row59(3, 2, "2024-01-01", "W", -5000, "Wren"),
        _row59(4, 3, "2024-01-01", "W", 20001),
        _row59(5, 4, "2024-01-01", "C", 10000),
    ]
    _check(59, 0, (rows,), 2)


def test_59_1_gives_the_gap_between_the_two_highest_counts():
    rows = [
        _row59(1, 1, "2024-01-01", "F", 1, "Wren"),
        _row59(2, 2, "2024-01-01", "F", 1, "Wren"),
        _row59(3, 2, "2024-01-02", "F", 1, "Wren"),
        _row59(4, 3, "2024-01-01", "F", 1, "Wren"),
        _row59(5, 1, "2024-01-01", "F", 1, "Finch"),
        _row59(6, 4, "2024-01-01", "C", 1, "Finch"),
    ]
    _check(59, 1, (rows,), 2)
    tie = rows + [_row59(7, 2, "2024-01-01", "F", 1, "Finch"), _row59(8, 3, "2024-01-01", "F", 1, "Finch")]
    _check(59, 1, (tie,), 0)
    _check(59, 1, ([],), 0)


def test_59_2_counts_months_with_all_five_ateliers():
    places = ["Linnet", "Wren", "Plover", "Siskin", "Finch"]
    rows = [_row59(i, i, "2024-01-0" + str(i + 1), "M", 1, p) for i, p in enumerate(places)]
    rows += [_row59(10 + i, i, "2025-01-10", "J", 1, p) for i, p in enumerate(places[:4])]
    rows += [_row59(20, 9, "2024-02-10", "J", 1, "Finch")]
    _check(59, 2, (rows,), 1)


def test_59_3_sums_unnoted_fees_of_garments_at_two_ateliers():
    rows = [
        _row59(1, 1, "2024-01-01", "M", 100, "Linnet"),
        _row59(2, 1, "2024-01-02", "C", -30, "Wren"),
        _row59(3, 1, "2024-01-02", "C", 1000, "Wren", note=""),
        _row59(4, 2, "2024-01-01", "M", 500, "Linnet"),
        _row59(5, 2, "2024-01-02", "M", 500, "Linnet"),
    ]
    _check(59, 3, (rows,), 70)


@pytest.mark.parametrize(("domain", "index"), [(56, 0), (57, 4), (59, -1)])
def test_unknown_question_raises(domain, index):
    with pytest.raises(ValueError):
        answer(domain, index, ([],))
