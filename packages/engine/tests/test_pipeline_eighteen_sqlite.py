"""Tests of the SQLite reference of the eighteenth pipeline study on small hand-made rows."""

import importlib.util
import pathlib

import pytest

MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / "trial" / "pipeline_eighteen_sqlite.py"

SCREENINGS = [
    (1, 1, "2024-02-03", "S", 10, -5, "x", "Odeum", False),
    (2, 1, "2024-04-01", "S", 20, 100, None, "Odeum", True),
    (3, 2, "2024-12-31", "O", -3, -1, "", "Regal", True),
    (4, 2, "2023-03-31", "O", 7, 0, "n", "Lyric", False),
    (5, 3, "2024-07-15", "S", 4, 50, "n", "Regal", False),
    (6, 3, "2020-01-01", "S", 30, 10, "n", "Odeum", False),
]

PROPOSALS = [
    (1, "2020-01-10", 100, "Galactic"),
    (2, "2020-01-05", 0, "Galactic"),
    (3, "2021-06-01", 5, "Stellar"),
    (4, "2022-01-01", 5, "Planetary"),
]

OBSERVATIONS = [
    (1, 1, "2020-01-12", "E", 2, 0, None, "Kepler", False),
    (2, 1, "2020-01-15", "C", 3, 0, None, "Halley", False),
    (3, 1, "2020-01-20", "E", 1, 0, None, "Kepler", False),
    (4, 1, "2020-02-01", "C", 5, 0, None, "Kepler", False),
    (5, 2, "2020-01-01", "E", -4, 0, None, "Herschel", False),
    (6, 2, "2020-01-02", "C", 2, 0, None, "Herschel", False),
    (7, 3, "2021-06-03", "C", 2, 0, None, "Halley", False),
    (8, 3, "2021-06-04", "J", 9, 0, None, "Halley", False),
]

GAMES = [
    (1, 1, "2019-03-05", "W", 40, 100, None, "Ruy", True),
    (2, 2, "2019-03-09", "L", 40, -30, "", "Ruy", False),
    (3, 3, "2020-05-01", "W", 40, 50, "n", "Caro", False),
    (4, 1, "2021-07-07", "D", 39, 20, "n", "Ruy", False),
    (5, 2, "2020-01-01", "W", 39, 0, "n", "Ruy", False),
    (6, 4, "2020-08-08", "W", 55, -10, "n", "Petrov", False),
]

EXPECTED = [
    (84, 0, 30),
    (84, 1, 8),
    (84, 2, 182),
    (84, 3, 24),
    (85, 0, 3),
    (85, 1, 6),
    (85, 2, 16),
    (85, 3, 9),
    (86, 0, 2),
    (86, 1, 2),
    (86, 2, 20),
    (86, 3, 10),
]


@pytest.fixture(scope="module")
def reference():
    spec = importlib.util.spec_from_file_location("pipeline_eighteen_sqlite_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _visible(domain: int, reverse: bool) -> tuple[list[tuple], ...]:
    def order(rows: list[tuple]) -> list[tuple]:
        return list(reversed(rows)) if reverse else list(rows)

    if domain == 84:
        return (order(SCREENINGS),)
    if domain == 85:
        return (order(PROPOSALS), order(OBSERVATIONS))
    return (order(GAMES),)


@pytest.mark.parametrize(("domain", "index", "expected"), EXPECTED)
@pytest.mark.parametrize("reverse", [False, True])
def test_answer_matches_hand_calculation(reference, domain, index, expected, reverse):
    value = reference.answer(domain, index, _visible(domain, reverse))
    assert type(value) is int
    assert value == expected


@pytest.mark.parametrize(("domain", "index"), [(d, i) for d in (84, 85, 86) for i in range(4)])
def test_empty_population_gives_zero(reference, domain, index):
    visible = ([], []) if domain == 85 else ([],)
    if (domain, index) == (86, 2):
        # Every month of every year ties at zero, so January is chosen eight times.
        assert reference.answer(domain, index, visible) == 8
    else:
        assert reference.answer(domain, index, visible) == 0


def test_spread_floors_the_standard_deviation(reference):
    rows = [
        (1, 1, "2024-01-01", "S", 0, 0, "n", "Palace", False),
        (2, 1, "2024-01-02", "S", 3, 0, "n", "Palace", False),
        (3, 1, "2024-01-03", "S", -3, 0, "n", "Lyric", False),
    ]
    # Palace: values 0 and 3, standard deviation 1.5, floored to 1; the other three give 0.
    assert reference.answer(84, 1, (rows,)) == 1


def test_open_days_count_overlaps_once(reference):
    parents = [(1, "2020-01-01", 0, "Galactic"), (2, "2020-01-03", 0, "Stellar")]
    details = [
        (1, 1, "2020-01-04", "E", 1, 0, None, "Kepler", False),
        (2, 2, "2020-01-06", "E", 1, 0, None, "Halley", False),
    ]
    assert reference.answer(85, 2, (parents, details)) == 6


@pytest.mark.parametrize(("domain", "index"), [(83, 0), (87, 1), (84, 4), (85, -1), (86, 5)])
def test_unknown_domain_or_index_raises(reference, domain, index):
    with pytest.raises(ValueError):
        reference.answer(domain, index, ([],))
