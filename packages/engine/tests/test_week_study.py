"""Check active-day denominators, ISO week boundaries and supported case coverage."""

from random import Random

import pytest

from trial.week_reference import python, sqlite
from trial.week_study import controls, plans, populations, targets


@pytest.mark.parametrize("d", range(34, 41))
def test_extra_week_boundaries(d):
    assert [targets(d, s)["weekend"] for s in range(50, 56)] == [0, 29, 9, 13, 13, 4]
    assert len(plans(d)) == (11 if d == 36 else 6)


@pytest.mark.parametrize("d,s", [(d, s) for d, s, _ in populations()])
def test_independent_references(d, s):
    assert set(targets(d, s)) == set(controls())


def test_randomized_choices_preserve_unit_and_side():
    rng = Random(6371)
    for d, s, fn in populations():
        rows = fn(d, s)[0][-1]
        for _ in range(6):
            p = dict(
                kind="active_week",
                by=rng.choice(("area", "entity")),
                side=rng.choice(("weekday", "weekend", "both")),
                op=rng.choice(("lt", "le", "gt", "ge", "eq", "ne")),
                score=rng.choice(("cents", "quantity", "count")),
                value=rng.choice(("cents", "quantity", "count")),
            )
            assert python(rows, p) == sqlite(rows, p)
