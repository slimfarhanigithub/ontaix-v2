"""Verify repeated trials over the same six populations within a study."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from ontaix_engine.models.catalog import Catalog, TableRef
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial import definition_comparison, event_comparison, paired_benchmark
from trial.release_view import allowed_table

ERRORS = ("NOT_SUPPORTED", "DIVISION_BY_ZERO", "INVALID_FUNCTION_ARGUMENT", "NUMERIC_VALUE_OUT_OF_RANGE")


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent release experiment.")


@dataclass(frozen=True)
class Score:
    first: int
    repeat: int
    stable: int
    switched: int
    totals: event_comparison.Result


def _answers(values: list, wanted: list[int | None]) -> str:
    if any(v in ERRORS for v in values):
        return "unavailable"
    return definition_comparison._label(values, wanted)


def _verify(
    record: dict, catalog: Catalog, ref: TableRef, gaps: dict[str, str], gold: list[dict[str, int | None]]
) -> None:
    row = record.copy()
    key = row["id"]
    times = row.pop("times")
    boundary = row.pop("boundary")
    label = row.pop("boundary_verdict")
    row.pop("pass")
    row.pop("prompt_sha256")
    status = paired_benchmark.proposal_status(row, catalog, gaps.get(key))
    if status is None and not allowed_table(row["sql"], catalog, ref):
        status = "out_of_scope"
    if row["arm"].startswith("native") and "sql" in row:
        valid, tree = resolve_drafted_sql(row["sql"], catalog)
        _check(valid.ok and single_aggregate(tree))
    if status is not None:
        _check(times == [] and boundary == [] and row["answers"] == [])
        _check(row["verdict"] == label == status)
        return
    _check(isinstance(times, list) and len(times) == len(gold))
    _check(len(row["answers"]) == len(boundary) == 3)
    for pair, value in zip(times, row["answers"] + boundary, strict=True):
        _check(isinstance(pair, list) and len(pair) == 2)
        plan, read = pair
        _check(type(plan) is int and plan > 0 and type(read) is int and read >= 0)
        _check((read == 0) == (value == "rejected_plan"))
    wanted = [answers[key] for answers in gold]
    _check(row["verdict"] == _answers(row["answers"], wanted[:3]))
    _check(label == _answers(boundary, wanted[3:]))


def _score(rows: list[dict], field: str, gaps: dict[str, str]) -> Score:
    def successes(turn: str) -> set[str]:
        return {r["id"] for r in rows if r["pass"] == turn and r["id"] not in gaps and r[field] == "correct"}

    first, repeat = successes("forward"), successes("reverse")
    group = [{**r, "verdict": r[field]} for r in rows]
    totals = event_comparison.summarize(group, gaps)
    return Score(len(first), len(repeat), len(first & repeat), len(first ^ repeat), totals)


def replay(
    data: dict,
    arms: tuple[str, ...],
    questions: dict[str, str],
    catalogs: tuple[Catalog, ...],
    index: Callable[[str], int],
    gaps: Callable[[str], dict[str, str]],
    ref: TableRef,
    gold: list[dict[str, int | None]],
    instruction: Callable[[str], str] | None = None,
    system: Callable[[str, str], str] | None = None,
    glossary: Callable[[str], str] | None = None,
) -> dict[tuple[str, str], Score]:
    _check(len(gold) == 6)
    pairs = [(q, arms[(i + j) % len(arms)]) for i, q in enumerate(questions) for j in range(len(arms))]
    order = [
        (turn, q, arm)
        for turn, seq in (("forward", pairs), ("reverse", list(reversed(pairs))))
        for q, arm in seq
    ]
    rows = data["observations"]
    _check([(r["pass"], r["id"], r["arm"]) for r in rows] == order)
    block = ""
    if glossary is None:
        block = data["glossary_prefix"] + json.dumps(data["definitions"], separators=(",", ":"))
    prompts = {}
    for row in rows:
        key, arm, digest = row["id"], row["arm"], row["prompt_sha256"]
        _check(
            bool(re.fullmatch("[0-9a-f]{64}", digest)) and prompts.setdefault((key, arm), digest) == digest
        )
        bound = index(arm)
        if arm.startswith("native"):
            extra = instruction(arm) if instruction is not None else ""
            context = block if glossary is None else glossary(arm)
            appendix = f"\n\n{context}{extra}" if context or extra else ""
            question = f"{questions[key]}{appendix} {data['suffix']}"
            prompt = data["system"] if system is None else system(arm, data["system"])
            text = f"{prompt}\nCatalog:\n{data['contexts'][bound]}\n\nQuestion: {question}"
            _check(_hash(text) == digest)
        _verify(row, catalogs[bound], ref, gaps(arm), gold)
    _check(len(set(prompts.values())) == len(pairs))
    return {
        (arm, part): _score([r for r in rows if r["arm"] == arm], field, gaps(arm))
        for arm in arms
        for part, field in (("standard", "verdict"), ("boundary", "boundary_verdict"))
    }
