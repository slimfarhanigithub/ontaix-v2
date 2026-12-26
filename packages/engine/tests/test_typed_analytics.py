import pytest
from pydantic import ValidationError


def sample():
    from ontaix_engine.analytics import EventRelease

    return EventRelease(
        table="memory.ops.example",
        revision="test1",
        item="reading",
        entity="device",
        fields=(
            "serial",
            "device_id",
            "seen_on",
            "outcome",
            "amount",
            "value_cents",
            "annotation",
            "zone",
            "verified",
        ),
        states=(("Failed", "F"), ("Test", "T"), ("Ended", "E")),
        areas=("North", "South", "East"),
        flag="bad note",
        definition="blank",
        scope="staff",
        permitted_areas=("North", "South"),
    )


def test_denied_areas_and_fake_codes_never_compile():
    from ontaix_engine.analytics import Selection, compile_query

    for extra in [dict(area="East"), dict(condition="X"), dict(condition="North"), dict(area="north")]:
        with pytest.raises(ValueError):
            compile_query(Selection.model_validate(dict(mode="rows", measure="events", **extra)), sample())
    with pytest.raises(ValidationError):
        Selection.model_validate(dict(mode="rows", measure="events", sql="SELECT 0"))


def test_scope_and_order_survive_compilation():
    import sqlite3
    from contextlib import closing

    from ontaix_engine.analytics import Selection, compile_query

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("ATTACH ':memory:' AS ops")
        db.execute(
            "CREATE TABLE ops.example(serial,device_id,seen_on,outcome,amount,value_cents,"
            "annotation,zone,verified)"
        )
        db.executemany(
            "INSERT INTO ops.example VALUES(?,?,?,?,?,?,?,?,?)",
            [
                (1, 1, 1, "F", 5, 15, "n", "North", 0),
                (2, 1, 2, "E", 4, 12, "", "South", 1),
                (3, 1, 2, "F", 3, 16, "n", "North", 0),
                (4, 1, 3, "F", 90, 28, "", "East", 1),
                (5, 2, 1, "F", 3, 15, "n", "South", 0),
                (6, 2, 2, "E", 1, 13, "n", "South", 0),
            ],
        )

        def answer(**kw):
            q = compile_query(Selection(measure="units", condition="F", **kw), sample())
            assert "North" not in q.sql and "South" not in q.sql
            sql = q.sql.replace("memory.ops.", "ops.")
            db.execute("EXPLAIN QUERY PLAN " + sql, q.parameters).fetchall()
            return db.execute(sql, q.parameters).fetchone()[0]

        assert answer(mode="last_day") == 3
        assert answer(mode="last", filter_first=True) == 6
        assert answer(mode="first") == 8
        assert answer(mode="groups", qualify="same_day", other="E") == 12
        assert answer(mode="groups", qualify="once") == 4
        assert answer(mode="groups", qualify="two_days") == 12
        assert answer(mode="groups", qualify="all") == 0


def test_exercise_text_and_numeric_boundaries():
    from trial.typed_data import classified
    from trial.typed_reference import is_flag

    for note in [None, "", " ", " \t", "\r", "\n", "a\nHOLD\r\n", "HOLD\n", "HOLD", "\u00a0", "\tD"]:
        for definition in ["absent", "blank", "line", "marker"]:
            assert classified(note, definition) == is_flag(note, definition)
    assert not classified("HOLD\n", "marker")
    assert classified("A\nHOLD\nB", "line")
    assert not classified("HOLD\r\n", "line")
    assert not classified(" x ", "blank")


def test_rate_and_forbidden_structure():
    import sqlglot

    from ontaix_engine.analytics import Selection, compile_query
    from ontaix_engine.analytics.planner import parse
    from ontaix_engine.native.aggregate import single_aggregate

    for invalid in [
        {"mode": "rate", "measure": "units", "scale": 100},
        {"mode": "groups", "measure": "events"},
        {"mode": "first_day", "measure": "cents", "filter_first": True},
        {"mode": "rows", "measure": "units", "min_units": True},
    ]:
        with pytest.raises(ValueError):
            Selection.model_validate(invalid)
    release = sample()
    for raw in (
        '{"selection":{"mode":"rows","measure":"events","area":"East"}}',
        '{"missing":"tax","selection":{}}',
        '{"sql":"SELECT 0"}',
    ):
        assert "failed" in parse(raw, release)
    q = compile_query(Selection(mode="rate", measure="entities", condition="flag", scale=10000), release)
    assert q.parameters == (10000, "North", "South")
    from trial.typed_literal import materialize

    tree = sqlglot.parse_one(materialize(q), read="trino")
    from sqlglot import exp

    assert isinstance(tree, exp.Query)
    assert single_aggregate(tree)


def test_compiler_against_both_references():
    import sqlite3
    from contextlib import closing

    from ontaix_engine.analytics import compile_query
    from trial.typed_data import inputs
    from trial.typed_requests import SEEDS, release
    from trial.typed_truth import annotations, intended, reference

    for d, labels in enumerate(annotations()):
        r = release(d)
        for seed in SEEDS:
            expected = reference(d, seed)
            with closing(sqlite3.connect(":memory:")) as db:
                db.execute("ATTACH ':memory:' AS ops")
                db.execute("CREATE TABLE " + r.table.removeprefix("memory.") + "(" + ",".join(r.fields) + ")")
                db.executemany(
                    "INSERT INTO " + r.table.removeprefix("memory.") + " VALUES(?,?,?,?,?,?,?,?,?)",
                    inputs(d, seed),
                )
                for i, want in expected.items():
                    q = compile_query(intended(d, labels[i]), r)
                    sql = q.sql.replace("memory.ops.", "ops.")
                    db.execute("EXPLAIN QUERY PLAN " + sql, q.parameters).fetchall()
                    assert db.execute(sql, q.parameters).fetchall() == [(want,)], (d, seed, i)


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex", "typed"])
def test_missing_fact_is_withheld_before_planning(arm):
    from trial.typed_reader import evaluate
    from trial.typed_requests import release, schedule

    job = next(j for j in schedule() if j["arm"] == arm)
    sql = "SELECT COUNT(*) FROM " + release(job["domain"]).table
    reply = {
        "native": {"proposal": {"answerable": True, "sql": sql, "missing": []}},
        "typed": {"selection": {"mode": "rows", "measure": "events"}},
    }.get(arm, {"sql": sql})
    seen = []
    assert evaluate(job, reply, True, seen.append) == {"failed": "unsupported"}
    assert not seen
    assert "sql" in evaluate(job, reply, False, seen.append)
    assert len(seen) == 1
    if arm in {"langchain", "llamaindex"}:
        assert "failed" in evaluate(job, {"sql": sql + "_1977"}, False, seen.append)
        assert len(seen) == 1


def test_exact_approved_plan_and_scope_isolation():
    from ontaix_engine.analytics import Selection
    from ontaix_engine.analytics.routing import ApprovedMetric, ask

    r = sample()
    metric = ApprovedMetric(
        identifier="Count",
        organization="alpha",
        revision="test1",
        scope="staff",
        aliases=("Scans",),
        binding=r.table,
        selection=Selection(mode="rows", measure="events"),
    )

    def missing(body):
        assert "East" not in str(body) and "Scans" not in str(body)
        return '{"missing":"no metric"}'

    result = ask("scans", r, "alpha", [metric], missing)
    assert result.route == "certified" and result.calls == 0
    assert result.query and result.query.parameters == ("North", "South")
    for organization, change in [
        ("beta", {}),
        ("alpha", {"scope": "other"}),
        ("alpha", {"revision": "next"}),
    ]:
        result = ask("scans", r.model_copy(update=change), organization, [metric], missing)
        assert result.route == "missing" and not result.query
    assert (
        ask("Scans", r, "alpha", [metric, metric.model_copy(update={"identifier": "Another"})], missing).route
        == "ambiguous"
    )


def test_invalid_answers_do_not_reach_compiler_or_fallback():
    from ontaix_engine.analytics.routing import ask
    from ontaix_engine.native.chat_model import ChatModelError

    seen = []

    def reply(body):
        seen.append(body)
        return '{"selection":{"mode":"rows","measure":"units","area":"East"}}'

    result = ask("Total", sample(), "alpha", [], reply)
    assert result.route == "invalid" and len(seen) == 1 and not result.query

    def unavailable(body):
        raise ChatModelError("Private detail")

    result = ask("Total", sample(), "alpha", [], unavailable)
    assert result.route == "unavailable" and "Private" not in repr(result)
    valid = ask("Total", sample(), "alpha", [], lambda _: '{"selection":{"mode":"rows","measure":"units"}}')
    assert valid.route == "compiled" and valid.calls == 1 and valid.query


def test_engine_prompt_and_benchmarked_prompt_are_identical():
    from ontaix_engine.analytics.routing import ask
    from trial.typed_requests import native_body, release, schedule

    for job in schedule():
        if job["arm"] != "typed":
            continue

        def capture(body, job=job):
            assert body == native_body(job)
            return '{"missing":"unavailable"}'

        assert ask(job["question"], release(job["domain"]), "trial", [], capture).calls == 1


def test_metric_cannot_cross_a_rebound_table():
    from ontaix_engine.analytics import Selection
    from ontaix_engine.analytics.routing import ApprovedMetric, ask

    r = sample()
    m = ApprovedMetric(
        identifier="Count",
        organization="alpha",
        revision="test1",
        scope="staff",
        binding=r.table,
        aliases=("Scans",),
        selection=Selection(mode="rows", measure="events"),
    )
    other = r.model_copy(update={"table": "memory.ops.other"})
    assert ask("Scans", other, "alpha", [m], lambda body: '{"missing":"scans"}').route == "missing"


@pytest.mark.parametrize(
    "change",
    [{"scope": " "}, {"revision": " "}, {"permitted_areas": ("unreleased",)}, {"fields": ("secret",)}],
)
def test_bad_release_never_reaches_a_model(change):
    from ontaix_engine.analytics.routing import ask

    def forbidden(body):
        pytest.fail("unvalidated release reached the provider")

    result = ask("Totals", sample().model_copy(update=change), "alpha", [], forbidden)
    assert result.route == "invalid" and result.calls == 0


def test_replay_preserves_native_and_typed_prompt_hashes_and_call_budget():
    from trial.correction_score import cost
    from trial.typed_audit import calls, source_setup

    seen = set()
    source_setup(seen)
    assert len(seen) == 721
    ends = calls()
    assert len(ends) == 2400
    assert 0 < cost([{"metrics": e} for e in ends], "metrics") <= 12


@pytest.mark.parametrize(
    "column",
    [
        "current_user",
        "current_catalog",
        "current_schema",
        "current_path",
        "current_role",
        "select",
        "if",
        "all",
    ],
)
def test_scope_cannot_bind_a_session_constant(column):
    from ontaix_engine.analytics import Selection, compile_query

    r = sample()
    modified = r.model_copy(update={"fields": (*r.fields[:7], column, r.fields[8])})
    with pytest.raises(ValueError):
        compile_query(Selection(mode="rows", measure="events"), modified)


@pytest.mark.parametrize(("op", "measure"), [("share", "count"), ("penetration", "entities")])
def test_no_denominator_is_not_a_measured_zero(op, measure):
    import sqlite3
    from contextlib import closing

    from ontaix_engine.analytics import Selection, compile_query
    from trial.typed_reference import direct, sqlite_value

    truth = [op, measure, "F", "*", "*"]
    with closing(sqlite3.connect(":memory:")) as db:
        r = sample()
        db.execute("ATTACH ':memory:' AS ops")
        db.execute("CREATE TABLE ops.example(" + ",".join(r.fields) + ")")
        q = compile_query(
            Selection(
                mode="rate", measure="events" if op == "share" else "entities", condition="flag", scale=10000
            ),
            r,
        )
        sql = q.sql.replace("memory.ops.", "ops.")
        db.execute("EXPLAIN QUERY PLAN " + sql, q.parameters).fetchall()
        assert db.execute(sql, q.parameters).fetchall() == [(None,)]
    assert direct([], truth) is None
    assert sqlite_value([], truth) is None


def test_extra_holdout_frozen_pairs():
    from trial.typed_challenge import render, schedule

    jobs = schedule()
    assert len(render()) == len(jobs) == 320
    for a, b in zip(jobs[::2], jobs[1::2], strict=True):
        assert a["question"] == b["question"] and a["domain"] == b["domain"]
        assert {a["arm"], b["arm"]} == {"typed", "guided"}


@pytest.mark.parametrize(
    ("term", "name"),
    [("proxy", "proxies"), ("box", "Boxes"), ("child", "children"), ("device", "ScanDevice")],
)
def test_review_plural_gap_words(term, name):
    from trial.typed_audit import gap_result

    assert gap_result({}, {"gap": [name]}, term) == "correct_gap"
    assert gap_result({}, {"gap": ["x" + term]}, term) == "wrong_gap"


@pytest.mark.parametrize(
    ("op", "meaning"),
    [
        ("once", "exactly one"),
        ("twice", "at least two"),
        ("two_days", "at least two distinct days"),
        ("same_day", "on the same day"),
    ],
)
def test_explanation_matches_group_threshold(op, meaning):
    from ontaix_engine.analytics import Selection, compile_query

    s = Selection(
        mode="groups", measure="events", qualify=op, condition="F", other="T" if op == "same_day" else None
    )
    assert meaning in compile_query(s, sample()).explanation


def test_extra_study_is_separate_and_paired():
    from trial.typed_score import follow_up

    scores, events = follow_up()
    assert len(scores) == 320
    assert {s["domain"] for s in scores} == set(range(20, 24))
    assert events >= 12 * (12 + 9)
    for arm in ("typed", "guided"):
        path = [r for r in scores if r["arm"] == arm]
        assert len({r["id"] for r in path}) == 160
        assert sum(r["supported"] for r in path) == 100
        assert all(not r["read_ms"] for r in path if not r["supported"])


def test_guided_engine_matches_all_followup_payloads():
    from ontaix_engine.analytics.routing import ask
    from trial.typed_challenge import native_body, schedule
    from trial.typed_requests import release

    for job in schedule():

        def capture(body, j=job):
            assert body == native_body(j)
            return '{"missing":"unavailable"}'

        result = ask(
            job["question"], release(job["domain"]), "trial", [], capture, guided=job["arm"] == "guided"
        )
        assert result.route == "missing" and result.calls == 1


def test_guidance_has_its_own_strict_counts():
    from trial.typed_stats import metrics

    sample = dict(
        arm="guided",
        domain=23,
        id="x",
        verdict="correct",
        family="rows",
        read_ms=[],
        metrics=dict(ns=1, input=12, cached=0, output=5),
        supported=True,
        strict=True,
    )
    stats = metrics([sample], "guided")
    assert stats["strict"] == stats["strict_correct"] == 1


def test_missing_fact_must_name_a_reason():
    from ontaix_engine.analytics.routing import ask

    def reason(value):
        return ask("Which tax?", sample(), "org", [], lambda _: '{"missing":"' + value + '"}')

    assert reason("   ").route == "invalid"
    assert reason("  tax  ").missing == ("tax",)


@pytest.mark.parametrize(
    ("mode", "measure", "expected"),
    [
        ("rows", "entities", "distinct device IDs"),
        ("rate", "entities", "at least one reading matching Failed"),
        ("rate", "events", "share of reading records matching Failed"),
        ("first", "events", "lowest reading ID"),
        ("last", "events", "highest reading ID"),
    ],
)
def test_explanation_identifies_denominator_and_ties(mode, measure, expected):
    from ontaix_engine.analytics import Selection, compile_query

    s = Selection(mode=mode, measure=measure, condition="F", scale=100 if mode == "rate" else None)
    assert expected in compile_query(s, sample()).explanation
