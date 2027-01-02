"""Hand-computed cross-checks for the independent nine-population challenge."""

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial import op_counterexamples, op_python, op_sqlite
from trial.portable_fixtures import binding
from trial.related_data import validate_rows
from trial.related_fixture import project
from trial.typed_reference import is_flag

# Lichen wins on batches 2, 7 and 14. Madder wins only on 4 and 12.
# Months turn for 7 (twice), 8, 11 and 13. Daily costs on batch 7: -2,4,10,2
# (largest rise ties). Batch 8: -12,-4,-8,16,14. Batch 10: 10,20.
_DYE = (11 - 4 + 7 + 13 + 17, 3, 4, 6 + 24 + 10)

# Authorised amounts of completed orders by region: 320, 100, 70, 0.
# Weekend minutes win in weeks beginning Dec 30, Jan 13 and Jan 27.
# Only orders 1, 2 and 6 have a positive overrun and a Piston completion.
_WORK = (35 - 14 + 9, 320, 3, (145 - 120) + (200 - 100) + (-5 + 10))

# Qualifying amounts from stations 1/2/4/5. Stations 1,3,5 have more faults and losses
# than passes. Weekend dates count for 1 (twice), 2, 3, 4 and 6. Covered losses are
# station 1 in Jan 2024 and Jan 2025, and stations 2 and 3 in Jan 2024.
_WEATHER = (3 + 4 + 1 + 1, 3, 6, 200 + 10 + 100 + 1)


@pytest.mark.parametrize(("domain", "expected"), [(51, _DYE), (52, _WORK), (53, _WEATHER)])
def test_scoped_counterexample(domain, expected):
    parents, rows = op_counterexamples.population(domain)
    assert 0 < len(rows) < 80 and len({r[0] for r in rows}) == len(rows)
    source = binding(domain)
    event = source.detail if isinstance(source, RelatedRelease) else source
    assert all(r[3] in dict(event.states).values() for r in rows)
    assert all(r[8] is is_flag(r[6], event.definition) for r in rows)
    assert any(r[7] not in event.permitted_areas for r in rows)
    if isinstance(source, RelatedRelease):
        assert 0 < len(parents) < 80 and len({p[0] for p in parents}) == len(parents)
        assert {r[1] for r in rows} <= {p[0] for p in parents}
        visible = project(source, parents, rows)
        validate_rows(source, *visible)
        assert {p[0] for p in parents} - {p[0] for p in visible[0]} == {10}
        assert not {8, 9, 10} & {r[1] for r in visible[-1]}
    else:
        assert not parents
        visible = (sorted(r for r in rows if r[7] in event.permitted_areas),)
    for i, value in enumerate(expected):
        first = op_python.answer(domain, i, visible)
        second = op_sqlite.answer(domain, i, visible)
        assert type(first) is type(second) is int
        assert first == value == second != 0


@pytest.mark.parametrize("bad", [True, 51.0, 54])
def test_bad_keys_are_rejected(bad):
    with pytest.raises(ValueError):
        op_counterexamples.population(bad)
