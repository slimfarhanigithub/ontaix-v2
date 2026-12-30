"""Independent exact controls on visible populations, with old SQLite disagreements retained."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.group_ranking import compile_rank
from trial.integer_policy import screen
from trial.integer_reference import answers
from trial.integer_requests import DOMAINS, PAIRED, binding, freeze
from trial.integer_truth import fixture as old
from trial.integer_truth import sqlite_answers, verify_inputs
from trial.postgres_load import _check, _sha
from trial.rank_controls import controls
from trial.rank_inputs import fixture as new
from trial.rank_reference import expected as python
from trial.rank_sql_reference import expected as sqlite
from trial.suggestion_catalog import compact
from trial.thresholds import fixture as stress

BANKS = {"ranking": (new, 6), "integer": (old, 6), "thresholds": (stress, 10)}


def populations():
    for bank, (fixture, count) in BANKS.items():
        for d in DOMAINS:
            for seed in range(count):
                yield bank, fixture, d, seed


@lru_cache
def plans(d: int) -> dict[str, str]:
    _check(d in DOMAINS)
    result = {}
    for name, p in controls(d).items():
        sql = compile_rank(p, binding(d))
        _check(screen(sql, d) is None)
        result[name] = sql
    _check(len(set(result.values())) == len(result))
    return result


@lru_cache
def references(bank: str, d: int, seed: int) -> tuple[dict[str, int], dict[str, list[int]]]:
    fixture, size = BANKS[bank]
    _check(d in DOMAINS and 0 <= seed < size)
    rows, _ = fixture(d, seed)
    targets = {}
    for name, p in controls(d).items():
        value = python(p, rows)
        second = sqlite(p, rows)
        _check(type(value) is type(second) is int and value == second)
        targets[name] = value
    exact = answers(d, rows[0] if d in PAIRED else [], rows[-1])
    legacy = sqlite_answers(d, rows)
    _check(len(exact) == len(legacy) == 9 and exact[3] == targets[f"{d}-03"])
    differences = {
        f"{d}-{q:02}": [a, b] for q, (a, b) in enumerate(zip(legacy, exact, strict=True)) if a != b
    }
    return targets, differences


def fingerprint() -> str:
    freeze()
    verify_inputs()
    controls_and_sql = [(d, controls(d), plans(d)) for d in DOMAINS]
    inputs = [(bank, d, s, fn(d, s), references(bank, d, s)) for bank, fn, d, s in populations()]
    return _sha(compact((controls_and_sql, inputs)))
