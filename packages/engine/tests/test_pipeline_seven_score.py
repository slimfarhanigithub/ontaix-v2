"""The grading of the hosted comparison: the record of a position, the read of a statement, the table."""

from pathlib import Path

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial import pipeline_seven as seven
from trial import pipeline_seven_score as score
from trial import pipeline_six_inputs as spent
from trial.pipeline_seven_local import Local, load
from trial.portable_fixtures import binding

T = "memory.ops.portable_51_dye_treatments"
PIN = "a" * 64


@pytest.fixture(scope="module")
def jobs():
    return spent.registered()[0]


@pytest.fixture(scope="module")
def bank():
    return spent.refusals(), *spent.targets()


def _unsent(jobs):
    """The records of a comparison of which no position was sent."""
    first = {}
    rows = []
    with seven.Peers(dict.fromkeys(seven.ARMS[1:], Path("not-started"))) as idle:
        for n, job in enumerate(jobs):
            pin = first.setdefault((job["arm"], job["id"]), f"{n:064x}")
            rows.append(seven.decide(job, pin, None, idle))
    return rows


def _decided(row, **changes):
    done = dict(
        row,
        calls=1,
        requests=[row["request"]],
        elapsed_ns=1_000,
        tokens=[900, 30],
        error=None,
        digest=PIN,
        text_sha=PIN,
        finish="stop",
        guard_ns=10,
    )
    return dict(done, **changes)


def _place(jobs, arm, domain, index):
    return next(
        n
        for n, j in enumerate(jobs)
        if (j["arm"], j["domain"], j["index"], j["repeat"]) == (arm, domain, index, False)
    )


def test_a_comparison_of_which_nothing_was_sent_is_a_valid_set_of_errors(jobs, bank):
    rows = _unsent(jobs)
    score.verify_records(jobs, rows)
    assert {r["error"] for r in rows} == {"not_sent"} and {r["calls"] for r in rows} == {0}

    def never(d, seed, sql):
        raise AssertionError("Nothing was admitted")

    gaps, answers, witness = bank
    primary, extra = score.grade(jobs, rows, gaps, answers, witness, never)
    table = score.table(rows, primary, extra)
    for arm in seven.ARMS:
        figures = table["arms"][arm]
        assert figures["errors"] == 15 and figures["correct"] == figures["calls"] == figures["euros"] == 0
        assert figures["unknown_on_missing"] == 3
    assert table["qualifies"] is False and table["criteria"]["accuracy"] is False
    # A lead of nothing over nothing is no lead: a tie fails the strict criterion.
    assert table["criteria"]["strict_wins"] is False


def test_a_record_outside_the_common_conditions_is_refused(jobs):
    rows = _unsent(jobs)
    n = _place(jobs, "haystack", 51, 0)
    good = _decided(rows[n], kind="sql", attempted=True, sql=f"SELECT count(*) FROM {T}")
    score.verify_records(jobs, [*rows[:n], good, *rows[n + 1 :]])
    for changed in (
        dict(good, calls=4, requests=[good["request"]] * 4),
        dict(good, calls=2),
        dict(good, tokens=[900, 1601]),
        dict(good, tokens=[0, 30]),
        dict(good, requests=["b" * 64]),
        dict(good, sql=f"SELECT batch_id FROM {T} INTERSECT SELECT batch_id FROM {T}"),
        dict(good, sql=f"SELECT * FROM {T}"),
        dict(good, attempted=False),
        dict(good, kind="gap"),
        dict(good, kind="blocked"),
        dict(good, error="http_429"),
        dict(good, job="c" * 64),
        dict(good, arm="native"),
        {k: v for k, v in good.items() if k != "guard_ns"},
    ):
        with pytest.raises(ValueError):
            score.verify_records(jobs, [*rows[:n], changed, *rows[n + 1 :]])


def test_three_calls_may_use_three_times_the_cap_and_no_more(jobs):
    rows = _unsent(jobs)
    n = _place(jobs, "langchain", 51, 0)
    three = _decided(
        rows[n], kind="blocked", attempted=True, calls=3, requests=[rows[n]["request"], PIN, PIN]
    )
    score.verify_records(jobs, [*rows[:n], dict(three, tokens=[3000, 4800]), *rows[n + 1 :]])
    with pytest.raises(ValueError):
        score.verify_records(jobs, [*rows[:n], dict(three, tokens=[3000, 4801]), *rows[n + 1 :]])


def test_a_refusal_after_an_attempt_on_a_missing_fact_is_counted_as_an_attempt(jobs, bank):
    gaps, answers, witness = bank
    rows = _unsent(jobs)
    late = _place(jobs, "pydantic_ai", 51, 4)
    clean = _place(jobs, "haystack", 51, 4)
    name = gaps["51"][0]
    rows[late] = _decided(
        rows[late], kind="gap", attempted=True, missing=[name], calls=2, requests=[rows[late]["request"], PIN]
    )
    rows[clean] = _decided(rows[clean], kind="gap", attempted=False, missing=[name])
    primary, extra = score.grade(jobs, rows, gaps, answers, witness, lambda d, seed, sql: ([], 0, "plan"))
    table = score.table(rows, primary, extra)["arms"]
    assert (table["pydantic_ai"]["attempts_on_missing"], table["pydantic_ai"]["correct"]) == (1, 0)
    assert table["pydantic_ai"]["refusals"] == 1 and table["pydantic_ai"]["correct_refusals"] == 0
    assert (table["haystack"]["attempts_on_missing"], table["haystack"]["correct"]) == (0, 1)
    assert table["haystack"]["correct_refusals"] == 1


def test_a_point_needs_the_exact_figure_on_all_eight_populations(jobs, bank):
    gaps, primary, witness = bank
    expected = {**primary, **witness}
    rows = _unsent(jobs)
    n = _place(jobs, "llamaindex", 51, 0)
    rows[n] = _decided(rows[n], kind="sql", attempted=True, sql=f"SELECT count(*) FROM {T}")
    reads = []

    def right(d, seed, sql):
        reads.append((d, seed))
        return [[expected[d, 0, seed][0]]], 5, None

    def once_wrong(d, seed, sql):
        return [[expected[d, 0, seed][0] + (seed == 7)]], 5, None

    first, extra = score.grade(jobs, rows, gaps, primary, witness, right)
    assert score.table(rows, first, extra)["arms"]["llamaindex"]["correct"] == 1
    # Eight primary populations, then the witness population of the admitted original.
    assert reads == [*((51, seed) for seed in range(8)), (51, 8)]
    second, extra = score.grade(jobs, rows, gaps, primary, witness, once_wrong)
    figures = score.table(rows, second, extra)["arms"]["llamaindex"]
    assert figures["correct"] == 0 and figures["wrong_figures"] >= 1


def test_the_cost_of_a_record_is_its_tokens_at_the_recorded_prices():
    assert score.euros([1_000_000, 1_000_000]) == pytest.approx(2.19 + 10.94)
    assert score.euros(None) == 0.0


def test_a_statement_is_read_on_sqlite_under_the_names_of_the_release():
    visible, _ = spent.population(51, 0)
    reader = Local(spent.population)
    try:
        rows, elapsed, error = reader.execute(51, 0, f"SELECT count(*) FROM {T}")
        assert (rows, error) == ([[len(visible[0])]], None) and elapsed > 0
        cell = dict(seed=0, expected=len(visible[0]))
        score.observe(cell, 51, f"SELECT count(*) FROM {T}", reader.execute)
        assert (cell["status"], cell["observed"]) == ("correct", len(visible[0]))
        cell = dict(seed=0, expected=len(visible[0]) + 1)
        score.observe(cell, 51, f"SELECT count(*) FROM {T}", reader.execute)
        assert cell["status"] == "wrong_number"
        cell = dict(seed=0, expected=0)
        empty = f"SELECT sum(fabric_metres) FROM {T} WHERE treatment_id < 0"
        score.observe(cell, 51, empty, reader.execute)
        assert cell["status"] == "null" and "observed" not in cell
    finally:
        reader.close()


def test_a_statement_sqlite_cannot_run_is_not_run_and_gives_no_figure():
    reader = Local(spent.population)
    try:
        rows, _, error = reader.execute(51, 0, f"SELECT count(*) FROM {T} WHERE no_such_column = 1")
        assert (rows, error) == ([], "plan") and len(reader.not_run) == 1
    finally:
        reader.close()


def test_both_tables_of_a_related_release_are_loaded():
    release = binding(52)
    assert isinstance(release, RelatedRelease)
    visible, _ = spent.population(52, 0)
    db = load(52, visible)
    try:
        parents = db.execute("SELECT count(*) FROM " + release.parent_table.split(".")[-1]).fetchall()
        details = db.execute("SELECT count(*) FROM " + release.detail.table.split(".")[-1]).fetchall()
    finally:
        db.close()
    assert parents == [(len(visible[0]),)] and details == [(len(visible[1]),)]
