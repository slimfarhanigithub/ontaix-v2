"""The statements of the drafting route under the shared scalar screen of the trial.

`portable_admission.screen` asks for one statement whose last line is one numeric aggregate, that
reads only the tables, columns and approved relationships of the release, and that compares a
state, a place or a region only with a listed value. The compiler writes every plan in that form
except one kind: a plan that matches the rows of one step with the rows of another on a column
of the release (`join`, `exists`). The screen takes that for a join of a table with itself, which
no release approves.

Every statement is also parsed in the Trino dialect and written again unchanged. Nothing here
runs a statement on Trino.
"""

from __future__ import annotations

from collections import Counter
from functools import cache

import sqlglot
from sqlglot import exp

from tests.span_draft_sets import reading, sets
from tests.test_span_draft_plan import COUNT, TEXTILE, TOP_PLACE, WEEKEND, one
from tests.test_span_evidence_breadth import RELEASES
from trial.portable_admission import screen
from trial.span_draft_catalog import catalog
from trial.span_draft_model import Saved
from trial.span_draft_plan import Compiled, compile_plan

SAVED = Saved()
ONE_ROW = "FROM s_answer AS a"


@cache
def statements() -> tuple[tuple[str, str, bool, Compiled], ...]:
    """Every compiled plan of the measured sets under the request they were drafted under: set,
    release, whether it is the reply to a repair turn, and the plan."""
    found = []
    for name, cases in sets().items():
        for case in cases:
            for repair in (False, True):
                outcome, again = reading(case, SAVED, repair=repair, naming="own")
                if again == repair and outcome.kind == "sql" and outcome.compiled is not None:
                    found.append((name, case.release, repair, outcome.compiled))
    return tuple(found)


def test_the_screen_admits_every_statement_that_matches_no_step_with_another() -> None:
    counts: Counter[tuple[str, str]] = Counter()
    for name, release, repair, compiled in statements():
        why = screen(compiled.sql, RELEASES[release])
        matches = bool(compiled.features.ops & {"join", "exists"})
        assert why in (None, "join")
        assert why is None or matches
        where = "repair" if repair else ("fresh" if name == "S" else "development")
        counts[(where, "refused" if why else "admitted")] += 1
        if why is None and not repair:
            counts[("form", "one row" if compiled.sql.endswith(ONE_ROW) else "aggregate")] += 1
            counts[("admitted", "matches" if matches else "plain")] += 1
    assert counts == {
        ("development", "admitted"): 535,
        ("development", "refused"): 21,
        ("fresh", "admitted"): 41,
        ("repair", "admitted"): 15,
        ("repair", "refused"): 1,
        ("form", "aggregate"): 443,
        ("form", "one row"): 133,
        ("admitted", "plain"): 561,
        ("admitted", "matches"): 15,
    }


def test_a_refused_statement_matches_a_column_of_the_release_with_itself() -> None:
    kinds: Counter[str] = Counter()
    for _, release, _, compiled in statements():
        if screen(compiled.sql, RELEASES[release]) is not None:
            ops = compiled.features.ops
            kinds["join" if "join" in ops else "exists"] += 1
    assert kinds == {"join": 11, "exists": 11}


def test_every_statement_reads_and_writes_unchanged_in_the_trino_dialect() -> None:
    functions: set[str] = set()
    for _, _, _, compiled in statements():
        tree = sqlglot.parse_one(compiled.sql, read="trino")
        assert sqlglot.parse_one(tree.sql(dialect="trino"), read="trino") == tree
        assert not list(tree.find_all(exp.Anonymous))
        functions |= {type(node).__name__ for node in tree.find_all(exp.Func)}
    assert functions <= {
        "Abs",
        "And",
        "Avg",
        "Case",
        "Cast",
        "Coalesce",
        "Count",
        "DateAdd",
        "DateDiff",
        "DayOfWeekIso",
        "Exists",
        "FirstValue",
        "LastValue",
        "Floor",
        "Ceil",
        "Greatest",
        "If",
        "Lag",
        "Lead",
        "Least",
        "Max",
        "Min",
        "Nullif",
        "Or",
        "Rank",
        "DenseRank",
        "Round",
        "RowNumber",
        "Substring",
        "Sum",
    }


def test_each_form_of_the_last_line_under_the_screen() -> None:
    cat = catalog(TEXTILE)
    counted = compile_plan(one([{"filter": ["eq", "process_code", "Bleached"]}], COUNT), cat)
    share = compile_plan(
        one([], ["percent", ["from", "rows", ["count", WEEKEND]], ["from", "rows", ["count"]], "floor"]), cat
    )
    picked = compile_plan(one(TOP_PLACE, ["from", "s", ["max", "cost"]], source="places"), cat)
    assert not counted.sql.endswith(ONE_ROW) and not share.sql.endswith(ONE_ROW)
    assert picked.sql.endswith(ONE_ROW)
    for compiled in (counted, share, picked):
        assert screen(compiled.sql, TEXTILE) is None
    per_batch = {"name": "b", "from": "rows", "do": [{"group": ["batch_id"], "agg": {"n": ["count"]}}]}
    joined = {
        "steps": [
            per_batch,
            {"name": "s", "from": "rows", "do": [{"join": {"step": "b", "on": ["batch_id"]}}]},
        ],
        "answer": ["from", "s", ["sum", "n"]],
    }
    tested = {
        "steps": [
            per_batch,
            {"name": "s", "from": "rows", "do": [{"filter": ["exists", "b", ["batch_id"]]}]},
        ],
        "answer": COUNT,
    }
    for plan in (joined, tested):
        assert screen(compile_plan(plan, cat).sql, TEXTILE) == "join"
    # A plan that reads no table of the release is no statement for the screen.
    assert screen(compile_plan({"steps": [], "answer": 1}, cat).sql, TEXTILE) is not None
