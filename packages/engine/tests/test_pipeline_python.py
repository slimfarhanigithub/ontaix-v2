"""Hand-built histories for the Python reference, independent of fixture generation."""

import pytest

from trial import pipeline_python


def _row(
    row_id: int,
    key: int,
    code: str,
    area: str,
    day: str = "2024-03-01",
    *,
    units: int = 0,
    cents: int = 0,
    note: str | None = None,
    flag: bool = False,
) -> tuple:
    return row_id, key, day, code, units, cents, note, area, flag


@pytest.mark.parametrize("domain", [51, 52, 53])
@pytest.mark.parametrize("index", range(4))
def test_empty_tables(domain, index):
    visible = ([], []) if domain == 52 else ([],)
    assert pipeline_python.answer(domain, index, visible) == 0


@pytest.mark.parametrize("domain,index", [(50, 0), (54, 2), (51, -1), (52, 4), (53, False), (51.0, 0)])
def test_unknown_questions(domain, index):
    with pytest.raises(ValueError):
        pipeline_python.answer(domain, index, ([],))


def test_complete_rolls_per_positive_fix():
    rows = [
        _row(n, 1, "X", "Amber", units=length) for n, length in enumerate((-25, 0, 24, 25, 49, 50), start=1)
    ]
    rows.append(_row(7, 1, "R", "Amber", units=100))
    assert pipeline_python.answer(51, 0, (rows,)) == 4


def test_lichen_must_beat_each_house_on_distinct_days():
    rows = [
        _row(1, 1, "T", "Lichen"),
        _row(2, 1, "T", "Lichen", "2024-02-29"),
        _row(3, 1, "R", "Amber"),
        _row(4, 1, "R", "Madder"),
        _row(5, 1, "R", "Flax"),
        _row(6, 2, "S", "Lichen"),
        _row(7, 2, "T", "Lichen"),
        _row(8, 2, "X", "Flax"),
        _row(9, 3, "X", "Lichen"),
        _row(10, 4, "R", "Madder"),
    ]
    assert pipeline_python.answer(51, 1, (rows,)) == 2


def test_rinses_require_same_batch_house_and_previous_calendar_day():
    rows = [
        _row(1, 1, "R", "Madder", "2024-01-01"),
        _row(2, 1, "T", "Madder", "2023-12-31"),
        _row(3, 1, "T", "Amber", "2024-02-29"),
        _row(4, 1, "R", "Amber"),
        _row(5, 2, "T", "Amber", "2024-02-28"),
        _row(6, 2, "R", "Amber"),
        _row(7, 3, "T", "Amber", "2024-02-29"),
        _row(8, 3, "R", "Flax"),
        _row(9, 4, "T", "Lichen"),
        _row(10, 4, "R", "Lichen"),
        _row(11, 5, "T", "Madder", "2023-12-31"),
        _row(12, 5, "R", "Madder", "2024-01-01"),
    ]
    assert pipeline_python.answer(51, 2, (rows,)) == 2


def test_first_strictly_later_fix_after_earliest_hold_sums_all_signed_rows():
    rows = [
        _row(1, 1, "X", "Flax", "2024-03-03", units=500),
        _row(2, 1, "T", "Amber", "2024-03-02", note="HOLD", flag=True),
        _row(3, 1, "X", "Madder", units=-4),
        _row(4, 1, "X", "Lichen", units=11),
        _row(5, 1, "R", "Lichen", units=200),
        _row(6, 1, "X", "Amber", "2024-02-29", units=100, note="check\nHOLD\nagain", flag=True),
        _row(7, 2, "X", "Amber", units=50),
        _row(8, 3, "R", "Amber", note="HOLD", flag=True),
        _row(9, 3, "X", "Amber", "2024-02-28", units=75),
        _row(10, 4, "S", "Flax", note="HOLD", flag=True),
        _row(11, 4, "X", "Flax", "2024-03-05", units=-9),
    ]
    assert pipeline_python.answer(51, 3, (rows,)) == -2


def test_one_negative_component_including_zero_counterparts():
    parents = [(1, "2024-02-01", 100, "Basin")]
    rows = [
        _row(n, 1, "P", "Spindle", units=minutes, cents=charge, flag=True)
        for n, (minutes, charge) in enumerate(
            [(-1, -2), (-1, 0), (-1, 2), (0, -2), (0, 0), (0, 2), (1, -2), (1, 0), (1, 2)], start=1
        )
    ]
    assert pipeline_python.answer(52, 0, (parents, rows)) == 4


def test_idle_counts_include_zero_regions_and_use_actual_nonzero_minimum():
    regions = ["Basin", "Basin", "Basin", "Orchard", "Heath", "Iron Valley"]
    parents = [(key, "2024-01-01", 0, region) for key, region in enumerate(regions, start=1)]
    rows = [_row(1, 6, "K", "Piston", flag=True), _row(2, 6, "K", "Piston", flag=True)]
    assert pipeline_python.answer(52, 1, (parents, rows)) == 3
    assert pipeline_python.answer(52, 1, (parents[:-1], [])) == 3
    assert pipeline_python.answer(52, 1, (parents, [])) == 2


def test_first_completion_on_or_after_request_must_be_at_least_seven_days_later():
    parents = [(key, "2024-02-23", 0, "Heath") for key in range(1, 7)]
    rows = [
        _row(1, 1, "C", "Spindle", "2024-02-22", flag=True),
        _row(2, 1, "C", "Piston", "2024-03-01", flag=True),
        _row(3, 2, "C", "Piston", "2024-03-04", flag=True),
        _row(4, 2, "C", "Piston", "2024-02-29", flag=True),
        _row(5, 3, "C", "Pulley", "2024-02-23", flag=True),
        _row(6, 3, "C", "Pulley", "2024-03-15", flag=True),
        _row(7, 4, "C", "Piston", "2024-02-20", flag=True),
        _row(8, 4, "K", "Piston", "2024-03-02", flag=True),
        _row(9, 5, "C", "Piston", "2024-03-02", flag=True),
    ]
    assert pipeline_python.answer(52, 2, (parents, rows)) == 2


def test_sole_started_day_leader_and_completion_elsewhere():
    parents = [(key, "2024-02-01", 0, "Orchard") for key in range(1, 5)]
    rows = [
        _row(1, 1, "A", "Spindle", flag=True),
        _row(2, 1, "A", "Spindle", "2024-02-29", flag=True),
        _row(3, 1, "A", "Pulley", flag=True),
        _row(4, 1, "A", "Pulley", flag=True),
        _row(5, 1, "C", "Spindle", flag=True),
        _row(6, 1, "C", "Pulley", "2024-02-28", flag=True),
        _row(7, 1, "C", "Piston", "2024-02-27", flag=True),
        _row(8, 2, "A", "Spindle", flag=True),
        _row(9, 2, "A", "Spindle", flag=True),
        _row(10, 2, "A", "Piston", flag=True),
        _row(11, 2, "C", "Pulley", flag=True),
        _row(12, 3, "A", "Piston", flag=True),
        _row(13, 3, "C", "Piston", flag=True),
        _row(14, 4, "C", "Piston", flag=True),
    ]
    assert pipeline_python.answer(52, 3, (parents, rows)) == 1


def test_cap_only_positive_excess_on_each_exact_marker():
    rows = [
        _row(n, 1, "V", "Dune", cents=cents, note="HOLD", flag=True)
        for n, cents in enumerate((-900, 499, 500, 501, 710), start=1)
    ]
    rows.extend(
        _row(n, 2, "D", "Marsh", cents=900, note=note)
        for n, note in enumerate((None, "hold", " HOLD", "HOLD ", "HOLD\n", "ok\nHOLD\nagain"), start=6)
    )
    assert pipeline_python.answer(53, 0, (rows,)) == 211


def test_unordered_station_pairs_use_entire_diagnosis_sets():
    rows = [
        _row(1, 1, "D", "Dune"),
        _row(2, 1, "V", "Marsh"),
        _row(3, 1, "D", "Dune"),
        _row(4, 2, "V", "Dune"),
        _row(5, 2, "D", "Dune"),
        _row(6, 3, "D", "Ridge"),
        _row(7, 3, "V", "Ridge"),
        _row(8, 4, "D", "Dune"),
        _row(9, 5, "D", "Marsh"),
        _row(10, 6, "V", "Ridge"),
        _row(11, 6, "L", "Ridge"),
    ]
    assert pipeline_python.answer(53, 1, (rows,)) == 4


def test_leak_days_deduplicate_stations_and_cross_networks():
    rows = [
        _row(1, 1, "W", "Dune", "2024-02-28"),
        _row(2, 1, "W", "Marsh", "2024-02-29"),
        _row(3, 1, "W", "Dune"),
        _row(4, 2, "W", "Marsh", "2024-02-29"),
        _row(5, 2, "W", "Marsh"),
        _row(6, 2, "W", "Marsh"),
        _row(7, 3, "W", "Ridge", "2024-03-02"),
        _row(8, 1, "W", "Dune", "2024-03-03"),
        _row(9, 1, "L", "Dune", "2024-03-02"),
        _row(10, 1, "L", "Dune", "2024-03-01"),
    ]
    assert pipeline_python.answer(53, 2, (rows,)) == 2


def test_drift_ties_use_network_net_even_when_all_nonpositive():
    rows = [
        _row(1, 1, "D", "Dune", cents=-8),
        _row(2, 1, "V", "Dune", cents=5),
        _row(3, 2, "D", "Dune", cents=-2),
        _row(4, 2, "D", "Dune", cents=-1),
        _row(5, 3, "D", "Dune", cents=-4),
        _row(6, 3, "D", "Marsh", cents=0),
        _row(7, 2, "D", "Marsh", cents=-1),
        _row(8, 1, "D", "Ridge", cents=20),
        _row(9, 2, "V", "Ridge", cents=21),
    ]
    assert pipeline_python.answer(53, 3, (rows,)) == 4
