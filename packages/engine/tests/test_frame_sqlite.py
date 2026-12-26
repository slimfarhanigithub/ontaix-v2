"""Hand-computed examples independent of the frame calibration populations."""

import pytest

from trial.frame_sqlite import answer


@pytest.mark.parametrize("domain", [51, 52, 53])
def test_empty(domain: int) -> None:
    visible = ([], []) if domain == 52 else ([],)
    assert [answer(domain, i, visible) for i in range(4)] == [0, 0, 0, 0]


@pytest.mark.parametrize(("domain", "index"), [(50, 0), (51, -1), (52, 4), (53, 4)])
def test_unknown(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        answer(domain, index, ())


def test_dye_treatments() -> None:
    a, b, c, d = "2024-02-28", "2024-02-29", "2024-03-01", "2024-03-02"
    rows = [
        (1, 1, a, "T", 7, -3, "review\nHOLD", "Madder", True),
        (2, 1, a, "X", 0, -6, None, "Flax", False),
        (3, 1, b, "R", 0, -14, "HOLD", "Amber", True),
        (4, 1, c, "X", -2, 2, None, "Lichen", False),
        (5, 1, c, "R", 0, 500, None, "Flax", False),
        (6, 1, a, "R", 0, 300, None, "Flax", False),
        (7, 1, d, "X", 0, 0, None, "Flax", False),
        (8, 2, a, "T", 50, 1, "HOLD ", "Madder", False),
        (9, 3, a, "X", 40, -1, "HOLD", "Lichen", True),
        (10, 2, a, "S", 0, 0, None, "Amber", False),
        (11, 3, a, "S", 0, 0, None, "Amber", False),
        (12, 4, b, "R", 0, 0, None, "Flax", False),
    ]
    # Only batch 1 has both costs (-3 > -4). Its open interval contains leap day.
    assert [answer(51, i, (rows,)) for i in range(4)] == [5, 1, 1, -14]


def test_work_orders() -> None:
    a, b, c = "2025-01-01", "2025-01-07", "2025-01-08"
    orders = [
        (1, a, 20, "Basin"),
        (2, a, -9, "Basin"),
        (3, a, 0, "Orchard"),
        (4, a, -8, "Orchard"),
        (5, a, 0, "Heath"),
    ]
    rows = [
        (1, 1, a, "P", 10, 25, " \t", "Spindle", True),
        (2, 1, a, "A", 10, 0, None, "Spindle", True),
        (3, 1, a, "A", 10, 0, None, "Spindle", True),
        (4, 1, a, "K", 10, 0, None, "Spindle", True),
        (5, 1, a, "C", 10, 0, "ok", "Piston", False),
        (6, 3, b, "C", 6, 13, "\n", "Piston", False),
        (7, 3, a, "A", 2, -5, None, "Pulley", True),
        (8, 4, c, "C", 3, 0, None, "Piston", True),
        (9, 5, a, "P", 9, 0, "ok", "Spindle", False),
        (10, 5, a, "C", 0, 0, None, "Pulley", True),
        (11, 5, "2024-12-31", "C", 0, 0, None, "Pulley", True),
    ]
    # Order 2 wins Basin with zero minutes. Both Orchard orders overrun by 8.
    assert [answer(52, i, (orders, rows)) for i in range(4)] == [2, 1, 2, 11]


def test_notes_and_network_totals() -> None:
    a = "2024-12-30"
    rows = [
        (1, 1, a, "D", 10, 0, "HOLD", "Ridge", True),
        (2, 1, a, "D", 2, 0, "HOLD\n", "Ridge", False),
        (3, 2, a, "L", 3, 0, None, "Marsh", False),
        (4, 2, a, "L", 2, 0, "HOLD", "Marsh", True),
    ]
    assert answer(53, 0, (rows,)) == 2
    assert answer(53, 1, (rows,)) == 12
    for i, network in enumerate(("Dune", "Prairie", "Estuary"), start=5):
        rows.append((i, 1, a, "V", 6, 0, None, network, False))
    assert answer(53, 1, (rows,)) == 7


def test_leak_weeks_and_daily_minimums() -> None:
    a, b, c, d = "2024-12-30", "2025-01-05", "2025-01-06", "2025-01-07"
    rows = [
        (1, 1, a, "W", 0, 0, None, "Ridge", False),
        (2, 1, a, "W", 0, 0, None, "Ridge", False),
        (3, 2, b, "W", 0, 0, None, "Ridge", False),
        (4, 3, c, "W", 0, 0, None, "Ridge", False),
        (5, 1, a, "V", -40, 0, None, "Ridge", False),
        (6, 1, c, "V", 5, 0, None, "Ridge", False),
        (7, 1, c, "V", 4, 0, None, "Ridge", False),
        (8, 1, d, "V", 8, 0, None, "Ridge", False),
        (9, 2, a, "V", -2, 0, None, "Ridge", False),
        (10, 2, c, "V", 3, 0, None, "Ridge", False),
        (11, 2, d, "V", -5, 0, "HOLD", "Ridge", True),
        (12, 3, d, "V", -7, 0, None, "Ridge", False),
        (13, 3, d, "V", -8, 0, None, "Ridge", False),
    ]
    assert answer(53, 2, (rows,)) == 2
    assert answer(53, 3, (rows,)) == 6  # min(9, 8) + min(-2, 3)
