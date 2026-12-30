"""The proof by figures of the lowering: every saved plan of the route, through the route's own
statement and through the algebra on each of its three targets, on the populations of its question.

Run from `packages/engine`:

    python -m trial.span_algebra_proof [--out FILE] [--shard K N] [--banks HARNESS]

The plans are the saved draft of every question of the developer sets and of sets G2 to G11 under
every request version of the route's own plan language, the plan the route ends with on each,
every other plan of the saved replies on the first question of a release it checks against, and
both plans of each entry of the frozen wrong-plan set. A developer question has the 12 populations
of its truth. With `--banks`, a Python file kept with the spent banks that defines BANKS,
bank(name), release(domain), populations(domain, count) and witness(domain) adds the questions of
those banks, each on 30 generated populations and its witness. A plan the route refuses is counted
and not compared.

The Trino target reads under the comparison's read policy. Its statement is compared wherever it
writes one; where the policy admits no form of a plan, or the shared screen refuses the statement,
the plan is counted as refused by the target, by capability, and the other targets are compared.
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import sqlite3
import sys
import typing
from collections import Counter
from pathlib import Path as FsPath

from tests.span_draft_sets import RELEASES, sets, truth
from tests.test_span_draft_wrong import cases as wrong_cases
from tests.test_span_draft_wrong import wrong_plans

from trial import span_draft_prompt
from trial.span_algebra import AlgebraError, check
from trial.span_algebra_backend import MEANINGS, trino_statement
from trial.span_algebra_lower import LowerError, lower
from trial.span_algebra_sql import PolicyRefused
from trial.span_draft_catalog import catalog
from trial.span_draft_model import Saved, text
from trial.span_draft_path import CHOSEN, Path
from trial.span_draft_plan import PlanError, compile_plan
from trial.span_staged_eval import execute

_ERRORS = (sqlite3.Error, AlgebraError, ValueError, TypeError, ZeroDivisionError, OverflowError)


def main(argv: list[str] | None = None) -> dict:
    """Runs the proof and returns the counts by status; writes every compared plan to `--out`."""
    args = _parser().parse_args(argv)
    questions, releases, populations = _questions(args.banks)
    plans = _plans(questions, releases)
    items = sorted(plans.items())[args.shard[0] :: args.shard[1]]
    rows = [_compare(json.loads(blob), key, origin, releases, populations) for blob, (key, origin) in items]
    for row, (blob, _) in zip(rows, items, strict=True):
        row["plan"] = blob
    if args.out:
        FsPath(args.out).write_text(json.dumps(rows, indent=0), encoding="utf-8")
    counts = dict(Counter(row["status"] for row in rows))
    counts["population runs"] = sum(row.get("populations", 0) for row in rows)
    for capability, n in Counter(row["trino refuses"] for row in rows if "trino refuses" in row).items():
        counts[f"trino refuses: {capability}"] = n
    print(json.dumps(counts))
    return counts


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="The proof by figures of the lowering.")
    parser.add_argument("--out", default="")
    parser.add_argument("--shard", nargs=2, type=int, default=[0, 1], metavar=("K", "N"))
    parser.add_argument("--banks", default="", help="a Python file that reads the spent banks")
    return parser


def _questions(harness: str) -> tuple[dict, dict, typing.Callable[[str], list]]:
    """The questions by key, their releases, and the populations of a key."""
    cases = {c.key: c for cs in sets().values() for c in cs if c.kind != "absent" and c.reference}
    for g in range(2, 12):
        module = importlib.import_module(f"tests.test_span_draft_set_g{g}")
        cases.update({c.key: c for c in getattr(module, f"SET_G{g}")})
    questions = {k: c.question for k, c in cases.items()}
    releases = {k: RELEASES[c.release] for k, c in cases.items()}
    banks = None
    if harness:
        spec = importlib.util.spec_from_file_location("span_algebra_proof_banks", harness)
        assert spec is not None and spec.loader is not None
        banks = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(FsPath(harness).parent))
        spec.loader.exec_module(banks)
        for name in banks.BANKS:
            for q in banks.bank(name)[0]:
                key = f"{q['domain']}/{q['index']}"
                questions[key] = q["question"]
                releases[key] = banks.release(q["domain"])
    for entry in wrong_plans():
        releases.setdefault(entry["key"], RELEASES[wrong_cases()[entry["key"]].release])
    found: dict[str, list] = {}

    def populations(key: str) -> list:
        if key not in found:
            if "/" in key:
                assert banks is not None
                d = int(key.split("/")[0])
                found[key] = [rows for rows, _ in banks.populations(d, 30)] + [banks.witness(d)[0]]
            else:
                case = cases.get(key) or wrong_cases()[key]
                found[key] = [rows for rows, _ in truth(case)]
        return found[key]

    return questions, releases, populations


def _plans(questions: dict, releases: dict) -> dict[str, tuple[str, str]]:
    saved = Saved()
    plans: dict[str, tuple[str, str]] = {}
    for key, question in questions.items():
        r = releases[key]
        for naming in typing.get_args(span_draft_prompt.Naming):
            if naming == "algebra":
                # Its plans are plans of the algebra itself, not of the route's own language.
                continue
            path = Path(saved, CHOSEN, repair=True, naming=naming)
            reply = saved(path.request(question, r))
            if reply is None:
                continue
            drafted = _plan(reply)
            if drafted is not None:
                plans.setdefault(json.dumps(drafted, sort_keys=True), (key, f"saved:{naming}"))
            try:
                final = path.outcome(question, reply, r).plan
            except Exception:  # noqa: BLE001 - a reply the route cannot read has no final plan
                final = None
            if isinstance(final, dict):
                plans.setdefault(json.dumps(final, sort_keys=True), (key, f"final:{naming}"))
    firsts: dict[int, str] = {}
    for key, r in releases.items():
        if key in questions:
            firsts.setdefault(id(r), key)
    for entry in saved.entries.values():
        plan = _plan(entry["reply"])
        if plan is None:
            continue
        blob = json.dumps(plan, sort_keys=True)
        if blob in plans:
            continue
        for key in sorted(firsts.values()):
            try:
                compile_plan(plan, catalog(releases[key]))
            except Exception:  # noqa: BLE001 - a plan of another release does not check here
                continue
            plans[blob] = (key, "store")
            break
    for entry in wrong_plans():
        for side in ("right", "wrong"):
            plans.setdefault(json.dumps(entry[side], sort_keys=True), (entry["key"], f"wrong set:{side}"))
    return plans


def _plan(reply: dict) -> dict | None:
    try:
        obj = json.loads(text(reply) or "")
    except (ValueError, TypeError):
        return None
    plan = obj.get("plan") if isinstance(obj, dict) else None
    return plan if isinstance(plan, dict) else None


def _compare(plan: dict, key: str, origin: str, releases: dict, populations: typing.Callable) -> dict:
    r = releases[key]
    cat = catalog(r)
    row: dict = dict(key=key, origin=origin)
    try:
        sql = compile_plan(plan, cat).sql
    except (PlanError, Exception):  # noqa: BLE001 - the route refuses it: not compared
        row["status"] = "route refuses"
        return row
    try:
        checked = check(lower(plan, cat), cat)
    except (LowerError, AlgebraError, KeyError) as error:
        row["status"] = "not lowered"
        row["error"] = f"{type(error).__name__}: {error}"[:300]
        return row
    try:
        trino_statement(checked, r)
    except PolicyRefused as refused:
        row["trino refuses"] = refused.capability
    bad = []
    found = populations(key)
    for at, (details, parents) in enumerate(found):
        figures: dict[str, object] = {}
        try:
            figures["route"] = execute(sql, r, details, parents)
        except _ERRORS as error:
            figures["route"] = f"error {type(error).__name__}: {str(error)[:120]}"
        for backend in MEANINGS:
            try:
                figures[backend.name] = backend.run(checked, r, details, parents)
            except PolicyRefused:
                continue
            except _ERRORS as error:
                figures[backend.name] = f"error {type(error).__name__}: {str(error)[:120]}"
        if len({str(v) for v in figures.values()}) > 1:
            bad.append(dict(population=at, figures=figures))
    row["populations"] = len(found)
    row["status"] = "agree" if not bad else "disagree"
    if bad:
        row["bad"] = bad[:3]
    return row


if __name__ == "__main__":
    main()
