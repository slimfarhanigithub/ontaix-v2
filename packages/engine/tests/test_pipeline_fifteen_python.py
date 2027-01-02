"""Tests of the plain Python reference of the pipeline-fifteen study, on small invented rows."""

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_fifteen_python.py"
_SPEC = importlib.util.spec_from_file_location("pipeline_fifteen_python_under_test", _PATH)
reference = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(reference)


def _passage(pid, boat, day, code, boaters=1, cents=0, place="Anchor", note=None):
    return (pid, boat, day, code, boaters, cents, note, place, note == "HOLD")


def _firing(fid, studio, day, code, pieces=1, cents=0, kiln="Ember"):
    return (fid, studio, day, code, pieces, cents, None, kiln, False)


def _survey(sid, bridge, day, code, bolts=0, cents=0, place="Millrace"):
    return (sid, bridge, day, code, bolts, cents, None, place, True)


def _both_orders(domain, index, visible):
    forward = reference.answer(domain, index, visible)
    backward = reference.answer(domain, index, tuple(list(reversed(table)) for table in visible))
    assert type(forward) is int
    assert forward == backward
    return forward


def test_75_0_minimum_boaters_on_cleared_passages():
    rows = [
        _passage(1, 10, "2020-01-01", "C", 2),
        _passage(2, 10, "2020-01-02", "C", 3),
        _passage(3, 11, "2020-01-01", "C", 2),
        _passage(4, 11, "2020-01-03", "C", -5),
        _passage(5, 12, "2020-01-01", "W", 9),
        _passage(6, 13, "2021-01-01", "C", 1),
        _passage(7, 14, "2021-01-01", "C", 7),
        _passage(8, 14, "2021-01-02", "W", 0),
    ]
    assert _both_orders(75, 0, (rows,)) == 2


def test_75_1_largest_pair_count():
    rows = [
        _passage(1, 1, "2020-01-01", "W", place="Anchor"),
        _passage(2, 1, "2020-01-02", "S", place="Beacon"),
        _passage(3, 2, "2020-01-01", "T", place="Anchor"),
        _passage(4, 2, "2020-01-02", "C", place="Beacon"),
        _passage(5, 2, "2020-01-03", "C", place="Davit"),
        _passage(6, 3, "2020-01-03", "C", place="Davit"),
        _passage(7, 3, "2020-01-03", "C", place="Capstan"),
    ]
    assert _both_orders(75, 1, (rows,)) == 2
    assert _both_orders(75, 1, ([],)) == 0


def test_75_2_day_of_year_sum():
    rows = [
        _passage(1, 1, "2020-03-01", "C"),
        _passage(2, 1, "2020-02-29", "W"),
        _passage(3, 2, "2020-12-31", "C"),
        _passage(4, 2, "2021-03-01", "C"),
        _passage(5, 3, "2024-01-05", "C"),
    ]
    assert _both_orders(75, 2, (rows,)) == 61 + 60 + 5


def test_75_3_comes_back_next_year():
    rows = [
        _passage(1, 1, "2019-12-31", "W"),
        _passage(2, 1, "2020-01-01", "W"),
        _passage(3, 2, "2019-05-01", "W"),
        _passage(4, 2, "2021-05-01", "W"),
        _passage(5, 3, "2026-05-01", "C"),
        _passage(6, 4, "2022-05-01", "C"),
        _passage(7, 4, "2022-06-01", "C"),
        _passage(8, 4, "2023-06-01", "S"),
    ]
    assert _both_orders(75, 3, (rows,)) == 2


def test_76_0_sixth_firing_and_later():
    firings = [_firing(i, 1, f"2020-01-{i:02d}", "L", cents=10 * i) for i in range(1, 8)]
    firings.append(_firing(20, 1, "2020-01-06", "F", cents=-1000))
    firings += [_firing(30 + i, 2, "2020-01-01", "L", cents=5) for i in range(5)]
    parents = [(1, "2019-01-01", 0, "Alderton"), (2, "2019-01-01", 0, "Beckford")]
    assert _both_orders(76, 0, (parents, firings)) == 60 + 70 - 1000 + 0


def test_76_1_leader_changes_with_ties():
    firings = [
        _firing(1, 1, "2019-05-01", "F", 5, kiln="Flint"),
        _firing(2, 1, "2021-05-01", "F", 3, kiln="Slate"),
        _firing(3, 1, "2021-05-01", "F", 3, kiln="Flint"),
        _firing(4, 1, "2022-05-01", "F", -2, kiln="Flint"),
        _firing(5, 1, "2023-05-01", "L", 99, kiln="Slate"),
    ]
    assert _both_orders(76, 1, ([(1, "2019-01-01", 0, "Calloway")], firings)) == 3


def test_76_2_first_of_april_count():
    parents = [(1, "2020-04-01", 0, "Alderton"), (2, "2020-03-31", 0, "Dunsfold")]
    firings = [
        _firing(1, 1, "2022-04-01", "G", kiln="Flint"),
        _firing(2, 2, "2020-04-01", "G", kiln="Flint"),
        _firing(3, 2, "2019-04-01", "G", kiln="Flint"),
        _firing(4, 2, "2025-04-01", "G", kiln="Ember"),
        _firing(5, 1, "2025-04-01", "F", kiln="Flint"),
    ]
    assert _both_orders(76, 2, (parents, firings)) == 2 + 1


def test_76_3_half_of_largest_loaded():
    firings = [
        _firing(1, 1, "2020-01-01", "L", 9, kiln="Ember"),
        _firing(2, 1, "2020-01-01", "L", 3, kiln="Ember"),
        _firing(3, 1, "2020-01-01", "U", 5, kiln="Ember"),
        _firing(4, 1, "2020-01-01", "U", 4, kiln="Ember"),
        _firing(5, 1, "2020-01-01", "L", -4, kiln="Flint"),
        _firing(6, 1, "2020-01-01", "U", -2, kiln="Flint"),
        _firing(7, 1, "2020-01-01", "U", -3, kiln="Flint"),
        _firing(8, 1, "2020-01-01", "U", 100, kiln="Slate"),
    ]
    assert _both_orders(76, 3, ([(1, "2019-01-01", 0, "Alderton")], firings)) == 2


def test_77_0_distance_from_one_thousand_euros():
    rows = [
        _survey(1, 1, "2021-03-01", "H", cents=-5000, place="Weirside"),
        _survey(2, 1, "2024-06-30", "S", cents=150000, place="Holloway"),
        _survey(3, 1, "2024-07-01", "S", cents=150000, place="Holloway"),
        _survey(4, 1, "2022-01-01", "C", cents=1, place="Holloway"),
        _survey(5, 1, "2022-01-01", "S", cents=1, place="Millrace"),
    ]
    assert _both_orders(77, 0, (rows,)) == 105000 + 50000


def test_77_1_head_to_head_wins():
    rows = [_survey(y, 1, f"{2019 + y}-06-01", "S", cents=10, place="Millrace") for y in range(5)]
    rows.append(_survey(50, 1, "2019-06-01", "P", cents=-1, place="Fordham"))
    assert _both_orders(77, 1, (rows,)) == 4


def test_77_2_closed_months_without_patch():
    rows = [
        _survey(1, 1, "2020-01-01", "C"),
        _survey(2, 1, "2020-01-31", "C"),
        _survey(3, 1, "2020-02-01", "C"),
        _survey(4, 2, "2020-02-28", "H", place="Fordham"),
        _survey(5, 1, "2021-02-01", "C"),
        _survey(6, 1, "2021-03-01", "H"),
    ]
    assert _both_orders(77, 2, (rows,)) == 2


def test_77_3_bolts_of_selected_bridges():
    rows = [
        _survey(1, 1, "2020-01-01", "H", cents=10),
        _survey(2, 1, "2020-01-01", "C", bolts=4),
        _survey(3, 1, "2020-01-01", "V", bolts=-1),
        _survey(4, 1, "2020-01-01", "P", bolts=100),
        _survey(5, 2, "2020-01-01", "H", cents=5),
        _survey(6, 2, "2020-01-01", "S", cents=5),
        _survey(7, 2, "2020-01-01", "C", bolts=50),
        _survey(8, 3, "2020-01-01", "S", cents=-3),
        _survey(9, 3, "2020-01-01", "V", bolts=7),
    ]
    assert _both_orders(77, 3, (rows,)) == 4 - 1 + 7


@pytest.mark.parametrize(("domain", "index"), [(74, 0), (75, 4), (76, -1), (77, True), (75.0, 0)])
def test_unknown_question_raises(domain, index):
    with pytest.raises(ValueError):
        reference.answer(domain, index, ([],))
