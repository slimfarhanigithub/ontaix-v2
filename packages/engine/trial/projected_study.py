"""Replay all six numerical percentage proposals with additional half-boundary controls."""

from __future__ import annotations

from functools import lru_cache
from random import Random

from ontaix_engine.analytics.projected_percentages import draft_projected_report
from ontaix_engine.models.draft import DraftedQuery
from trial.concise_requests import own
from trial.empty_study import controls as historical
from trial.empty_study import fixture as previous
from trial.empty_study import target as before
from trial.holdout_policy import screen
from trial.holdout_requests import Scoped, opportunities, release
from trial.holdout_truth import parcels, sqlite_answers
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.related_fixture import install, scoped
from trial.suggestion_catalog import compact
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

GROUPS = ((40, 7), (200, 29), (200, 57), (200, 113), (200, 199), (399, 2), (400, 2), (401, 2))
SEEDS = range(31 + len(GROUPS))


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(d == 34 and s in SEEDS)
    if s < 31:
        return previous(d, s)
    r = release(d)
    n, m = GROUPS[s - 31]
    rng = Random(s + 9418)
    raw = []
    sites = r.permitted_areas

    def add(entity, code, note, area):
        day = f"2033-01-{rng.randint(1, 28):02}"
        raw.append((len(raw) + 1, entity, day, code, 1, 1, note, area, is_flag(note, r.definition)))

    for i, k in enumerate(rng.sample(range(10000, 30000), n)):
        site = sites[i % len(sites)]
        other = sites[(i + 1) % len(sites)]
        add(k, "C", "HOLD", site)
        add(k, "R", "HOLD\nok" if i < m else "HOLDING", other)
        if i % 7 == 0:
            add(k, "C", None, site)
        if i < m:
            add(k, "C", "HOLD", "Excluded")
        else:
            add(k, "R", "HOLD", "Excluded")
    # A real flag with no collection must not enlarge the denominator.
    add(9, "I", "HOLD", sites[0])
    rng.shuffle(raw)
    visible = sorted(t for t in raw if t[7] in sites)
    _check(len(visible) == len(raw) - n)
    parts = install(r.table, r.fields, TYPES, raw, scoped(r.fields[7], sites), 11300 + s)
    return (visible,), [parts]


@lru_cache
def target(s: int) -> tuple[int, int]:
    if s < 31:
        pct, _, bp = before(s)
        return pct, bp
    n, m = GROUPS[s - 31]
    data, _ = fixture(34, s)
    python = parcels(*data)[4]
    sqlite = sqlite_answers(34, data)[4]
    _check(python == sqlite == (200 * m + n) // (2 * n))
    visits = {(t[1], t[7]) for t in data[0] if t[3] == "C"}
    flags = {(t[1], t[7]) for t in data[0] if "HOLD" in (t[6] or "").split("\n")}
    eligible = {k for k, _ in visits}
    qualifying = eligible & {k for k, _ in flags - visits}
    _check(len(eligible) == n and len(qualifying) == m)
    q, r = divmod(len(qualifying) * 10000, len(eligible))
    bp = q + int(2 * r >= len(eligible))
    _check(bp == (20000 * m + n) // (2 * n))
    return python, bp


def draft(job: dict, sql: str) -> str:
    plans = []

    class Plans(Scoped):
        def plan(self, sql):
            plans.append(sql)

    model = Replay(own(job, entity_ranks=True), dict(answerable=True, sql=sql, missing=[]))
    reply = draft_projected_report(job["question"], release(34), model, Plans(34))
    _check(model.used and reply.attempts == 1)
    if not isinstance(reply, DraftedQuery):
        raise ValueError("No proposal")
    _check(not reply.executed_by_engine and plans == [reply.sql] and screen(reply.sql, 34) is None)
    return reply.sql


@lru_cache
def controls() -> dict[str, tuple[str, int]]:
    job = next(j for j in opportunities() if j["arm"] == "native" and j["id"] == "34-04" and not j["repeat"])
    statements = {}
    current = historical()
    for key, (sql, index) in current.items():
        if index != 0 or not key.endswith(("-first", "-repeat")):
            continue
        revised = draft(job, sql)
        old = current.get(key + "-new", current.get(key + "-previous", (sql, 0)))[0]
        statements[key] = (revised, 0)
        if old != revised:
            statements[key + "-before"] = (old, 0)
    _check(sum(k.endswith(("-first", "-repeat")) for k in statements) == 6)
    # Authored scale variants with the same two independent denominator checks.
    basis = dict(
        job,
        question=job["question"]
        .replace("what percentage", "what share in basis points")
        .replace("whole percent", "whole basis point"),
    )
    for arm, k, token in (
        ("decimal", "34-04-langchain-first", "100.0"),
        ("double", "34-04-llamaindex-repeat", "100 *"),
    ):
        raw = current[k][0]
        _check(raw.count(token) == 1)
        sql = raw.replace(token, token.replace("100", "10000"))
        _check(screen(sql, 34) is None)
        candidate = draft(basis, sql)
        _check(candidate != sql)
        statements[arm + "-basis-before"] = (sql, 1)
        statements[arm + "-basis"] = (candidate, 1)
    return statements


def fingerprint() -> str:
    return _sha(compact((list(controls().items()), [(s, fixture(34, s), target(s)) for s in SEEDS])))
