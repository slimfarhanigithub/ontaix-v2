"""Known-case proposal diagnostics. Never pool these with the blind comparison."""

import json
import sqlite3
from collections import Counter

from trial.frame_cardinality import widened
from trial.meter_score import verify_event
from trial.op_inputs import ROOT
from trial.portable_admission import screen
from trial.portable_fixtures import binding, population
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect


def expected(seed):
    (dye,), (orders, work), (weather,) = [population(d, seed)[0] for d in (51, 52, 53)]
    first = {k: min(v[2] for v in dye if v[1] == k) for k in {v[1] for v in dye}}
    checks = Counter((c[1], c[2]) for c in weather)
    n = Counter(c[1] for c in work)
    complete = {k: [v[2] for v in work if v[1] == k and v[3] == "C"] for k, *_ in orders}
    return (
        sum(v[2] == first[v[1]] for v in dye),
        len({k for (k, _), v in checks.items() if v >= 7}),
        len({k for (k, _), v in checks.items() if v > 7}),
        sum(n[k] == 0 for k, *_ in orders),
        sum(p[2] for p in orders if n[p[0]] >= 3),
        sum(v[5] for v in dye if (v[3], v[7]) == ("R", "Madder"))
        - sum(v[5] for v in dye if (v[3], v[7]) == ("T", "Amber")),
        sum(not v[-1] and v[5] <= -1 for v in weather),
        sum(day in complete[k] and any(d > day for d in complete[k]) for k, day, *_ in orders),
        len({v[1] for v in dye if (v[3], v[7]) == ("T", "Amber")}),
        sum(v[4] for v in work if (v[3], v[7]) == ("C", "Pulley")),
        sum(v[5] for v in weather if v[7] == "Marsh"),
        sum(v >= 3 for v in Counter(x[7] for x in dye if x[3] == "X").values()),
    )


def independent(seed):
    db = sqlite3.connect(":memory:")
    try:
        for d, t in ((51, "dye"), (52, "work"), (53, "weather")):
            contents, _ = population(d, seed)
            db.execute(
                f"create table {t}(id int, subject int, dt text, kind text, qty int, cents int, "
                "note text, location text, flag int)"
            )
            db.executemany(f"insert into {t} values(?,?,?,?,?,?,?,?,?)", contents[-1])
            if d == 52:
                db.execute("create table parent(id int,dt text,amount int,region text)")
                db.executemany("insert into parent values(?,?,?,?)", contents[0])
        queries = [
            (
                "select count(*) from dye d where not exists(select 1 from dye e where "
                "e.subject=d.subject and e.dt<d.dt)"
            ),
            (
                "select count(distinct subject) from (select subject,dt from weather group by "
                "subject,dt having count(*)>=7)"
            ),
            (
                "select count(distinct subject) from (select subject,dt from weather group by "
                "subject,dt having count(*)>7)"
            ),
            "select count(*) from parent p left join work w on w.subject=p.id where w.id is null",
            (
                "select sum(amount) from parent where id in (select subject from work group by "
                "subject having count(*)>=3)"
            ),
            (
                "select sum(case when location='Madder' and kind='R' then cents when "
                "location='Amber' and kind='T' then -cents else 0 end) from dye"
            ),
            "select count(*) from weather where coalesce(note,'') <> 'HOLD' and cents<0",
            (
                "select count(distinct p.id) from parent p join work a on p.id=a.subject and "
                "a.dt=p.dt join work b on p.id=b.subject and b.dt>p.dt where a.kind='C' and "
                "b.kind='C'"
            ),
            "select count(distinct subject) from dye where location='Amber' and kind='T'",
            "select sum(qty) from work where kind='C' and location='Pulley'",
            "select sum(cents) from weather where location='Marsh'",
            (
                "select count(*) from (select location from dye where kind='X' group by location "
                "having count(*)>2)"
            ),
        ]
        return tuple(db.execute(query).fetchone()[0] or 0 for query in queries)
    finally:
        db.close()


def test_proposals_against_both_references_and_real_trino_audit():
    raw = (ROOT / "diagnostic.json").read_text(encoding="utf-8")
    stream = (ROOT / "diagnostic-audit.jsonl").read_text(encoding="utf-8")
    assert _sha(raw) == "6e6c30157bbe2a74f2e5c1398d47997cd77cab1d034b278b5866136b799fabfe"
    assert _sha(stream) == "e73748ab5012a0a0ca89e156895b625504c1f33e9a2c64646a6c0dc39e3e6333"
    archive = json.loads(raw)
    audit = archive["audit"]
    assert audit["controls_sha256"] == _sha(stream)
    targets = archive["expected"]
    assert _sha(compact([archive["probes"], targets])) == archive["pin"]
    for s in range(8):
        assert tuple(t[s] for t in targets) == expected(s) == independent(s)
    first, second = archive["aba2b2a"], archive["2537e60"]
    assert (
        _sha(compact(first["identity"])) == "f2b15089f7977017f9e69b0e532b548192c7cd1f449924ba19ff5d923fb45f5a"
    )
    assert (
        _sha(compact(second["identity"]))
        == "99851779519f501f9b5dc698df1f194f77b991e4220fe0bf7a41c6004dcb5863"
    )
    assert len(first["records"]) == len(second["records"]) == len(targets) == 12
    assert all(r["kind"] == "invalid" and not r["sql"] for r in first["records"])
    updated = (ROOT / "review.json").read_text(encoding="utf-8")
    tape = (ROOT / "review-audit.jsonl").read_text(encoding="utf-8")
    assert _sha(updated) == "d4fc775badb0699a9a67c1050c93a8eebeb3b0f80840c000c3363c808a579804"
    assert _sha(tape) == "eaaf362c1268c43efc5c144fec4a2107d7fea68ef60fe23840a6d5637a82b69e"
    later = json.loads(updated)
    assert later["pin"] == archive["pin"]
    final = later["c0f0678"]
    assert (
        _sha(compact(final["identity"])) == "0682ac8ecff0f40e92f8553a9ce6f60a05332a3eaf926ebcc7591c880ea644b4"
    )
    assert len(final["records"]) == 12
    for stage in (first, second, final):
        assert [r["request"] for r in stage["records"]] == stage["identity"]["order"]
        for i, r in enumerate(stage["records"]):
            d, q = archive["probes"][i]
            job = dict(domain=d, index=i, arm="native", repeat=False, skip=None, question=q)
            assert r["job"] == _sha(compact(job))
            assert r["digest"] == r["text_sha"] and not r["error"]
    for stage in (second, final):
        assert [i for i, row in enumerate(stage["records"]) if row == first["records"][i]] == list(
            range(3, 8)
        )
    assert {i for i in range(12) if final["identity"]["order"][i] in second["identity"]["order"]} == set(
        range(3, 8)
    )
    _verify(second["records"], audit, stream, targets, [9], [9])
    _verify(final["records"], later["audit"], tape, targets, [0, 1, 2, 8, 9, 10, 11], [0, 1, 2, 8, 9, 10, 11])


def _verify(rows, audit, stream, targets, planned, exact):
    assert audit["controls_sha256"] == _sha(stream)
    admitted = [r for r in rows if r["kind"] == "sql"]
    assert [r["index"] for r in admitted] == planned
    for r in admitted:
        release = binding(r["domain"])
        assert r["attempted"] and widened(r["typed"], release) == r["sql"]
        assert screen(r["sql"], release) is None
    events = iter(map(json.loads, stream.splitlines()))
    cells = iter(audit["outcomes"])
    seen = set()
    if admitted:
        entry = next(events)
        assert entry["schema"] == "memory" and len(entry["audit"]) == 1
        verify_event(entry["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    success = Counter()
    for d in (51, 52, 53):
        group = [r for r in admitted if r["domain"] == d]
        if not group:
            continue
        for seed in range(8):
            snapshot(next(events), d, seed, seen, True, fixture=population)
            for record in group:
                row = next(events)
                i = record["index"]
                assert (row["domain"], row["seed"], row["position"]) == (d, seed, i)
                value = targets[i][seed]
                result = inspect(row, record["sql"], seen, value)
                cell = next(cells)
                assert (cell["d"], cell["seed"], cell["i"]) == (d, seed, i)
                assert cell["expected"] == value and cell["verdict"] == result["verdict"]
                if cell["verdict"] in {"correct", "wrong_number"}:
                    assert [[cell["observed"]]] == row["rows"]
                success[i] += int(result["verdict"] == "correct")
    assert next(events, None) is None and next(cells, None) is None
    assert len(seen) == audit["events"]
    assert sorted(k for k, n in success.items() if n == 8) == exact
