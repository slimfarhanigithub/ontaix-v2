"""Cross-language query templates and independent synthetic aggregate checks."""

from trial import query_target_study as study


def test_registered_grid_and_dax():
    seen = set()
    for i, selection in enumerate(study.grid()):
        for grant in study.SCOPES:
            sql, dax = study.render(selection, grant)
            assert sql.selection_hash == dax.selection_hash
            assert tuple(map(str, sql.arguments)) == tuple(dax.xmla_parameters().values())
            assert all(
                key not in sql.statement + dax.statement for key in ("EAST", "WEST", "DENIED", "2024-")
            )
            assert "CALCULATETABLE(" in dax.statement and "TREATAS(" in dax.statement
            assert ("SUMMARIZECOLUMNS" in dax.statement) == bool(selection.group_by)
            assert ("TOPN(" in dax.statement) == bool(selection.top)
            assert ("DATE(" in dax.statement) == bool(selection.period)
            assert ("[Net Sales]" in dax.statement) == (selection.metric == "net")
            seen.add((i, grant))
    assert len(seen) == 120


def test_independent_expected_values_exclude_hidden_rows():
    for selection in study.grid():
        for grant in study.SCOPES:
            rows = study.population(7)
            expected = study.reference(selection, grant, rows)
            assert study.reference(selection, grant, [r for r in rows if r[0] != "DENIED"]) == expected
            assert study.reference(selection, grant, list(reversed(rows))) == expected
    assert len({study.population(i) for i in study.SEEDS}) == len(study.SEEDS)
