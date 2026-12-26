"""Previous counterexamples must be retained alongside any stronger compiler."""

import pytest

from trial.empty_study import SEEDS, controls, target


@pytest.mark.parametrize("s", SEEDS)
def test_independent_inputs(s):
    percent, window, basis = target(s)
    assert 0 <= percent <= 100 and 0 <= basis <= 10000
    assert type(window) is int


def test_reproduction_and_fallbacks():
    cases = controls()
    assert sum(k.endswith(("-first", "-repeat")) for k in cases) == 9
    for name in ("34-04-langchain-repeat-new", "basis-revised"):
        sql, index = cases[name]
        assert index in (0, 2) and " % " in sql and "AVG(" not in sql
    assert "AVG(" in cases["34-04-langchain-repeat"][0]
    assert "AVG(" in cases["basis-original"][0]
    assert not any(name.startswith("34-05") and name.endswith("-new") for name in cases)
