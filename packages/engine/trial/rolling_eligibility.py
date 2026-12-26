"""Cross-check three explicit rules. No provider, reference hint or proposal substitution."""

from collections import defaultdict
from datetime import date
from functools import lru_cache

from trial.contributor_study import bank
from trial.postgres_load import _check
from trial.rolling_inputs import EXTRA as SEEDS
from trial.rolling_inputs import population
from trial.rolling_oracle import expected as sqlite
from trial.typed_reference import is_flag

DOMAINS = (34, 36, 40)
policies = ("observed", "events", "positive")


def controls(d: int) -> dict[str, dict]:
    r = bank(d).release(d)
    states = [code for _, code in r.states]
    selection = states[:2]
    reporting = states[2:]
    base = dict(
        group="area",
        days=3,
        score="quantity",
        score_codes=selection,
        value="cents",
        value_codes=reporting,
        best="max",
        tie="earliest",
    )
    return dict(
        volume=base,
        minimum=dict(
            base,
            days=1,
            score="cents",
            score_codes=[states[0]],
            value="quantity",
            value_codes=[],
            best="min",
            tie="latest",
        ),
        count=dict(
            base,
            days=7,
            score="count",
            score_codes=reporting,
            group="entity",
            tie="latest",
            value_codes=selection,
        ),
        balance=dict(
            base,
            days=2,
            score="cents",
            score_codes=reporting,
            group="entity",
            value="count",
            value_codes=selection,
            best="min",
        ),
    )


@lru_cache
def fixture(d: int, s: int) -> list[tuple]:
    _check(d in DOMAINS and s in SEEDS)
    r = bank(d).release(d)
    raw = population(d, s)
    _check(raw == population(d, s) and 0 < len(raw) <= 400 and len({x[0] for x in raw}) == len(raw))
    _check(any(x[7] == "Hidden" for x in raw))
    for k, i, t, c, q, a, n, p, b in raw:
        _check(type(k) is type(i) is int and min(k, i) > 0 and date.fromisoformat(t).isoformat() == t)
        _check(type(q) is type(a) is int and 0 <= q < 10**6 and abs(a) < 10**6)
        _check(c in dict(r.states).values() and (p in r.permitted_areas or p == "Hidden"))
        _check(n is None and b is is_flag(n, r.definition))
    return sorted(x for x in raw if x[7] in r.permitted_areas)


def expected(p: dict, rows: list[tuple], eligibility: str) -> int:
    by_group: dict = defaultdict(list)
    for row in rows:
        by_group[row[1 if p["group"] == "entity" else 7]].append((date.fromisoformat(row[2]), row))

    def total(source, role):
        term = p[role]
        return sum(1 if term == "count" else row[4 if term == "quantity" else 5] for row in source)

    result = 0
    for events in by_group.values():
        winner = None
        for end in sorted({t for t, _ in events}, reverse=p["tie"] == "latest"):
            window = [r for t, r in events if 0 <= (end - t).days < p["days"]]
            matching = [r for r in window if not p["score_codes"] or r[3] in p["score_codes"]]
            score = total(matching, "score")
            if eligibility == "events" and not matching or eligibility == "positive" and score <= 0:
                continue
            if winner is None or (score > winner[0] if p["best"] == "max" else score < winner[0]):
                output = total(
                    [r for r in window if not p["value_codes"] or r[3] in p["value_codes"]], "value"
                )
                winner = (score, output)
        if winner is not None:
            result += winner[1]
    return result


@lru_cache
def targets(d: int, s: int) -> dict:
    rows = fixture(d, s)
    values = {}
    for name, p in controls(d).items():
        for policy in policies:
            got = expected(p, rows, policy)
            other = sqlite(p, rows, eligible=policy)
            _check(type(got) is type(other) is int and got == other)
            values[name, policy] = got
    return values
