"""Synthetic scoring and audit controls. No stored questions or database calls."""

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial.meter_score import DISTRIBUTED, VALIDATE
from trial.portable_fixtures import DOMAINS, SEEDS, binding, population
from trial.portable_requests import schedule
from trial.portable_score import measure, replay, scores, verify_records
from trial.postgres_load import _sha, _strict
from trial.suggestion_catalog import compact


def controls() -> tuple[list[dict], list[dict], dict, dict]:
    bank = [dict(domain=d, index=i, question=f"Control token {d} {i}?") for d in DOMAINS for i in range(5)]
    jobs = schedule(bank, {"previous token"})
    records: list[dict] = []
    for j in jobs:
        missing = j["index"] == 4
        marker = _sha(j["id"] + j["arm"])
        records.append(
            dict(
                arm=j["arm"],
                domain=j["domain"],
                index=j["index"],
                repeat=j["repeat"],
                request=marker,
                job=_sha(compact(j)),
                elapsed_ns=100,
                error=None,
                guard_ns=50,
                kind="gap" if missing else "blocked",
                attempted=False,
                tokens=[230, 34],
                sql=None,
                missing=["unavailable toll"] if missing else [],
                digest=marker,
                text_sha=marker,
                finish="stop",
            )
        )
    gaps = {str(d): ["unavailable toll"] for d in DOMAINS}
    answers = {(d, i, s): (s, s) for d in DOMAINS for i in range(4) for s in SEEDS}
    return jobs, records, gaps, answers


def admit(records, d=51, i=0, repeat=False):
    r = next(
        r for r in records if (r["domain"], r["index"], r["arm"], r["repeat"]) == (d, i, "native", repeat)
    )
    b = binding(d)
    detail = b.detail if isinstance(b, RelatedRelease) else b
    r.update(kind="sql", attempted=True, sql=f"SELECT COUNT(*) FROM {detail.table}", missing=[])
    return r


def no_read(*args):
    pytest.fail("No execution should have been attempted")


def test_unavailable_attempt_is_withheld_and_loses_the_task():
    jobs, records, gaps, answers = controls()
    admit(records, 53, 4)
    cases = measure(jobs, records, gaps, answers, no_read)
    assert all(not c["populations"] for c in cases if c["index"] == 4)
    report = replay(jobs, records, gaps, answers, [])
    assert report["cases"] == cases and report["actual_reads"] == report["events"] == 0
    assert report["arms"]["native"]["first_status"]["false_acceptance"] == 1
    assert report["arms"]["native"]["correct"] == 2
    assert report["arms"]["native"]["admitted_on_missing"] == 1
    assert report["pairs"]["haystack"] == dict(native_only=0, peer_only=1, both=2, neither=12)


@pytest.mark.parametrize("pair", [None, (7, 8), (True, 1), (7.0, 7), (7,), (7, 7, 7)])
def test_every_reference_pair_is_required_before_any_execution(pair):
    jobs, records, gaps, answers = controls()
    admit(records)
    if pair is None:
        del answers[53, 3, 7]
    else:
        answers[53, 3, 7] = pair
    with pytest.raises(ValueError):
        measure(jobs, records, gaps, answers, no_read)


def test_one_error_on_the_eighth_population_loses_a_question_even_with_an_exact_repeat():
    jobs, records, gaps, answers = controls()
    admit(records, 51, 2)
    admit(records, 51, 2, repeat=True)
    calls = []

    def execute(d, seed, sql):
        calls.append((d, seed))
        return [[seed + (len(calls) == 15)]], 34, None

    cases = measure(jobs, records, gaps, answers, execute)
    assert calls == [(51, seed) for seed in range(8) for _ in range(2)]
    first, repeat = [c for c in cases if c["kind"] == "sql"]
    assert first["status"] == "wrong_number" and repeat["status"] == "correct"
    assert len(first["populations"]) == len(repeat["populations"]) == 8
    report = scores(cases, records)["native"]
    assert report["actual_reads"] == 16 and report["primary_reads"] == 8
    assert report["numbers"] == 0 and report["correct"] == 3 and report["wrong_cells"] == 1


@pytest.mark.parametrize(
    ("failure", "rows", "status", "reads"),
    [
        ("plan", [], "plan", 7),
        ("read", [], "read", 8),
        ("timeout", [], "timeout", 7),
        (None, [[None]], "null", 8),
        (None, [[1], [1]], "shape", 8),
    ],
)
def test_one_failed_cell_preserves_failure_kind_and_actual_read_count(failure, rows, status, reads):
    jobs, records, gaps, answers = controls()
    admit(records)

    def execute(d, seed, sql):
        if seed != 6:
            return [[seed]], 15, None
        if failure == "timeout":
            raise TimeoutError
        return rows, 17, failure

    cases = measure(jobs, records, gaps, answers, execute)
    assert cases[0]["status"] == cases[0]["populations"][6]["status"] == status
    result = scores(cases, records)["native"]
    assert result["numbers"] == 0 and result["primary_reads"] == reads
    assert result["unresolved_timeouts"] == int(failure == "timeout")


@pytest.mark.parametrize(
    "mutation",
    [
        dict(job="a" * 64),
        dict(domain=53),
        dict(index=False),
        dict(repeat=0),
        dict(arm="unknown"),
        dict(request="bad"),
        dict(elapsed_ns=-1),
        dict(tokens=[500, 513]),
        dict(tokens=[True, 10]),
        dict(kind="invalid", sql="SELECT 0"),
        dict(missing=["other"]),
        dict(kind="gap"),
        dict(finish="length"),
        dict(sql="SELECT COUNT(*) FROM memory.ops.unknown", kind="sql", attempted=True),
    ],
)
def test_record_mismatch_never_reaches_a_read(mutation):
    jobs, records, _, _ = controls()
    records[0].update(mutation)
    with pytest.raises(ValueError):
        verify_records(jobs, records)


def test_timing_of_errors_and_missing_decision_times_must_match_capture():
    jobs, records, _, _ = controls()
    del records[0]["guard_ns"]
    with pytest.raises(ValueError):
        verify_records(jobs, records)
    records[0].update(
        kind="error",
        attempted=None,
        error="lost_in_flight",
        elapsed_ns=None,
        tokens=None,
        digest=None,
        text_sha=None,
        finish=None,
    )
    verify_records(jobs, records)
    for mutation in (dict(guard_ns=47), dict(elapsed_ns=0), dict(error="transport")):
        with pytest.raises(ValueError):
            verify_records(jobs, [dict(records[0], **mutation), *records[1:]])


def test_locked_replay_rejects_replaced_request_even_if_decisions_are_rehashed():
    from trial.portable_score import locked

    jobs, records, _, _ = controls()
    pins = [r["request"] for r in records]

    def encode():
        return "".join(compact(r) + "\n" for r in records)

    digest = _sha(encode())
    assert records == locked(jobs, pins, encode(), digest)
    records[0]["request"] = "d" * 64
    for changed in (digest, _sha(encode())):
        with pytest.raises(ValueError):
            locked(jobs, pins, encode(), changed)


def test_duplicate_jobs_or_reassigned_repeat_templates_cannot_change_the_denominator():
    jobs, records, _, _ = controls()
    with pytest.raises(ValueError):
        verify_records(jobs[:-1] + jobs[:1], records[:-1] + records[:1])
    records[-1]["request"] = "0" * 64
    with pytest.raises(ValueError):
        verify_records(jobs, records)


def synthetic_log(sql, answers) -> list[dict]:
    """Build only test-format event records to exercise replay binding and rejection."""
    counter = 0

    def event(text, user="native", inputs=()):
        nonlocal counter
        counter += 1
        return dict(
            id=_sha(str(counter)),
            user=user,
            sql=_sha(text),
            client="t001-native",
            group=["trial"],
            inputs=list(inputs),
            state="FINISHED",
            error=None,
            ns=100,
            decimal=None,
        )

    log: list[dict] = [dict(schema="memory", audit=[event("CREATE SCHEMA memory.ops", "t001_setup")])]
    for seed in SEEDS:
        rows, commands = population(52, seed)
        audit = []
        for pos, group in enumerate(commands):
            for idx, (stmt, extra) in enumerate(group):
                user = "t001_setup" if extra else "native"
                inputs = ("memory",) * (1 + pos) if idx == 3 else ("memory",) if idx == 2 else ()
                audit.extend(
                    (
                        event(VALIDATE + stmt, user),
                        event(DISTRIBUTED + stmt, user),
                        event(extra + stmt, user, inputs),
                    )
                )
        log.append(dict(domain=52, seed=seed, source=_sha(_strict(rows)), audit=audit))
        n = len(rows[-1])
        answers[52, 0, seed] = (n, n)
        log.append(
            dict(
                domain=52,
                seed=seed,
                rows=[[n]],
                audit=[
                    event(VALIDATE + sql),
                    event(DISTRIBUTED + sql),
                    event(sql, inputs=("memory",)),
                ],
            )
        )
    return log


def test_audit_rechecks_snapshot_both_plans_order_sql_and_unique_events():
    jobs, records, gaps, answers = controls()
    observations = synthetic_log(admit(records, 52)["sql"], answers)
    result = replay(jobs, records, gaps, answers, observations)
    assert result["actual_reads"] == result["populations"] == 8
    assert result["events"] == 217 and result["arms"]["native"]["numbers"] == 1
    assert result["pairs"]["langchain"]["native_only"] == 1
    setup, state, read = observations[:3]
    plans = read["audit"]
    for bad in (
        [setup, dict(state, source="0" * 64)],
        [setup, state, dict(read, audit=plans[::-1])],
        [setup, state, dict(read, audit=[dict(plans[0], id=setup["audit"][0]["id"]), *plans[1:]])],
        [setup, state, dict(read, audit=[*plans[:2], dict(plans[2], sql=_sha("other"))])],
        observations[:-1],
        [*observations, read],
    ):
        with pytest.raises(ValueError):
            replay(jobs, records, gaps, answers, bad)
