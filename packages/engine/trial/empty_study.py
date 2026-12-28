"""Repeat all retained percentage and window drafts against old and new released populations."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache
from random import Random

from ontaix_engine.analytics.concise_draft import draft_concise_report
from ontaix_engine.models.draft import DraftedQuery
from trial.concise_requests import own
from trial.entity_inputs import fixture as boundary
from trial.holdout_policy import screen
from trial.holdout_requests import Scoped, opportunities, release
from trial.holdout_truth import parcels, sqlite_answers
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.precision_study import WINDOW
from trial.precision_study import fixture as previous
from trial.related_fixture import install, scoped
from trial.suggestion_catalog import compact
from trial.transfer_study import attempts
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

# (eligible entities, eligible with a matching event elsewhere).
# Exact half, either side, all, none, low and high prevalence.
GROUPS = (
    (3, 1),
    (3, 2),
    (7, 3),
    (8, 7),
    (9, 1),
    (11, 6),
    (15, 15),
    (16, 0),
    (24, 3),
    (99, 32),
    (101, 50),
    (125, 62),
)
SEEDS = range(19 + len(GROUPS))


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(d == 34 and s in SEEDS)
    if s < 16:
        return previous(d, s)
    if s < 19:
        return boundary(d, s - 10)
    r = release(d)
    home, away, quiet, rare = r.permitted_areas
    n, m = GROUPS[s - 19]
    rng = Random(s + 3623)
    raw = []
    start = date(2032, 2, 28)

    def add(entity, offset, code, units, value, note, area):
        day = (start + timedelta(days=offset)).isoformat()
        raw.append((len(raw) + 1, entity, day, code, units, value, note, area, is_flag(note, r.definition)))

    for i in range(n):
        k = 300 + i
        day = i % 4 if s % 2 else 4 * i
        add(k, day, "C", i % 7, -6, "HOLD", home)
        add(k, day + 2, "I", 0, rng.randint(-50, 50), "HOLDING", home)
        if i % 2 == 0:
            add(k, day, "C", 0, 10, None, home)
        if i < m:
            add(k, day + 1, "I", 1, -5, "line\nHOLD", away)
            add(k, day + 10, "R", 7, 8, "HOLD", away)
        else:
            add(k, day + 3, "R", 1, 15, "HOLD\r\nline", away)
            add(k, day + 4, "I", 1, 1, "HOLD", home)
        add(k, 1, "I", 999, 999, "HOLD", "Excluded")
    # Two distinct idle-score cases. A collection can have zero pieces.
    add(225, 0, "I", 0, -83, "HOLD", quiet)
    add(225, 4, "R", 0, 22, None, quiet)
    add(226, 0, "R", 0, 23, None, rare)
    add(226, 8, "L", 0, 0, None, rare)
    add(226, 8, "I", 0, 100, None, rare)
    rng.shuffle(raw)
    visible = sorted(row for row in raw if row[7] in r.permitted_areas)
    _check(len(visible) == len(raw) - n)
    parts = install(r.table, r.fields, TYPES, raw, scoped(r.fields[7], r.permitted_areas), 9400 + s)
    return (visible,), [parts]


@lru_cache
def target(s: int) -> tuple[int, int, int]:
    data, _ = fixture(34, s)
    rows = data[0]
    python = parcels(*data)
    sqlite = sqlite_answers(34, data)
    _check(python[4:6] == sqlite[4:6])
    collected = {(p[1], p[7]) for p in rows if p[3] == "C"}
    flagged = {(p[1], p[7]) for p in rows if "HOLD" in (p[6] or "").split("\n")}
    eligible = {k for k, _ in collected}
    n = len(eligible)
    m = len(eligible & {k for k, _ in flagged - collected})
    if s >= 19:
        _check((n, m) == GROUPS[s - 19])

    def rounded(scale: int) -> int:
        if n == 0:
            return 0
        q, r = divmod(m * scale, n)
        return q + int(2 * r >= n)

    # Recompute the basis-point variant from grouped verified flags.
    # This calculation never parses the annotation text.
    grouped = defaultdict(list)
    for row in rows:
        grouped[row[1]].append(row)
    votes = []
    for group in grouped.values():
        sites = {p[7] for p in group if p[3] == "C"}
        if sites:
            votes.append(any(p[8] and p[7] not in sites for p in group))
    bp = (20000 * sum(votes) + len(votes)) // (2 * len(votes)) if votes else 0
    _check(python[4] == rounded(100) and bp == rounded(10000))
    return python[4], python[5], rounded(10000)


def draft(job: dict, proposal: dict) -> str:
    plans = []

    class Plans(Scoped):
        def plan(self, sql):
            plans.append(sql)

    model = Replay(own(job, entity_ranks=True), proposal)
    reply = draft_concise_report(
        job["question"], release(34), model, Plans(34), entity_ranks=True, exact_fallbacks=True
    )
    _check(model.used and reply.attempts == 1 and isinstance(reply, DraftedQuery))
    if not isinstance(reply, DraftedQuery):
        raise ValueError("No proposal")
    _check(not reply.executed_by_engine and plans == [reply.sql] and screen(reply.sql, 34) is None)
    return reply.sql


@lru_cache
def controls() -> dict[str, tuple[str, int]]:
    statements = {}
    jobs = {j["id"]: j for j in opportunities() if j["arm"] == "native" and not j["repeat"]}
    for a in attempts():
        if a.domain != 34 or a.position not in (4, 5):
            continue
        if not a.proposed or not a.revised:
            raise ValueError("Unavailable SQL")
        job = jobs[a.key[:5]]
        proposed = dict(answerable=True, sql=a.proposed, missing=[])
        revised = draft(job, proposed)
        index = a.position - 4
        statements[a.key] = (a.proposed, index)
        if a.revised != a.proposed:
            statements[a.key + "-previous"] = (a.revised, index)
        if revised != a.revised:
            statements[a.key + "-new"] = (revised, index)
        if a.position == 5:
            _check(revised == a.proposed)
    _check(sum(k.endswith(("-first", "-repeat")) for k in statements) == 9)
    statements["typed-window"] = (
        draft(jobs["34-05"], dict(answerable=True, sql=None, missing=[], window=WINDOW)),
        1,
    )
    # Authored variant. The proposal and reference change only in scale.
    pattern = statements["34-04-langchain-repeat"][0]
    _check(pattern.count("100.0") == 1)
    basis = pattern.replace("100.0", "10000.0")
    item = jobs["34-04"]
    job = dict(
        item,
        question=item["question"]
        .replace("whole percent", "whole basis point")
        .replace("what percentage", "how many basis points"),
    )
    _check(job != item)
    updated = draft(job, dict(answerable=True, sql=basis, missing=[]))
    _check(updated != basis and screen(basis, 34) is None)
    statements["basis-original"] = (basis, 2)
    statements["basis-revised"] = (updated, 2)
    return statements


def fingerprint() -> str:
    return _sha(compact((list(controls().items()), [(s, fixture(34, s), target(s)) for s in SEEDS])))
