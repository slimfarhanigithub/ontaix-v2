"""Tests of the plain Python reference of the fourteenth multistage study, on small invented rows."""

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_eighteen_python.py"
_SPEC = importlib.util.spec_from_file_location("pipeline_eighteen_python_under_test", _PATH)
reference = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(reference)


def _film(sid, day, code, seats, cents, note, place):
    unchecked = note is None or note.strip(" \t") == ""
    return (sid, 1, day, code, seats, cents, note, place, unchecked)


def _obs(oid, proposal, day, code, exposures, place, note=None):
    held = note is not None and "HOLD" in note.split("\n")
    return (oid, proposal, day, code, exposures, 0, note, place, held)


def _game(gid, player, day, code, moves, cents, place, note="x"):
    return (gid, player, day, code, moves, cents, note, place, note is None)


FILM = [
    _film(1, "2024-02-03", "S", 10, -5, "ok", "Odeum"),
    _film(2, "2024-02-03", "S", 4, 100, None, "Odeum"),
    _film(3, "2024-04-01", "O", 7, -1, None, "Regal"),
    _film(4, "2024-12-31", "O", -3, 0, " \t", "Lyric"),
    _film(5, "2023-05-05", "S", 1, 50, "fine", "Regal"),
    _film(6, "2023-05-05", "S", 6, 70, "fine", "Lyric"),
    _film(7, "2023-05-05", "S", 99, -9, None, "Elsewhere"),
]


def _answers(domain, visible):
    return [reference.answer(domain, i, visible) for i in range(4)]


def test_film_answers():
    # q0: row1 (A only) 10, row2 (B only) 4, row3 both, row4 B only -3 -> 11.
    # q1: Odeum {10, 4} std 3, Regal {1} 0, Lyric {6} 0, Palace none 0 -> 3.
    # q2: 1 April is day 1; 31 December is day 92 -> 93.
    # q3: max S takings Odeum 100, Regal 50, Lyric 70; min 50; rows with cents >= 50: 4 + 1 + 6 = 11.
    assert _answers(84, (FILM,)) == [11, 3, 93, 11]


def test_film_spread_floors():
    rows = [
        _film(1, "2020-01-01", "S", 0, 1, "n", "Palace"),
        _film(2, "2020-01-01", "S", 1, 1, "n", "Palace"),
        _film(3, "2020-01-01", "S", 5, 1, "n", "Palace"),
    ]
    # Mean 2, squared distances 4, 1, 9 -> variance 14/3, std 2.16 -> 2.
    assert reference.answer(84, 1, (rows,)) == 2
    assert reference.answer(84, 2, (rows,)) == 0


PROPOSALS = [
    (1, "2024-01-10", 500, "Galactic"),
    (2, "2024-01-05", 300, "Galactic"),
    (3, "2023-06-01", 100, "Stellar"),
    (4, "2022-01-01", 100, "Nowhere"),
]
OBSERVATIONS = [
    _obs(1, 1, "2024-01-12", "E", 2, "Kepler"),
    _obs(2, 1, "2024-01-11", "C", 3, "Halley"),
    _obs(3, 1, "2024-01-13", "E", 5, "Herschel"),
    _obs(4, 2, "2024-01-01", "E", 1, "Kepler"),
    _obs(5, 2, "2024-01-02", "C", -4, "Kepler"),
    _obs(6, 3, "2023-06-03", "C", 2, "Halley"),
    _obs(7, 3, "2023-06-04", "C", 2, "Moon"),
]


def test_telescope_answers():
    # q0: proposal 1 has three qualifying rows -> 3 pairs; proposal 3 has one -> 3.
    # q1: Kepler {2}, Halley {1, 3}, Herschel {} -> 3 + 1 + 2 = 6.
    # q2: proposal 1 from 10 to 13 January (4 days), proposal 2 from 1 to 5 January (5 days) -> 9.
    # q3: Galactic picks 2 (earlier day): 1 - 4; Stellar picks 3: 2 -> -1.
    assert _answers(85, (PROPOSALS, OBSERVATIONS)) == [3, 6, 9, -1]


def test_telescope_empty():
    assert _answers(85, (PROPOSALS, [])) == [0, 0, 0, 0]


GAMES = [
    _game(1, 1, "2019-03-01", "W", 40, 100, "Ruy"),
    _game(2, 2, "2019-05-01", "W", 40, 50, "Ruy"),
    _game(3, 3, "2020-02-01", "W", 40, 999, "Caro"),
    _game(4, 1, "2021-03-01", "L", 39, -30, "Ruy"),
    _game(5, 2, "2022-07-01", "D", 39, 10, "Ruy"),
    _game(6, 3, "2020-02-02", "A", 45, -999, "Caro"),
    _game(7, 4, "2021-01-01", "L", 45, 5, "Mars"),
]


def test_tournament_answers():
    # q0: (Ruy, 40) has two rows -> 2.
    # q1: player 1 two years one hall, player 2 two years one hall, player 3 one year one hall -> 2.
    # q2: 2019 March; 2020 February nets 0, a tie with every month -> January; 2021 January (March is -30);
    # 2022 July; 2023 to 2026 January -> 3 + 1 + 1 + 7 + 4 = 16.
    # q3: 2019 has two new winners (players 1 and 2): 100 - 30 + 50 + 10 = 130.
    assert _answers(86, (GAMES,)) == [2, 2, 16, 130]


def test_order_independence():
    assert _answers(84, (FILM[::-1],)) == _answers(84, (FILM,))
    assert _answers(85, (PROPOSALS[::-1], OBSERVATIONS[::-1])) == _answers(85, (PROPOSALS, OBSERVATIONS))
    assert _answers(86, (GAMES[::-1],)) == _answers(86, (GAMES,))


def test_result_types_are_int():
    for value in _answers(86, (GAMES,)) + _answers(84, ([],)):
        assert type(value) is int


@pytest.mark.parametrize(("domain", "index"), [(83, 0), (84, 4), (85, -1), (86, 5)])
def test_unknown_question_raises(domain, index):
    with pytest.raises(ValueError):
        reference.answer(domain, index, ([], []))
