"""Preflight checks for authored operations. No model or database in this test."""

from trial import portable_controls as study


def test_the_six_domains_and_related_overflow_controls_are_included():
    cells = list(study.matrix())
    assert len(cells) == 131
    assert len({(d, seed) for d, seed, _, _, _ in cells}) == 53
    assert len({(d, seed, i) for d, seed, i, _, _ in cells}) == len(cells)
    results = {(d, seed, i): expected for d, seed, i, _, expected in cells}
    assert results[38, 11, 0] == 2**63 + 1
    assert results[38, 9, 1] == results[38, 12, 1] == 0
    assert results[38, 13, 1] == 2
    assert results[39, 11, 0] > 2**63 and results[39, 11, 1] > 2**63
    assert {d for d, _, _, _, _ in cells} == {38, 39, 40, 51, 52, 53}


def test_the_proposals_are_bound_before_population_selection():
    statements = {}
    for d, _, i, sql, _ in study.matrix():
        assert statements.setdefault((d, i), sql) == sql
        assert "input_" not in sql
    assert len(statements) == 16


def test_preserved_observations_replay_the_same_131_calculations():
    result = study.audit()
    assert result["events"] == 1138
    assert len(result["cells"]) == 131
    assert all(c["verdict"] == "correct" and c["observed"] == [[c["expected"]]] for c in result["cells"])
