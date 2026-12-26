"""Preserve the entire percentage subset and all historical targets."""

import pytest

from trial.projected_study import SEEDS, controls, target


@pytest.mark.parametrize("s", SEEDS)
def test_independent_inputs(s):
    percent, basis = target(s)
    assert 0 <= percent <= 100 and 0 <= basis <= 10000


def test_compare_every_draft_without_a_model():
    cases = controls()
    assert len(cases) == 12
    assert sum(k.endswith(("-first", "-repeat")) for k in cases) == 6
    assert sum(k.endswith("-before") for k in cases) == 4
    for name in ("34-04-langchain-first", "34-04-llamaindex-repeat", "decimal-basis", "double-basis"):
        assert "AVG(" in cases[name + "-before"][0]
        assert " % " in cases[name][0] and "AVG(" not in cases[name][0]
