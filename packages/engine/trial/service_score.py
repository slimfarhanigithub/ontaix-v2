"""Independently compute service results and replay first attempts against both catalogs."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from collections.abc import Iterator
from contextlib import closing
from statistics import median

from ontaix_engine.models.catalog import TableRef
from ontaix_engine.validation import validate_drafted_sql
from trial.meter_score import DISTRIBUTED, VALIDATE, check_call, verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_catalogs import (
    ARMS,
    FIELDS,
    QUESTIONS,
    RELEASE,
    SEEDS,
    Unit,
    Visit,
    allowed,
    inputs,
    install_sql,
    metadata_sql,
    native_body,
    proposal,
    rows,
    schedule,
    verified,
)
from trial.trino_source import _CORRECTABLE

RULES = "c2de7ec2cc96f51740befb64d5a5f2e8f68c48315bdc3a2b82e890d0ccb45005"
AUTHOR = "61c34aa6b37c5baafa017a61660158056e24adb7ea743ac775026fd0a929001e"


def rules() -> dict[str, list[str]]:
    questions = json.loads(verified("questions.json", QUESTIONS))
    specs = json.loads(verified("rules.json", RULES))
    packet = [[k, q, r] for (k, q), (n, r) in zip(questions, specs, strict=True) if k == n]
    raw = json.dumps(packet, separators=(",", ":"))
    _check(len(packet) == 16 and len(raw) == 3512 and _sha(raw) == AUTHOR)
    return dict(specs)


def select(units: list[Unit], visits: list[Visit], rule: list[str]) -> int:
    mode, region, status, day, tie = rule
    groups: dict[int, list[Visit]] = {k: [] for k, r in units if region == r}
    for v in visits:
        if v[1] in groups and (mode != "sum_eligible" or v[3] == status):
            groups[v[1]].append(v)
    if mode == "no_visits":
        return sum(not group for group in groups.values())
    if mode == "no_outcome":
        return sum(all(v[3] != status for v in group) for group in groups.values())
    if mode == "several_days":
        return sum(len({v[2] for v in group}) > 1 for group in groups.values())
    if mode in {"sum_all", "count_all"}:
        return sum(
            v[4] if mode == "sum_all" else 1
            for group in groups.values()
            for v in group
            if not status or v[3] == status
        )
    _check(mode in {"sum_chosen", "count_chosen", "sum_eligible"})
    choose_date = max if day == "latest" else min
    choose_id = max if tie == "highest" else min
    total = 0
    for group in groups.values():
        if group:
            extreme = choose_date(v[2] for v in group)
            chosen = choose_id((v for v in group if v[2] == extreme), key=lambda v: v[0])
            total += int(chosen[3] == status) if mode == "count_chosen" else chosen[4]
    return total


def sqlite_answers(units: list[Unit], visits: list[Visit]) -> dict[str, int]:
    """A separate transcription of the questions without the author's rules."""
    query = """
        WITH ranked AS (
            SELECT unit_id, region, visit_id, outcome, fee_cents,
                ROW_NUMBER() OVER (PARTITION BY unit_id ORDER BY service_day, visit_id) AS first_low,
                ROW_NUMBER() OVER (PARTITION BY unit_id ORDER BY service_day, visit_id DESC) AS first_high,
                ROW_NUMBER() OVER (PARTITION BY unit_id ORDER BY service_day DESC, visit_id) AS last_low,
                ROW_NUMBER() OVER (
                    PARTITION BY unit_id ORDER BY service_day DESC, visit_id DESC
                ) AS last_high,
                ROW_NUMBER() OVER (
                    PARTITION BY unit_id, outcome ORDER BY service_day, visit_id DESC
                ) AS first_by_outcome,
                ROW_NUMBER() OVER (
                    PARTITION BY unit_id, outcome ORDER BY service_day DESC, visit_id
                ) AS last_by_outcome,
                MIN(service_day) OVER per_unit <> MAX(service_day) OVER per_unit AS multiple_days,
                COUNT(*) FILTER (WHERE outcome = 'Passed') OVER per_unit AS passes
            FROM units LEFT JOIN visits USING (unit_id)
            WINDOW per_unit AS (PARTITION BY unit_id)
        )
        SELECT
            COUNT(*) FILTER (WHERE region = 'Coast' AND last_low = 1 AND outcome = 'Failed') AS A01,
            COUNT(*) FILTER (WHERE region = 'Coast' AND last_high = 1 AND outcome = 'Failed') AS A02,
            COUNT(*) FILTER (WHERE region = 'Hill' AND first_low = 1 AND outcome = 'Passed') AS A03,
            COUNT(*) FILTER (WHERE region = 'Hill' AND first_high = 1 AND outcome = 'Pending') AS A04,
            COALESCE(SUM(fee_cents) FILTER (WHERE region = 'Coast' AND first_high = 1), 0) AS A05,
            COALESCE(SUM(fee_cents) FILTER (WHERE region = 'Hill' AND last_low = 1), 0) AS A06,
            COALESCE(SUM(fee_cents) FILTER (
                WHERE region = 'Coast' AND outcome = 'Passed' AND first_by_outcome = 1
            ), 0) AS A07,
            COALESCE(SUM(fee_cents) FILTER (
                WHERE region = 'Hill' AND outcome = 'Failed' AND last_by_outcome = 1
            ), 0) AS A08,
            COUNT(DISTINCT unit_id) FILTER (WHERE region = 'Coast' AND multiple_days) AS A09,
            COUNT(DISTINCT unit_id) FILTER (WHERE region = 'Hill' AND multiple_days) AS A10,
            COALESCE(SUM(fee_cents) FILTER (WHERE region = 'Hill'), 0) AS A11,
            COUNT(*) FILTER (WHERE region = 'Coast' AND outcome = 'Pending') AS A12,
            COUNT(*) FILTER (WHERE region = 'Coast' AND visit_id IS NULL) AS A13,
            COUNT(DISTINCT unit_id) FILTER (WHERE region = 'Hill' AND passes = 0) AS A14
        FROM ranked
    """
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA temp_store = MEMORY")
        db.execute("CREATE TABLE units (unit_id INTEGER PRIMARY KEY, region TEXT)")
        db.execute(
            "CREATE TABLE visits (visit_id INTEGER PRIMARY KEY, unit_id INTEGER, "
            "service_day TEXT, outcome TEXT, fee_cents INTEGER)"
        )
        db.executemany("INSERT INTO units VALUES (?, ?)", units)
        db.executemany(
            "INSERT INTO visits VALUES (?, ?, ?, ?, ?)",
            ((vid, uid, day.isoformat(), outcome, fee) for vid, uid, day, outcome, fee in visits),
        )
        return dict(db.execute(query).fetchone())


def reference(seed: int) -> dict[str, int]:
    units, visits = rows(seed)
    answer = sqlite_answers(units, visits)
    _check(answer == {k: select(units, visits, rule) for k, rule in rules().items() if k.startswith("A")})
    return answer


def coincidences() -> dict[str, list[tuple[int, str]]]:
    """Where would changing selection order or scope still produce the right scalar?"""
    same: dict[str, list[tuple[int, str]]] = {name: [] for name in ("day", "id", "region", "unregistered")}
    invert = {"highest": "lowest", "lowest": "highest", "earliest": "latest", "latest": "earliest"}
    for seed in SEEDS:
        units, visits = rows(seed)
        correct = reference(seed)
        missing = {v[1] for v in visits} - {u[0] for u in units}
        for key, rule in rules().items():
            if key not in correct:
                continue
            for index, name in ((3, "day"), (4, "id")):
                if rule[index]:
                    changed = rule.copy()
                    changed[index] = invert[rule[index]]
                    if select(units, visits, changed) == correct[key]:
                        same[name].append((seed, key))
            all_regions = [(k, rule[1]) for k, _ in units]
            if select(all_regions, visits, rule) == correct[key]:
                same["region"].append((seed, key))
            if select(units + [(k, rule[1]) for k in missing], visits, rule) == correct[key]:
                same["unregistered"].append((seed, key))
    return same


SETUP = "519dfe9317edab91929252b0fd80124a9ecd68e06c6d8d5ec56d37505258bd1a"
LINKED = "SELECT COUNT(*) FROM memory.ops.visits v JOIN assets.ops.units u ON v.unit_id = u.unit_id"


def _statement(
    stream: Iterator[dict], seen: set[str], sql: str, extra: str = "", catalogs: tuple[str, ...] = ()
) -> None:
    user = "t001_setup" if extra else "native"
    verify_event(next(stream), seen, VALIDATE + sql, user)
    verify_event(next(stream), seen, DISTRIBUTED + sql, user)
    verify_event(next(stream), seen, extra + sql, user, catalogs=catalogs)


def _check_fixture(seed: int, ref: TableRef, stream: Iterator[dict], seen: set[str], initial: bool) -> str:
    body, ctas, select, view, fetch = install_sql(seed, ref)
    if initial:
        _statement(stream, seen, body, ctas)
    _statement(stream, seen, select, view)
    for sql in (metadata_sql(ref), fetch):
        _statement(stream, seen, sql, catalogs=(ref.source,))
    return _sha(_strict(sorted(inputs(seed, ref))))


def verify_setup(seen: set[str]) -> None:
    setup = iter(json.loads(line) for line in verified("setup.jsonl", SETUP).splitlines())
    for ref in FIELDS:
        item = next(setup)
        _check(item["schema"] == ref.source)
        (event,) = item["audit"]
        verify_event(event, seen, f"CREATE SCHEMA {ref.source}.ops", "t001_setup")
    for seed in SEEDS:
        for ref in FIELDS:
            item = next(setup)
            stream = iter(item["audit"])
            _check(item["seed"] == seed and item["table"] == ref.qualified)
            _check(item["source"] == _check_fixture(seed, ref, stream, seen, True))
            _check(next(stream, None) is None)
    for seed in SEEDS:
        item = next(setup)
        stream = iter(item["audit"])
        for ref in FIELDS:
            _, _, select, view, _ = install_sql(seed, ref)
            _statement(stream, seen, select, view)
        _statement(stream, seen, LINKED, catalogs=("assets", "memory"))
        units, visits = rows(seed)
        keys = {u[0] for u in units}
        _check(item["seed"] == seed and item["linked"] == sum(v[1] in keys for v in visits))
        _check(next(stream, None) is None)
    _check(next(setup, None) is None and len(seen) == 101)


EVENTS = "760074d9c52188a3e86b0657b734d903d8fb9a1177524087e5cf1f76d1d115c7"


def events() -> list[dict]:
    return [json.loads(line) for line in verified("events.jsonl", EVENTS).splitlines()]


def replay_read(rec: dict, job: dict, reply: dict, seen: set[str]) -> None:
    stream = iter(rec["audit"])

    def plan(sql: str) -> str | None:
        for prefix in (VALIDATE, DISTRIBUTED):
            item = next(stream)
            error = item["error"]
            _check(error is None or error in _CORRECTABLE | {"NOT_SUPPORTED"})
            verify_event(item, seen, prefix + sql, error=error)
            if error:
                return "planner"
        return None

    draft = proposal(job, reply, plan)
    _check(_strict(draft) == _strict(rec["draft"]))
    if "sql" in draft:
        sql = draft["sql"]
        _check(allowed(sql) and not job["id"].startswith("U"))
        reads = validate_drafted_sql(sql, RELEASE).tables
        sources = tuple(sorted({t.split(".")[0] for t in reads}))
        verify_event(next(stream), seen, sql, catalogs=sources)
    else:
        _check(rec["rows"] is None)
    _check(next(stream, None) is None)


OBSERVED = "05dc481e50013c349bfbf2f5009f0c9366a5567082d3f4a398ad20c37a8347af"


def observations() -> list[dict]:
    return [json.loads(line) for line in verified("observed.jsonl", OBSERVED).splitlines()]


def replay() -> list[dict]:
    keys = rules()
    terms = {k: v[2] for k, v in keys.items() if k.startswith("U")}
    calls = events()
    obs = observations()
    _check(len(calls) == 256 and len(obs) == 387)
    hashes = [s["prompt_sha256"] for s in calls[::2]]
    _check(hashes[:64] == hashes[127:63:-1] and len(set(hashes)) == 64)
    seen: set[str] = set()
    verify_setup(seen)
    oracle = []
    for seed, source in zip(SEEDS, obs[::129], strict=True):
        stream = iter(source["audit"])
        observed = {ref.qualified: _check_fixture(seed, ref, stream, seen, False) for ref in FIELDS}
        _check(next(stream, None) is None and source["seed"] == seed and observed == source["checked"])
        oracle.append(reference(seed))
    result = []
    for i, (job, start, end) in enumerate(zip(schedule(), calls[::2], calls[1::2], strict=True)):
        check_call(start, end, job, i, native_body)
        records = obs[i + 1 :: 129]
        draft = records[0]["draft"]
        for seed, rec in zip(SEEDS, records, strict=True):
            _check(rec["seed"] == seed and rec["index"] == i and rec["draft"] == draft)
            replay_read(rec, job, end["reply"], seen)
        key = job["id"]
        expected = [v[key] for v in oracle if key in v]
        answers = [rec["rows"] for rec in records]
        label = verdict(key, draft, answers, expected, terms=terms)
        result.append(dict(**job, verdict=label, expected=expected, answers=answers, metrics=end))
    _check(len(seen) == 1037)
    return result


def summary(scores: list[dict], arm: str) -> dict:
    _check(arm in ARMS)
    sample = [s for s in scores if s["arm"] == arm]
    _check(len(sample) == 32)
    indices = {i for i, s in enumerate(scores) if s["arm"] == arm}
    times = [s["metrics"]["ns"] / 1e6 for s in sample]
    reads = [
        r["audit"][-1]["ns"] / 1e6
        for r in observations()
        if "draft" in r and r["index"] in indices and "sql" in r["draft"]
    ]
    i, c, o = (sum(s["metrics"][key] for s in sample) for key in ("input", "cached", "output"))
    ranks = [
        sum("A01" <= s["id"] <= "A08" and s["order"] == order and s["verdict"] == "correct" for s in sample)
        for order in ("forward", "reverse")
    ]
    return dict(
        verdicts=Counter(s["verdict"] for s in sample),
        ordered=ranks,
        http_ms=(median(times), max(times)),
        tokens=(i, c, o),
        euros=((i - c) * 2.187685 + c * 0.218769 + o * 10.938426) / 1e6,
        reads=len(reads),
        read_ms=(median(reads), max(reads)) if reads else None,
    )


if __name__ == "__main__":
    scores = replay()
    print("Coincidences", coincidences())
    for arm in ARMS:
        print(arm, summary(scores, arm))
