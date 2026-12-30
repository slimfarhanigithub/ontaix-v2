"""Tests of the SQLite reference of the ninth multistage study, on small invented rows."""

import importlib.util
import pathlib

import pytest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "trial" / "pipeline_thirteen_sqlite.py"
_SPEC = importlib.util.spec_from_file_location("pipeline_thirteen_sqlite_under_test", _PATH)
ref = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ref)


def _row(i, entity, day, code, qty, cents, place, note=None):
    return (i, entity, day, code, qty, cents, note, place, False)


def _both(domain, index, visible):
    forwards = ref.answer(domain, index, visible)
    backwards = ref.answer(domain, index, tuple(list(reversed(t)) for t in visible))
    assert forwards == backwards
    assert type(forwards) is int
    return forwards


def test_unknown_domain_or_index():
    with pytest.raises(ValueError):
        ref.answer(72, 0, ([],))
    with pytest.raises(ValueError):
        ref.answer(69, 4, ([],))


def test_69_0_boundary_and_signs():
    rows = [
        _row(1, 1, "2022-01-01", "L", 5, 30000, "Stratus"),
        _row(2, 1, "2022-12-31", "H", 3, 29999, "Stratus"),
        _row(3, 2, "2022-06-01", "L", -2, -40000, "Stratus"),
        _row(4, 2, "2023-01-01", "L", 100, 50000, "Stratus"),
        _row(5, 2, "2022-06-01", "T", 100, 50000, "Stratus"),
        _row(6, 2, "2022-06-01", "L", 100, 50000, "Nimbus"),
    ]
    assert _both(69, 0, (rows,)) == 5 - 3 - (-2)


def test_69_1_years_and_ties():
    rows = [
        _row(1, 1, "2019-05-01", "L", 4, 0, "Cumulus"),
        _row(2, 1, "2019-05-01", "L", 3, 0, "Cirrus"),
        _row(3, 1, "2020-05-01", "L", 2, 0, "Cumulus"),
        _row(4, 1, "2020-05-01", "L", 2, 0, "Stratus"),
        _row(5, 1, "2021-05-01", "L", -1, 0, "Stratus"),
        _row(6, 1, "2022-05-01", "T", 9, 0, "Cumulus"),
    ]
    assert _both(69, 1, (rows,)) == 2


def test_69_2_iso_weeks():
    rows = [
        _row(1, 1, "2024-12-29", "H", 1, 0, "Cirrus"),
        _row(2, 1, "2024-12-30", "H", 1, 0, "Cirrus"),
        _row(3, 1, "2025-01-05", "H", 1, 0, "Nimbus"),
        _row(4, 1, "2025-01-06", "H", 1, 0, "Nimbus"),
        _row(5, 1, "2025-12-28", "H", 1, 0, "Nimbus"),
        _row(6, 1, "2025-12-29", "H", 1, 0, "Nimbus"),
        _row(7, 1, "2025-03-03", "L", 1, 0, "Nimbus"),
    ]
    assert _both(69, 2, (rows,)) == 3


def test_69_3_two_steps():
    rows = [
        _row(1, 1, "2022-03-01", "G", 0, 0, "Cirrus"),
        _row(2, 1, "2023-03-01", "L", 10, 0, "Cirrus"),
        _row(3, 2, "2021-03-01", "G", 0, 0, "Cirrus"),
        _row(4, 2, "2023-03-01", "L", 7, 0, "Nimbus"),
        _row(5, 3, "2022-03-01", "L", 0, 0, "Cirrus"),
        _row(6, 3, "2023-12-31", "L", -2, 0, "Cirrus"),
        _row(7, 3, "2023-12-31", "T", 50, 0, "Cirrus"),
    ]
    assert _both(69, 3, (rows,)) == 5


def test_70_0_rounding():
    parents = [(1, "2020-01-01", 10000, "Ashcombe"), (2, "2020-01-01", 9999, "Dunstan")]
    details = [
        _row(1, 1, "2023-02-01", "K", 1, 0, "Spring"),
        _row(2, 2, "2023-02-01", "K", 7, 0, "Spring"),
        _row(3, 1, "2023-02-01", "K", 99, 0, "Upper"),
    ]
    assert _both(70, 0, (parents, details)) == 13
    details.append(_row(4, 1, "2023-02-01", "K", -2, 0, "Spring"))
    assert _both(70, 0, (parents, details)) == -17
    details.append(_row(5, 2, "2023-02-01", "K", -6, 0, "Spring"))
    assert _both(70, 0, (parents, details)) == 0


def test_70_1_rank_with_ties_and_empty_parish():
    parents = [
        (1, "2020-01-01", 0, "Ashcombe"),
        (2, "2020-01-01", 0, "Burleigh"),
        (3, "2020-01-01", 0, "Dunstan"),
    ]
    details = [
        _row(1, 1, "2023-02-01", "K", 5, 0, "Spring"),
        _row(2, 2, "2023-02-01", "K", -1, 0, "Spring"),
        _row(3, 3, "2023-02-01", "S", 9, 0, "Spring"),
    ]
    assert _both(70, 1, (parents, details)) == 2


def test_70_2_anniversaries():
    parents = [(1, "2020-02-29", 0, "Ashcombe"), (2, "2021-06-15", 0, "Burleigh")]
    details = [
        _row(1, 1, "2021-02-28", "K", 100, 0, "Spring"),
        _row(2, 1, "2021-03-01", "K", 1, 0, "Spring"),
        _row(3, 1, "2022-02-28", "K", 2, 0, "Spring"),
        _row(4, 1, "2022-03-01", "K", 100, 0, "Spring"),
        _row(5, 2, "2022-06-15", "K", 4, 0, "Lower"),
        _row(6, 2, "2023-06-14", "K", -8, 0, "Lower"),
        _row(7, 2, "2023-06-15", "K", 100, 0, "Lower"),
        _row(8, 2, "2022-07-01", "S", 100, 0, "Lower"),
    ]
    assert _both(70, 2, (parents, details)) == 1 + 2 + 4 - 8


def test_70_3_price_and_rounding():
    parents = [(1, "2020-01-01", 0, "Ashcombe")]
    details = [
        _row(1, 1, "2022-02-01", "K", 2, 15, "Spring"),
        _row(2, 1, "2023-02-01", "K", 1, 999, "Spring"),
    ]
    assert _both(70, 3, (parents, details)) == 8
    details.append(_row(3, 1, "2023-02-01", "K", -2, 0, "Upper"))
    assert _both(70, 3, (parents, details)) == -8
    details.append(_row(4, 1, "2022-02-01", "K", -2, 0, "Upper"))
    assert _both(70, 3, (parents, details)) == 0


def test_71_0_weights_and_window():
    rows = [
        _row(1, 1, "2024-03-01", "N", 5, 0, "Quarto"),
        _row(2, 1, "2025-02-28", "R", -10, 0, "Quarto"),
        _row(3, 1, "2024-02-29", "N", 100, 0, "Quarto"),
        _row(4, 1, "2024-06-01", "I", 100, 0, "Quarto"),
        _row(5, 1, "2024-06-01", "R", 3, 0, "Quarto"),
        _row(6, 1, "2024-06-01", "R", 100, 0, "Folio"),
    ]
    assert _both(71, 0, (rows,)) == 5 - 20 + 6


def test_71_1_benchmark():
    rows = [
        _row(1, 1, "2024-01-01", "I", 0, 0, "Vellum"),
        _row(2, 1, "2024-02-01", "I", 0, 0, "Vellum"),
        _row(3, 2, "2024-02-01", "I", 0, 0, "Vellum"),
        _row(4, 1, "2024-02-01", "I", 0, 0, "Parchment"),
        _row(5, 3, "2024-12-31", "I", 0, 0, "Folio"),
        _row(6, 3, "2025-01-01", "I", 0, 0, "Quarto"),
    ]
    assert _both(71, 1, (rows,)) == (2 - 1) + (1 - 1) + (0 - 1) + (0 - 1)


def test_71_2_days_left():
    rows = [
        _row(1, 1, "2024-12-31", "Q", 0, 0, "Folio"),
        _row(2, 1, "2024-12-30", "Q", 0, 0, "Folio"),
        _row(3, 2, "2024-12-30", "Q", 0, 0, "Folio"),
        _row(4, 2, "2024-01-01", "Q", 0, 0, "Folio"),
        _row(5, 2, "2023-12-31", "Q", 0, 0, "Folio"),
        _row(6, 2, "2024-01-01", "N", 0, 0, "Folio"),
    ]
    assert _both(71, 2, (rows,)) == 0 + 1 + 1 + 365


def test_71_3_earliest_year_on_tie():
    rows = [
        _row(1, 1, "2020-05-01", "D", 0, 50, "Vellum"),
        _row(2, 1, "2021-05-01", "D", 0, 80, "Folio"),
        _row(3, 1, "2021-05-01", "D", 0, -30, "Folio"),
        _row(4, 1, "2020-05-01", "R", 0, 0, "Octavo"),
        _row(5, 1, "2020-06-01", "R", 0, 0, "Octavo"),
        _row(6, 2, "2020-06-01", "R", 0, 0, "Octavo"),
        _row(7, 3, "2021-06-01", "R", 0, 0, "Octavo"),
    ]
    assert _both(71, 3, (rows,)) == 2


def test_71_3_all_years_negative_picks_empty_year():
    rows = [
        _row(1, 1, "2019-05-01", "D", 0, -5, "Vellum"),
        _row(2, 1, "2020-05-01", "R", 0, 0, "Octavo"),
        _row(3, 1, "2019-05-01", "R", 0, 0, "Octavo"),
        _row(4, 2, "2020-07-01", "R", 0, 0, "Octavo"),
    ]
    assert _both(71, 3, (rows,)) == 2
