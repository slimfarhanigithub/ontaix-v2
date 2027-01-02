"""Tests of the plain Python reference on small invented rows."""

import pytest

from trial.pipeline_eight_python import answer


def _hive(i, hive, day, code, frames, cents, place, note=None):
    return (i, hive, day, code, frames, cents, note, place, note is None)


def _service(i, booking, day, code, guests, cents, kitchen, note=None):
    return (i, booking, day, code, guests, cents, note, kitchen, note == "HOLD")


def _crossing(i, vessel, day, code, vehicles, cents, terminal, note=None):
    return (i, vessel, day, code, vehicles, cents, note, terminal, False)


HIVES = [
    _hive(1, 10, "2024-02-28", "Q", 6, 500, "Clover"),
    _hive(2, 10, "2024-03-01", "Q", 8, -200, "Linden"),
    _hive(3, 11, "2024-01-01", "Q", 5, 9000, "Clover"),
    _hive(4, 11, "2024-01-05", "Q", 9, 9000, "Heather"),
    _hive(5, 10, "2024-03-02", "H", 4, 0, "Heather"),
    _hive(6, 12, "2023-12-31", "S", 3, 0, "Sage"),
    _hive(7, 12, "2023-12-31", "S", -1, 0, "Sage"),
    _hive(8, 12, "2024-01-01", "S", 2, 0, "Sage"),
    _hive(9, 11, "2024-01-02", "D", 1, 0, "Clover"),
]

BOOKINGS = [
    (1, "2026-03-03", 1000, "Harbour"),
    (2, "2026-03-10", -300, "Old Town"),
    (3, "2026-04-01", 500, "Harbour"),
    (4, "2026-04-02", 50, "Riverside"),
]

SERVICES = [
    _service(1, 1, "2026-03-28", "S", 60, 1000, "Saffron"),
    _service(2, 1, "2026-04-02", "S", 40, 3000, "Juniper"),
    _service(3, 2, "2026-03-31", "S", 120, 2000, "Saffron"),
    _service(4, 2, "2026-03-15", "V", 10, 0, "Fennel"),
    _service(5, 3, "2027-04-15", "S", 99, 2001, "Fennel"),
    _service(6, 3, "2026-04-30", "K", 1, 2000, "Saffron"),
]

CROSSINGS = [
    _crossing(1, 1, "2024-01-31", "T", 5, -50, "Shingle"),
    _crossing(2, 1, "2024-02-29", "L", 40, -10, "Shingle"),
    _crossing(3, 2, "2024-03-01", "X", 20, 900, "Shingle"),
    _crossing(4, 2, "2024-02-01", "L", 41, 100, "Saltmarsh"),
    _crossing(5, 3, "2024-01-31", "T", 10, 70, "Saltmarsh"),
    _crossing(6, 3, "2024-02-15", "X", 10, 1000, "Saltmarsh"),
    _crossing(7, 3, "2024-03-01", "D", 10, 30, "Tern"),
]

EXPECTED = {
    (54, 0): 500 - (-200),
    (54, 1): 1,
    (54, 2): 3 + 4 + 1,
    (54, 3): 2,
    (55, 0): 1000 - 300,
    (55, 1): 1,
    (55, 2): 3,
    (55, 3): 2,
    (56, 0): -10,
    (56, 1): 2,
    (56, 2): 100,
    (56, 3): 4,
}


def _visible(domain, reverse=False):
    def order(rows):
        return list(reversed(rows)) if reverse else list(rows)

    if domain == 54:
        return (order(HIVES),)
    if domain == 55:
        return (order(BOOKINGS), order(SERVICES))
    return (order(CROSSINGS),)


@pytest.mark.parametrize(("domain", "index"), sorted(EXPECTED))
@pytest.mark.parametrize("reverse", [False, True])
def test_answers_on_invented_rows(domain, index, reverse):
    result = answer(domain, index, _visible(domain, reverse))
    assert type(result) is int
    assert result == EXPECTED[(domain, index)]


def test_clover_mean_above_heather_counts_hive():
    rows = [
        _hive(1, 1, "2024-01-01", "H", 3, 0, "Clover"),
        _hive(2, 1, "2024-01-02", "H", 4, 0, "Clover"),
        _hive(3, 1, "2024-01-03", "H", 3, 0, "Heather"),
        _hive(4, 2, "2024-01-01", "H", 3, 0, "Clover"),
        _hive(5, 2, "2024-01-01", "H", 3, 0, "Heather"),
    ]
    assert answer(54, 1, (rows,)) == 1


@pytest.mark.parametrize(("domain", "index"), [(d, i) for d in (54, 55, 56) for i in range(4)])
def test_empty_population_gives_zero(domain, index):
    visible = ([], []) if domain == 55 else ([],)
    assert answer(domain, index, visible) == 0


@pytest.mark.parametrize(("domain", "index"), [(54, 4), (57, 0), (55, -1)])
def test_unknown_question_raises(domain, index):
    with pytest.raises(ValueError):
        answer(domain, index, ([],))
