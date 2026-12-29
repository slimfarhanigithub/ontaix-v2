"""The admission of the drafting route: the shared screen, and one further shape.

`span_draft_admission.screen` gives the verdict of `portable_admission.screen`, except that it
admits a match of a relation with a grouped step on the group columns of that step, where both
sides lead to the same column of the same release table. The statements below are written by
hand, in the form the compiler writes and in forms it never writes, so that each refusal is
asked of the screen itself and not of the compiler.
"""

from __future__ import annotations

from collections import Counter

import pytest

from tests.test_span_draft_admission import statements
from tests.test_span_draft_plan import TEXTILE
from tests.test_span_evidence_breadth import RELEASES
from trial import portable_admission
from trial.span_draft_admission import explain, screen

T = "memory.ops.portable_51_dye_treatments"
ROWS = (
    "r AS (SELECT treatment_id, batch_id, treatment_day, process_code, fabric_metres, dye_cost_cents, "
    f"dye_house FROM {T} WHERE dye_house IN ('Amber', 'Madder', 'Lichen', 'Flax'))"
)
PER_BATCH = "g AS (SELECT t.batch_id, COUNT(*) AS n FROM r AS t GROUP BY t.batch_id)"
PER_PAIR = (
    "g2 AS (SELECT t.batch_id, t.dye_house, COUNT(*) AS n FROM r AS t GROUP BY t.batch_id, t.dye_house)"
)
LAST = "SELECT COALESCE(SUM(x.n), 0) AS answer FROM a AS x"
COUNTED = "SELECT COUNT(*) AS answer FROM a AS x"


def _with(*parts: str) -> str:
    return "WITH " + ", ".join(parts[:-1]) + " " + parts[-1]


JOINED = _with(
    ROWS,
    PER_BATCH,
    "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN g AS j ON t.batch_id = j.batch_id)",
    LAST,
)
ADMITTED = {
    "a left join with a grouped step on its group column": JOINED,
    "an inner join with a grouped step on its group column": JOINED.replace("LEFT JOIN", "JOIN"),
    "a join with a step that hands a grouped step on": _with(
        ROWS,
        "g1 AS (SELECT t.batch_id, COUNT(*) AS n FROM r AS t GROUP BY t.batch_id)",
        "g AS (SELECT t.batch_id, t.n FROM g1 AS t)",
        "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN g AS j ON t.batch_id = j.batch_id)",
        LAST,
    ),
    "a join on both group columns of a step grouped on two": _with(
        ROWS,
        PER_PAIR,
        "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN g2 AS j "
        "ON t.batch_id = j.batch_id AND t.dye_house = j.dye_house)",
        LAST,
    ),
    "two joins, each with a grouped step": _with(
        ROWS,
        PER_BATCH,
        "h AS (SELECT t.batch_id, MAX(t.fabric_metres) AS m FROM r AS t GROUP BY t.batch_id)",
        "a AS (SELECT t.treatment_id, t.batch_id, j.n FROM r AS t LEFT JOIN g AS j "
        "ON t.batch_id = j.batch_id)",
        "b AS (SELECT t.treatment_id, t.n, k.m FROM a AS t LEFT JOIN h AS k ON t.batch_id = k.batch_id)",
        "SELECT COALESCE(SUM(x.n), 0) AS answer FROM b AS x",
    ),
    "a test for a row of a grouped step": _with(
        ROWS,
        PER_BATCH,
        "a AS (SELECT t.treatment_id FROM r AS t WHERE EXISTS "
        "(SELECT 1 FROM g AS j WHERE j.batch_id = t.batch_id))",
        COUNTED,
    ),
    "a test for no row of a grouped step": _with(
        ROWS,
        PER_BATCH,
        "a AS (SELECT t.treatment_id FROM r AS t WHERE NOT EXISTS "
        "(SELECT 1 FROM g AS j WHERE j.batch_id = t.batch_id AND j.n > 2))",
        COUNTED,
    ),
}

# Each statement with the label the screen gives it and words of its reason.
REFUSED = {
    "a table joined with itself": (
        f"SELECT COUNT(*) AS answer FROM {T} AS a JOIN {T} AS b ON a.batch_id = b.batch_id "
        "WHERE a.dye_house IN ('Amber') AND b.dye_house IN ('Amber')",
        "join",
        "neither side is a group column",
    ),
    "two steps that do not group, joined": (
        _with(
            ROWS,
            "q AS (SELECT t.batch_id, t.fabric_metres AS n FROM r AS t)",
            "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN q AS j ON t.batch_id = j.batch_id)",
            LAST,
        ),
        "join",
        "neither side is a group column",
    ),
    "a step that only drops repeated rows": (
        _with(
            ROWS,
            "q AS (SELECT DISTINCT t.batch_id, 1 AS n FROM r AS t)",
            "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN q AS j ON t.batch_id = j.batch_id)",
            LAST,
        ),
        "join",
        "neither side is a group column",
    ),
    "a join with no condition": (
        _with(ROWS, PER_BATCH, "a AS (SELECT t.treatment_id, j.n FROM r AS t CROSS JOIN g AS j)", LAST),
        "join",
        "the shared validator also finds",
    ),
    "a join on a condition that is always true": (
        _with(ROWS, PER_BATCH, "a AS (SELECT t.treatment_id, j.n FROM r AS t JOIN g AS j ON 1 = 1)", LAST),
        "join",
        "the shared validator also finds",
    ),
    "a match on a different column": (
        _with(
            ROWS,
            "g AS (SELECT t.treatment_id, COUNT(*) AS n FROM r AS t GROUP BY t.treatment_id)",
            "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN g AS j ON t.batch_id = j.treatment_id)",
            LAST,
        ),
        "join",
        "two different columns",
    ),
    "a match on a column the step does not group on": (
        _with(
            ROWS,
            "g AS (SELECT t.batch_id, MAX(t.treatment_id) AS treatment_id, COUNT(*) AS n FROM r AS t "
            "GROUP BY t.batch_id)",
            "a AS (SELECT t.batch_id, j.n FROM r AS t LEFT JOIN g AS j ON t.treatment_id = j.treatment_id)",
            LAST,
        ),
        "join",
        "the shared validator also finds",
    ),
    "a join on one of the two group columns of a step": (
        _with(
            ROWS,
            PER_PAIR,
            "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN g2 AS j ON t.batch_id = j.batch_id)",
            LAST,
        ),
        "join",
        "matched on every one of its group columns",
    ),
    "a grouped step on the left, its rows repeated by the join": (
        _with(
            ROWS,
            PER_BATCH,
            "a AS (SELECT j.treatment_id, t.n FROM g AS t LEFT JOIN r AS j ON t.batch_id = j.batch_id)",
            LAST,
        ),
        "join",
        "matched on every one of its group columns",
    ),
    "a table joined with itself through a grouped step": (
        _with(
            ROWS,
            PER_BATCH,
            "a AS (SELECT t.n FROM g AS t JOIN r AS j ON t.batch_id = j.batch_id "
            "JOIN r AS k ON t.batch_id = k.batch_id)",
            LAST,
        ),
        "join",
        "matched on every one of its group columns",
    ),
    "a join that keeps the rows of the step with no match": (
        JOINED.replace("LEFT JOIN", "FULL JOIN"),
        "join",
        "neither an inner nor a left join",
    ),
    "a join whose condition has an alternative": (
        JOINED.replace("ON t.batch_id = j.batch_id", "ON t.batch_id = j.batch_id OR j.n > 3"),
        "join",
        "",
    ),
    "a join whose condition is more than equalities": (
        JOINED.replace("ON t.batch_id = j.batch_id", "ON t.batch_id = j.batch_id AND t.fabric_metres > j.n"),
        "join",
        "not a conjunction of equalities",
    ),
    "a join that names its columns with USING": (
        JOINED.replace("ON t.batch_id = j.batch_id", "USING (batch_id)"),
        "join",
        "",
    ),
    "a match in the filter of two listed relations": (
        _with(
            ROWS,
            PER_BATCH,
            "a AS (SELECT t.treatment_id, j.n FROM r AS t, g AS j WHERE t.batch_id = j.batch_id)",
            LAST,
        ),
        "join",
        "",
    ),
    "a value read from the matching row by a subquery": (
        _with(
            ROWS,
            PER_BATCH,
            "a AS (SELECT t.treatment_id, (SELECT MAX(j.n) FROM g AS j WHERE j.batch_id = t.batch_id) AS n "
            "FROM r AS t)",
            LAST,
        ),
        "join",
        "outside the ON of a join and outside EXISTS",
    ),
    "a membership test beside an admitted join": (
        _with(
            ROWS,
            PER_BATCH,
            "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN g AS j ON t.batch_id = j.batch_id "
            "WHERE t.batch_id IN (SELECT q.batch_id FROM r AS q WHERE q.fabric_metres > 5))",
            LAST,
        ),
        "join",
        "another comparison can meet a matched column on both of its sides",
    ),
    "a changed column beside an admitted join": (
        _with(
            ROWS,
            PER_BATCH,
            "a AS (SELECT t.treatment_id, j.n FROM r AS t LEFT JOIN g AS j ON t.batch_id = j.batch_id "
            "JOIN r AS k ON t.batch_id + 0 = k.batch_id + 0)",
            LAST,
        ),
        "join",
        "",
    ),
    "a test for a row of a step that does not group": (
        _with(
            ROWS,
            "a AS (SELECT t.treatment_id FROM r AS t WHERE EXISTS "
            "(SELECT 1 FROM r AS j WHERE j.batch_id = t.batch_id AND j.fabric_metres > t.fabric_metres))",
            COUNTED,
        ),
        "join",
        "neither side is a group column",
    ),
    "a test whose match has an alternative": (
        _with(
            ROWS,
            PER_BATCH,
            "a AS (SELECT t.treatment_id FROM r AS t WHERE EXISTS "
            "(SELECT 1 FROM g AS j WHERE j.batch_id = t.batch_id OR j.n > 3))",
            COUNTED,
        ),
        "join",
        "outside the ON of a join and outside EXISTS",
    ),
    "an admitted join under a last line that is no aggregate": (
        JOINED.replace(LAST, "SELECT x.n AS answer FROM a AS x"),
        "result",
        "refused by the shared screen: result",
    ),
    "an admitted join beside a value that is not listed": (
        JOINED.replace("'Amber', 'Madder'", "'Amber', 'Nowhere'"),
        "closed_value",
        "refused by the shared screen: closed_value",
    ),
    "an admitted join beside a column outside the release": (
        JOINED.replace("SELECT t.treatment_id, j.n FROM r", "SELECT t.operator_name, j.n FROM r"),
        "column",
        "refused by the shared screen: column",
    ),
    "an admitted join beside a table outside the release": (
        JOINED.replace(
            "ON t.batch_id = j.batch_id",
            "ON t.batch_id = j.batch_id JOIN memory.ops.payroll AS p ON p.id = t.batch_id",
        ),
        "table",
        "refused by the shared screen: table",
    ),
    "two statements": (JOINED + "; " + JOINED, "binding", "refused by the shared screen: binding"),
}


@pytest.mark.parametrize("name", ADMITTED)
def test_a_match_with_a_grouped_step_on_its_group_columns_is_admitted(name: str) -> None:
    sql = ADMITTED[name]
    assert portable_admission.screen(sql, TEXTILE) == "join"
    assert explain(sql, TEXTILE)[0] is None, explain(sql, TEXTILE)


@pytest.mark.parametrize("name", REFUSED)
def test_every_other_statement_keeps_its_refusal(name: str) -> None:
    sql, label, words = REFUSED[name]
    shared = portable_admission.screen(sql, TEXTILE)
    verdict, reason = explain(sql, TEXTILE)
    assert verdict == label, reason
    # The label is the shared one, or, behind a match this admission takes, the label the
    # shared screen gives to what is left.
    assert shared == label or (shared == "join" and label in ("result", "closed_value"))
    assert screen(sql, TEXTILE) == label
    assert words in reason, reason


def test_a_match_on_an_approved_relationship_stays_with_the_shared_screen() -> None:
    freight = RELEASES["freight"]
    moves, ships = "memory.ops.portable_82_container_movements", "memory.ops.portable_82_shipments"
    rows = (
        f"r AS (SELECT d.movement_id, d.shipment_id, d.pallet_count FROM {moves} AS d JOIN {ships} AS p "
        "ON d.shipment_id = p.shipment_id WHERE d.terminal IN ('Quay') AND p.trade_lane IN ('Atlantic'))"
    )
    approved = _with(rows, "SELECT COALESCE(SUM(x.pallet_count), 0) AS answer FROM r AS x")
    assert explain(approved, freight) == (None, "admitted by the shared screen")
    per_shipment = "g AS (SELECT t.shipment_id, COUNT(*) AS n FROM r AS t GROUP BY t.shipment_id)"
    matched = _with(
        rows,
        per_shipment,
        "a AS (SELECT t.movement_id, j.n FROM r AS t LEFT JOIN g AS j ON t.shipment_id = j.shipment_id)",
        LAST,
    )
    assert portable_admission.screen(matched, freight) == "join"
    assert screen(matched, freight) is None
    unlinked = approved.replace("ON d.shipment_id = p.shipment_id", "ON d.movement_id = p.shipment_id")
    assert screen(unlinked, freight) == portable_admission.screen(unlinked, freight) == "join"
    twice = _with(
        rows,
        f"a AS (SELECT t.movement_id, 1 AS n FROM r AS t JOIN {moves} AS e ON t.shipment_id = e.shipment_id "
        "WHERE e.terminal IN ('Quay'))",
        LAST,
    )
    assert screen(twice, freight) == "join"


def test_every_statement_of_the_route_under_both_screens() -> None:
    counts: Counter[tuple[str | None, str | None]] = Counter()
    kept: Counter[str] = Counter()
    for _, release, _, compiled in statements():
        shared = portable_admission.screen(compiled.sql, RELEASES[release])
        verdict, reason = explain(compiled.sql, RELEASES[release])
        # Nothing the shared screen admits is refused, and nothing changes its label.
        assert verdict in (None, shared)
        assert shared is not None or verdict is None
        counts[(shared, verdict)] += 1
        if verdict is not None:
            kept[reason] += 1
    assert counts == BOTH
    assert kept == KEPT


# The shared screen and this admission on every compiled statement: admitted by both, admitted
# here only, refused by both. The one statement refused by both joins two grouped steps on a
# month worked out from a day, which is no column of the release.
BOTH: dict[tuple[str | None, str | None], int] = {(None, None): 591, ("join", None): 21, ("join", "join"): 1}
KEPT = {"the shared validator also finds: each join needs an approved relationship between its two sides": 1}
