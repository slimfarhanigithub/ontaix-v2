"""Independent parcel counts and counterexamples for the five observed error patterns."""

import sqlite3

from trial import depot_holdout as fixture
from trial import inspection_holdout, scope_comparison

PREDICATES = """
WITH facts AS (
    SELECT *,
        note GLOB 'CG-[0-9][0-9][0-9][A-Z]' AS tagged,
        note IN ('Seal OK', 'Seal waived') AS sealed,
        instr(char(10) || note || char(10), char(10) || 'Ramp checked' || char(10)) > 0 AS scanned
    FROM parcels
)
SELECT
    COUNT(*) FILTER(WHERE tagged),
    COUNT(*) FILTER(WHERE tagged AND depot = 'West Quay'),
    COALESCE(SUM(weight) FILTER(WHERE tagged AND depot = 'West Quay' AND day = '2026-04-30'), 0),
    COUNT(*) FILTER(WHERE sealed),
    COUNT(*) FILTER(WHERE sealed AND state = 'S'),
    COALESCE(SUM(weight) FILTER(WHERE sealed AND depot = 'Stone Yard' AND day = '2026-05-01'), 0),
    COUNT(*) FILTER(WHERE scanned),
    COUNT(*) FILTER(WHERE scanned AND depot = 'East Basin'),
    COALESCE(SUM(weight) FILTER(WHERE scanned AND depot = 'East Basin' AND day = '2026-05-02'), 0),
    COALESCE(SUM(weight) FILTER(WHERE depot = 'Hill Gate' AND day = '2026-05-03' AND state = 'S'), 0),
    COALESCE(SUM(weight) FILTER(WHERE day >= '2026-05-05' AND state = 'S'), 0),
    COALESCE(SUM(weight) FILTER(WHERE depot = 'Hill Gate' AND day = '2026-05-03' AND state = 'R'), 0),
    COALESCE(SUM(weight) FILTER(WHERE day >= '2026-05-05' AND state = 'R'), 0),
    COUNT(*) FILTER(WHERE day BETWEEN '2026-04-30' AND '2026-05-02'),
    COUNT(*) FILTER(WHERE note = 'Ramp checked'),
    COUNT(*) FILTER(WHERE note = 'CG-007A')
FROM facts
"""


def test_independent_counts_and_incorrect_filters() -> None:
    from contextlib import closing

    rows = scope_comparison.load()["sets"]["depot"]["observations"]
    missed = 0
    for i, seed in enumerate(fixture.SEEDS + fixture.BOUNDARY_SEEDS):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE parcels(id, depot, day, note, weight, state)")
            db.executemany(
                "INSERT INTO parcels VALUES (?,?,?,?,?,?)",
                [(p, d, t.isoformat(), note, w, state) for p, d, t, note, w, state in fixture.rows(seed)],
            )
            found = db.execute(PREDICATES).fetchone()
            expected = {f"A{k:02}": v for k, v in enumerate(found, 1)}
            assert expected == fixture.expected(seed)
            # Simulate one optional final LF and the Stored-only restriction on raw weights.
            changed = PREDICATES.replace(
                "note GLOB",
                "(CASE WHEN substr(note,-1)=char(10) THEN substr(note,1,length(note)-1) ELSE note END) GLOB",
            ).replace("SUM(weight)", "SUM(CASE WHEN state = 'S' THEN weight END)", 3)
            wrong = db.execute(changed).fetchone()
        for row in rows:
            if row["verdict"] == "wrong_value":
                key = row["id"]
                assert key in ("A01", "A02", "A03", "A06", "A09")
                measured = (row["answers"] + row["boundary"])[i]
                assert measured == wrong[int(key[1:]) - 1]
                missed += measured != expected[key]
    assert missed == 150


def test_inspection_predicate_misses_internal_characters() -> None:
    case = scope_comparison.load()["sets"]["inspections"]
    (failed,) = (
        r for r in case["observations"] if r["arm"] == "native_candidate" and r["verdict"] == "wrong_value"
    )
    assert (failed["id"], failed["pass"]) == ("A09", "forward")
    missed = []
    for seed, observed in zip(
        inspection_holdout.SEEDS + inspection_holdout.BOUNDARY_SEEDS,
        failed["answers"] + failed["boundary"],
        strict=True,
    ):
        tags = [r[5] for r in inspection_holdout.rows(seed) if r[5]]
        assert observed == sum(1 for t in tags if t and (t[0] not in " \t" or t[-1] not in " \t"))
        missed.append(sum(1 for t in tags if t and t.strip(" \t")) - observed)
    assert missed == [35, 50, 42, 38, 68, 39]
