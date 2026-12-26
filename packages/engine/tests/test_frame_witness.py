"""Hand calculations for the three synthetic populations after both scope restrictions."""

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial import frame_python, frame_sqlite, frame_witness
from trial.portable_fixtures import binding
from trial.related_fixture import project
from trial.typed_reference import is_flag

# Madder 11+1+6+9 and Lichen 8-2+5. Batches 1 and 2 win, including signed costs.
# The next-day pairs start on Dec 31 and Feb 27, 28 and 29. Interior rinses cost 31-12-4.
_DYE = (38, 2, 4, 15)

# Orders 1, 2, 5, 11 and 12 match. Spindle and Piston win. First completions qualify
# for 1, 2, 4 and 8. Orders 1 and 2 tie (+20 each), 6 wins with no operations, 8 wins (+22).
_WORK = (5, 2, 4, 17 + 11 + 0 + 6)

# Two flagged drifts plus three unflagged losses. Dune 80, Ridge 20, Marsh 25, Prairie 18,
# Estuary 0. The year-spanning week has stations 1, 2 and 3. Stations 6 and 7 contribute 9 and -4.
_WEATHER = (5, 80, 3, 9 - 4)


@pytest.mark.parametrize(("domain", "expected"), [(51, _DYE), (52, _WORK), (53, _WEATHER)])
def test_scoped_witness(domain, expected):
    parents, rows = frame_witness.population(domain)
    assert 0 < len(rows) <= 80 and len({row[0] for row in rows}) == len(rows)
    source = binding(domain)
    event = source.detail if isinstance(source, RelatedRelease) else source
    assert all(row[3] in dict(event.states).values() for row in rows)
    assert all(row[8] is is_flag(row[6], event.definition) for row in rows)
    assert any(row[7] not in event.permitted_areas for row in rows)
    if isinstance(source, RelatedRelease):
        assert 0 < len(parents) <= 80 and len({p[0] for p in parents}) == len(parents)
        assert {row[1] for row in rows} <= {p[0] for p in parents}
        visible = project(source, parents, rows)
        assert {p[0] for p in parents} - {p[0] for p in visible[0]} == {10}
        assert not any(row[1] in (6, 10) for row in visible[-1])
    else:
        assert not parents
        visible = (sorted(row for row in rows if row[7] in event.permitted_areas),)

    for i, value in enumerate(expected):
        first = frame_python.answer(domain, i, visible)
        second = frame_sqlite.answer(domain, i, visible)
        assert type(first) is type(second) is int
        assert first == value == second != 0
