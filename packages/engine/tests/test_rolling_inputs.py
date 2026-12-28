from datetime import date

from trial.rolling_inputs import EXTRA, population

SOURCES = {
    34: ({"River Gate", "Oriole", "Hazel", "Beacon"}, set("LCIR")),
    36: ({"Heather", "Moss", "Flint"}, set("SAR")),
    40: ({"Atrium", "Forum", "Market", "Old Mill", "Park"}, set("HSRT")),
}


def visible(d, s):
    return [row for row in population(d, s) if row[7] != "Hidden"]


def test_raw_transactions():
    assert EXTRA == tuple(range(190, 202))
    for d, (sites, codes) in SOURCES.items():
        for s in EXTRA:
            rows = population(d, s)
            assert rows == population(d, s)
            assert 0 < len(rows) <= 400
            assert len({row[0] for row in rows}) == len(rows)
            assert {row[3] for row in rows if row[7] == "Hidden"} == codes
            for key, entity, day, code, units, cents, unused, site, flag in rows:
                assert all(type(v) is int for v in (key, entity, units, cents))
                assert key > 0 and entity > 0
                assert day == date.fromisoformat(day).isoformat()
                assert code in codes and site in sites | {"Hidden"}
                assert 0 <= units < 1_000_000 and abs(cents) < 1_000_000
                assert unused is None and flag is False


def test_population_sizes_and_coverage():
    for d, (sites, codes) in SOURCES.items():
        assert [s for s in EXTRA if not visible(d, s)] == [190]
        assert len(visible(d, 191)) == 1
        assert len(visible(d, 196)) < 20
        assert len(visible(d, 201)) > 300
        rows = [r for s in EXTRA for r in visible(d, s)]
        assert {r[7] for r in rows} == sites
        assert {r[3] for r in rows} == codes
        assert {"2023-12-31", "2024-01-01", "2024-02-28", "2024-02-29", "2024-03-01"} <= {r[2] for r in rows}
        assert {r[7] for r in visible(d, 201) if r[1] == 101} == sites


def test_sparse_groups_and_repeated_rows():
    for d, (sites, codes) in SOURCES.items():
        rows = visible(d, 192)
        assert {r[3] for r in rows} == codes
        for site in sites:
            group = [r for r in rows if r[7] == site]
            assert len({(r[1], r[3]) for r in group}) == 1
            assert all(r[4] == 0 for r in group)
            assert {r[5] for r in group if r[2] == "2024-02-29"} == {-507, 507}
        for s in (193, 194):
            repeated = visible(d, s)
            for site in sites:
                group = [r[1:] for r in repeated if r[7] == site]
                assert len(group) == len(set(group)) + 1
                days = sorted({date.fromisoformat(r[1]) for r in group})
                assert len(days) == 2 and (days[1] - days[0]).days == 8
