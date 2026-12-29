from trial.bicycle_truth import answers


def session(i, code, minutes, cents, station="Forum", hold=False, day=1, bike=1):
    note = "HOLD" if hold else None
    return i, bike, f"2025-01-{day:02}", code, minutes, cents, note, station, hold


def test_empty_and_zero_denominators():
    assert answers([]) == (0,) * 9
    assert answers([session(1, "H", 0, 4)]) == (0,) * 9


def test_signed_limits_and_wide_sums():
    n = 1 << 63
    rows = [
        session(1, "H", 1, -n, hold=True),
        session(2, "H", n - 1, n - 1),
        session(3, "R", 3, n - 1, hold=True),
        session(4, "R", 4, n - 1, hold=True),
    ]
    assert answers(rows) == (1 - 2 * n, 0, 1, 2 * n - 2, 0, 0, -n, 1, n)


def test_negative_rate_tie_zero_minutes_pooled_means_and_lower_median():
    rows = [
        session(1, "H", 2, -4),
        session(2, "H", 0, 2),
        session(3, "R", 1, 11),
        session(4, "H", 1, -1, "Park"),
        session(5, "R", 7, -9, "Park"),
        session(6, "T", 6, -1, "Park"),
    ]
    assert answers(reversed(rows)) == (-6, 6, 0, 11, 20, 52, 0, 6, 10)


def test_closing_day_from_all_categories_and_hold_ties():
    rows = [
        session(1, "S", 50, 0, day=1),
        session(2, "S", 1, 9, hold=True, day=2),
        session(3, "T", 2, -9, hold=True, day=8),
        session(4, "S", 2, 9, hold=True, day=9),
        session(5, "H", 1, 1, day=15, bike=2),
    ]
    result = answers(rows)
    assert result[1:3] == (-1, 1)
    assert result[6] == -9


def test_integer_rate_comparison_beyond_float_precision():
    high = 1 << 62
    rows = [
        session(1, "H", high, high),
        session(2, "H", high, high + 1, "Park"),
        session(3, "R", 1, 8, "Park", hold=True),
    ]
    assert answers(rows)[3] == 8
