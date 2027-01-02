"""Hand-built histories for the independent pipeline SQL reference."""

import pytest

from trial import pipeline_sqlite


def _treatment(row, batch, code, day="2024-02-28", house="Lichen", *, metres=0, hold=False):
    note = "check\nHOLD\nrepeat" if hold else None
    return row, batch, day, code, metres, 0, note, house, hold


def _order(key, region="Basin"):
    return key, "2024-02-28", 0, region


def _operation(row, order, code, day="2024-02-28", shop="Pulley", *, minutes=0, cents=0):
    return row, order, day, code, minutes, cents, None, shop, True


def _check(row, station, code, day="2024-02-28", network="Dune", *, cents=0, note=None):
    return row, station, day, code, 1, cents, note, network, note == "HOLD"


@pytest.mark.parametrize("domain", [51, 52, 53])
@pytest.mark.parametrize("index", range(4))
def test_empty_population(domain, index):
    visible = ([], []) if domain == 52 else ([],)
    result = pipeline_sqlite.answer(domain, index, visible)
    assert type(result) is int and result == 0


@pytest.mark.parametrize(
    "domain,index", [(50, 0), (51, 4), (52, 4), (53, 4), (51, -1), (52, False), (53.0, 0)]
)
def test_unknown_question(domain, index):
    with pytest.raises(ValueError, match="Unknown pipeline question"):
        pipeline_sqlite.answer(domain, index, ())


def test_rolls_discard_each_remainder():
    rows = [
        _treatment(1, 1, "X", metres=24),
        _treatment(2, 1, "X", metres=24),
        _treatment(3, 1, "X", metres=25),
        _treatment(4, 1, "X", metres=74),
        _treatment(5, 1, "X", metres=-50),
        _treatment(6, 1, "X", metres=0),
        _treatment(7, 1, "T", metres=100),
    ]
    assert pipeline_sqlite.answer(51, 0, (rows,)) == 3


def test_lichen_must_beat_every_rival_on_distinct_days():
    rows = [
        _treatment(1, 1, "S"),
        _treatment(2, 2, "S"),
        _treatment(3, 2, "B"),
        _treatment(4, 2, "R", house="Flax"),
        _treatment(5, 3, "T"),
        _treatment(6, 3, "X", "2024-03-01"),
        _treatment(7, 3, "S", house="Amber"),
        _treatment(8, 3, "R", "2024-03-01", "Madder"),
        _treatment(9, 3, "X", "2024-03-02", "Flax"),
        _treatment(10, 4, "X", house="Amber"),
        _treatment(11, 4, "B", "2024-03-01", "Amber"),
        _treatment(12, 4, "X"),
    ]
    assert pipeline_sqlite.answer(51, 1, (rows,)) == 2


def test_rinse_requires_same_batch_house_and_next_calendar_day():
    rows = [
        _treatment(1, 1, "R", "2024-03-01"),
        _treatment(2, 1, "T", "2024-02-29"),
        _treatment(3, 1, "T", "2024-12-31", "Flax"),
        _treatment(4, 1, "R", "2025-01-01", "Flax"),
        _treatment(5, 2, "T"),
        _treatment(6, 2, "R", "2024-02-29", "Amber"),
        _treatment(7, 2, "R", "2024-03-01"),
        _treatment(8, 3, "R", "2024-02-29"),
        _treatment(9, 3, "T", "2024-02-29"),
    ]
    assert pipeline_sqlite.answer(51, 2, (rows,)) == 1


def test_net_of_all_fixes_on_first_day_strictly_after_earliest_hold():
    rows = [
        _treatment(1, 1, "X", "2024-03-02", metres=100, hold=True),
        _treatment(2, 1, "X", "2024-03-01", "Flax", metres=12),
        _treatment(3, 1, "X", "2024-03-01", "Amber", metres=-5),
        _treatment(4, 1, "R", "2024-03-01", metres=200),
        _treatment(5, 1, "S", hold=True),
        _treatment(6, 1, "X", metres=300),
        _treatment(7, 2, "X", metres=400, hold=True),
        _treatment(8, 3, "X", "2024-03-01", metres=500),
        _treatment(9, 4, "X", "2024-02-29", metres=-9),
        _treatment(10, 4, "B", hold=True),
    ]
    assert pipeline_sqlite.answer(51, 3, (rows,)) == -2


def test_exactly_one_negative_including_zero_counterparts():
    rows = [
        _operation(1, 1, "Q", minutes=-1),
        _operation(2, 1, "A", cents=-1),
        _operation(3, 1, "P", minutes=3, cents=-2),
        _operation(4, 1, "C", minutes=-3, cents=2),
        _operation(5, 1, "K", minutes=-3, cents=-2),
        _operation(6, 1, "Q"),
        _operation(7, 1, "A", minutes=2, cents=3),
    ]
    assert pipeline_sqlite.answer(52, 0, ([_order(1)], rows)) == 4


def test_region_range_includes_absent_and_fully_active_regions():
    orders = [_order(1), _order(2), _order(3, "Iron Valley"), _order(4, "Orchard")]
    rows = [_operation(1, 4, "Q"), _operation(2, 4, "A")]
    assert pipeline_sqlite.answer(52, 1, (orders, rows)) == 2
    assert pipeline_sqlite.answer(52, 1, (orders, [])) == 2
    assert pipeline_sqlite.answer(52, 1, ([*orders, _order(5, "Heath")], [])) == 1


def test_first_valid_completion_counts_from_day_zero_across_leap_day():
    orders = [_order(n) for n in range(1, 7)]
    rows = [
        _operation(1, 1, "C", "2024-02-27"),
        _operation(2, 1, "C", "2024-03-06"),
        _operation(3, 2, "C", "2024-03-07"),
        _operation(4, 2, "C", "2024-03-05"),
        _operation(5, 3, "C", "2024-03-07"),
        _operation(6, 3, "C"),
        _operation(7, 4, "C", "2024-02-27"),
        _operation(8, 5, "K", "2024-03-07"),
        _operation(9, 6, "C", "2024-03-07"),
    ]
    assert pipeline_sqlite.answer(52, 2, (orders, rows)) == 2


def test_only_unique_start_day_leader_with_completion_elsewhere():
    orders = [_order(n) for n in range(1, 6)]
    rows = [
        _operation(1, 1, "A"),
        _operation(2, 1, "A", "2024-02-29"),
        _operation(3, 1, "A", shop="Piston"),
        _operation(4, 1, "A", shop="Piston"),
        _operation(5, 1, "C", shop="Piston"),
        _operation(6, 1, "C", shop="Spindle"),
        _operation(7, 2, "A"),
        _operation(8, 2, "A", shop="Piston"),
        _operation(9, 2, "C", shop="Spindle"),
        _operation(10, 3, "A"),
        _operation(11, 3, "C"),
        _operation(12, 4, "C"),
        _operation(13, 5, "A"),
        _operation(14, 5, "C", shop="Piston"),
    ]
    assert pipeline_sqlite.answer(52, 3, (orders, rows)) == 2


def test_cap_only_exact_hold_above_threshold():
    rows = [
        _check(1, 1, "D", cents=500, note="HOLD"),
        _check(2, 1, "W", cents=501, note="HOLD"),
        _check(3, 1, "V", cents=900, note="HOLD"),
        _check(4, 2, "E", cents=-200, note="HOLD"),
        _check(5, 2, "E", cents=700, note="hold"),
        _check(6, 2, "L", cents=700, note="HOLD\n"),
        _check(7, 2, "L", cents=700, note=" HOLD"),
        _check(8, 2, "L", cents=700, note="HOLD "),
        _check(9, 2, "L", cents=700),
    ]
    assert pipeline_sqlite.answer(53, 0, (rows,)) == 401


def test_station_pairs_ignore_frequency_but_reject_subsets_in_both_directions():
    rows = [
        _check(1, 1, "D"),
        _check(2, 2, "D"),
        _check(3, 2, "V", network="Ridge"),
        _check(4, 2, "V"),
        _check(5, 3, "V"),
        _check(6, 3, "D"),
        _check(7, 4, "V"),
        _check(8, 4, "D", network="Marsh"),
        _check(9, 5, "V"),
        _check(10, 6, "W"),
        _check(11, 6, "V"),
    ]
    assert pipeline_sqlite.answer(53, 1, (rows,)) == 3


def test_leak_days_count_once_across_stations_but_require_same_station():
    rows = [
        _check(1, 1, "W"),
        _check(2, 1, "W", "2024-02-29", "Ridge"),
        _check(3, 1, "W", "2024-03-01"),
        _check(4, 2, "W"),
        _check(5, 2, "W", "2024-02-29"),
        _check(6, 2, "W", "2024-03-02"),
        _check(7, 2, "L", "2024-03-03"),
        _check(8, 2, "L", "2024-03-04"),
    ]
    assert pipeline_sqlite.answer(53, 2, (rows,)) == 2


def test_drifts_for_all_tied_net_leaders_within_each_network():
    rows = [
        _check(1, 1, "D", cents=-1),
        _check(2, 1, "D", cents=-1),
        _check(3, 2, "D", cents=-10),
        _check(4, 2, "V", cents=8),
        _check(5, 3, "D", cents=-3),
        _check(6, 1, "D", network="Marsh", cents=-2),
        _check(7, 3, "D", network="Marsh"),
        _check(8, 4, "D", network="Ridge", cents=50),
        _check(9, 5, "W", network="Ridge", cents=51),
    ]
    assert pipeline_sqlite.answer(53, 3, (rows,)) == 4
