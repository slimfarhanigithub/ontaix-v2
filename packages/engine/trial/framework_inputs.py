"""Inputs for a matched five-way transport comparison on the closed integer study."""

from __future__ import annotations

import json
from dataclasses import replace
from functools import lru_cache

from trial import (
    concise_preflight,
    entity_preflight,
    exact_spread_preflight,
    mean_preflight,
    product_preflight,
    week_preflight,
)
from trial import integer_requests as study
from trial.candidate_preflight import Probe, _retained, _scripted, _text
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact

ADDITIONAL = ("haystack", "pydantic_ai")
ARMS = (*study.ARMS, *ADDITIONAL)
SOURCES = (
    _scripted,
    concise_preflight._extra,
    entity_preflight._entity,
    week_preflight.examples,
    mean_preflight.examples,
    product_preflight.examples,
    exact_spread_preflight.examples,
)


def _boundary(job: dict):
    sql = f"SELECT COUNT(*) FROM {study.release(job['domain']).table}"
    for name, suffix, kind in (
        ("one-end", ";", "sql"),
        ("two-ends", ";;", "invalid"),
        ("split-ends", "; ;", "invalid"),
        ("result", "\nSQLResult: 1", "invalid"),
        ("second", "\nSQLQuery: SELECT 1", "invalid"),
        ("mixed", "\nREFUSE: price", "invalid"),
    ):
        data = dict(answerable=True, sql=sql + suffix, missing=[])
        yield Probe("boundary-" + name, job, _text(job["arm"], data), kind)


def _scripts(job: dict):
    for source in SOURCES:
        yield from source(job)
    yield from _boundary(job)


def _archive():
    # The source records kept parsed proposals only. Never infer discarded text.
    for p in _retained():
        donor = p.job["arm"]
        if donor == "native":
            data: dict = json.loads(p.raw)
        elif p.kind == "gap":
            _check(p.raw.startswith("REFUSE: "))
            data = dict(answerable=False, sql=None, missing=[p.raw[8:]])
        else:
            data = dict(answerable=True, sql=p.raw, missing=[])
        # The text protocol has a single gap field. Preserve every reason
        # and its order in one field on all paths, including native.
        data.pop("confidence", None)
        if not data["answerable"]:
            data["missing"] = [", ".join(data["missing"])]
        yield {
            arm: Probe("retained-" + donor, dict(p.job, arm=arm), _text(arm, data), p.kind) for arm in ARMS
        }


def fingerprint(group: dict[str, Probe]) -> str:
    return _sha(
        compact(
            [(arm, group[arm].job, group[arm].name, group[arm].kind, _sha(group[arm].raw)) for arm in ARMS]
        )
    )


@lru_cache(maxsize=1)
def bank() -> list[dict[str, Probe]]:
    # Align by domain and case name, independent of the rotating donor schedule.
    scripted = {}
    for job in study.schedule():
        if job["id"].endswith("-03") and not job["repeat"]:
            for probe in _scripts(job):
                record = scripted.setdefault((job["id"], probe.name), {})
                _check(job["arm"] not in record)
                record[job["arm"]] = probe
    groups = list(scripted.values())
    for group in groups:
        _check(set(group) == set(study.ARMS))
        old = group["langchain"]
        for arm in ADDITIONAL:
            group[arm] = replace(old, job=dict(old.job, arm=arm))
    groups.extend(_archive())
    for group in groups:
        _check(len({p.kind for p in group.values()}) == 1)
        _check(len({group[a].raw for a in ARMS[1:]}) == 1)
        _check(all(dict(p.job, arm="native") == group["native"].job for p in group.values()))
    _check(len(groups) == 382 and len({fingerprint(g) for g in groups}) == 382)
    return groups


def digest() -> str:
    return _sha(compact([fingerprint(group) for group in bank()]))
