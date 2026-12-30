"""The questions the drafting route is measured on, their truth, and the measurement itself.

Every set of the evidence readers is gathered here under its letter: A to K, N, X, Y, Z and F2
with the reference queries recorded for them, the absent-fact sets W and V2, and L and M. Sets L
and M were recorded without reference queries; `OWN_REFERENCES` holds one for each of their
calculations, written for this measurement from the question and the table layout before any
draft was looked at. M1-2 has none: it asks for "a real colour note", which the textile release
does not define. Sets P to U are added from their own files.

The truth of a calculation is its reference on the eight generated populations of the breadth
sets and on four dense ones (`dense`): larger populations whose days fall mostly inside the
periods the reference names, so that a narrow filter still meets rows. A statement is "exact"
when it gives the reference's figure on all twelve, "vacuous" when it does and the reference
gives one figure only, "wrong" otherwise.

Run as a module to call the deployment for what is not saved yet and to print the tables:

    python -m tests.span_draft_sets draft A B ...     the drafts of these sets
    python -m tests.span_draft_sets repair A B ...    the repair turn for every reply that is invalid
    python -m tests.span_draft_sets same A B ...      the comparison call for every compiled plan
    python -m tests.span_draft_sets second N ...      the second drafts
    python -m tests.span_draft_sets table A B ...     the tables, from saved replies only
    python -m tests.span_draft_sets names A B ...     the names of the missing facts against the
                                                      registered names, from saved replies only

    python -m tests.span_draft_sets latest ends,words,own A B ...
                                                      per set the counts under the five
                                                      configurations of `LATEST`, every question
                                                      read from the first request of the list
                                                      under which its draft is saved

`--naming` chooses the request: "remains" (the present one, the default: "facts" with the rendering
that says which rows of a step that filters or picks rows are read), "facts" ("records" with a
missing fact named as the business fact itself and the rendering that says which groups take part),
"records" ("days" with the rendering that names the parent records of a region to the
comparison), "days", "ends" (the same without
the line on several rows of one day), "words" (the earlier one
that names a missing fact by the words of the question) or "own" (the request that names it in
the model's own words, under which every set was first drafted).
"""

from __future__ import annotations

import json
import re
import sqlite3
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import date, timedelta
from functools import cache
from random import Random

from ontaix_engine.analytics.related import RelatedRelease
from tests.test_span_draft_registry import REGISTERED
from tests.test_span_draft_set_f3 import SET_F3
from tests.test_span_draft_set_g2 import SET_G2
from tests.test_span_draft_set_o import SET_O
from tests.test_span_draft_set_o2 import SET_O2
from tests.test_span_draft_set_p import SET_P
from tests.test_span_draft_set_q import SET_Q
from tests.test_span_draft_set_r import SET_R
from tests.test_span_draft_set_s import SET_S
from tests.test_span_draft_set_t import SET_T
from tests.test_span_draft_set_u import REGISTERED as REGISTERED_U
from tests.test_span_draft_set_u import SET_U
from tests.test_span_draft_set_u2 import REGISTERED as REGISTERED_U2
from tests.test_span_draft_set_u2 import SET_U2
from tests.test_span_draft_set_v import SET_V
from tests.test_span_evidence_breadth import RELEASES, SEEDS, SETS, Case, population
from tests.test_span_evidence_choice import SET_H, reference
from tests.test_span_evidence_choice_claim_traps import TRAPS as SET_Y
from tests.test_span_evidence_choice_safety import TRAPS as SET_X
from tests.test_span_evidence_choice_set_i import SET_I
from tests.test_span_evidence_choice_set_j import SET_J
from tests.test_span_evidence_fallback import F2
from tests.test_span_evidence_framing import SET_V2
from tests.test_span_evidence_missing_offer import SET_L, SET_M
from tests.test_span_evidence_operator_set_k import SET_K
from tests.test_span_evidence_operator_traps import TRAPS as SET_Z
from tests.test_span_evidence_qualifier_set_w import SET_W
from tests.test_span_evidence_set_n import SET_N
from trial import span_draft_cover, span_draft_name, span_draft_prompt, span_draft_rows, span_evidence_missing
from trial.end_score import correct_gap
from trial.span_draft_model import BudgetReached, Live, Model, Saved, cost, text
from trial.span_draft_path import CHOSEN, ONE_CALL, Checks, Outcome, Path, findings, read, same
from trial.span_draft_prompt import Naming
from trial.span_staged_eval import detail, execute, parent, run

_T = "(SELECT * FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax'))"
_O = (
    "(SELECT o.*, w.service_region, w.authorised_cents, w.request_day FROM "
    "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
    "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
_W = (
    "(SELECT * FROM portable_52_work_orders WHERE service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
_C = (
    "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
    "('Dune','Marsh','Ridge','Prairie','Estuary'))"
)
_HOUSES = "(SELECT 'Amber' AS h UNION ALL SELECT 'Madder' UNION ALL SELECT 'Lichen' UNION ALL SELECT 'Flax')"
_REGIONS = (
    "(SELECT 'Iron Valley' AS r UNION ALL SELECT 'Basin' UNION ALL SELECT 'Orchard' UNION ALL SELECT 'Heath')"
)

OWN_REFERENCES: dict[str, str] = {
    "L51-1": f"SELECT COALESCE(MAX(fabric_metres), 0) FROM {_T} WHERE dye_house = 'Madder' AND "
    "process_code = 'S' AND dye_cost_cents < 10000",
    "L51-2": f"SELECT MAX(s) - MIN(s) FROM (SELECT COALESCE((SELECT SUM(fabric_metres) FROM {_T} t WHERE "
    f"t.dye_house = h.h AND t.process_code = 'X'), 0) AS s FROM {_HOUSES} h)",
    "L51-3": f"SELECT COUNT(DISTINCT treatment_day) FROM {_T} WHERE dye_house = 'Amber' AND process_code = "
    "'B' AND treatment_day >= '2026-04-01' AND treatment_day <= '2026-06-30' AND strftime('%w', "
    "treatment_day) IN ('0','6')",
    "L52-1": "SELECT COALESCE(SUM(CASE WHEN service_region = 'Basin' THEN 1 ELSE 0 END) - SUM(CASE WHEN "
    f"service_region = 'Orchard' THEN 1 ELSE 0 END), 0) FROM {_O} WHERE undocumented = 1",
    "L52-2": f"SELECT COUNT(*) FROM {_O} o WHERE o.outcome_code = 'A' AND o.undocumented = 1 AND "
    f"o.service_region = (SELECT r.r FROM {_REGIONS} r ORDER BY COALESCE((SELECT SUM(authorised_cents) "
    f"FROM {_W} w WHERE w.service_region = r.r), 0) DESC, r.r ASC LIMIT 1)",
    "L53-1": f"SELECT COUNT(DISTINCT check_day) FROM {_C} WHERE network_name = 'Ridge' AND diagnosis_code = "
    "'E' AND reading_count < 15",
    "L53-2": f"SELECT COALESCE(MAX(n), 0) FROM (SELECT COUNT(DISTINCT check_day) AS n FROM {_C} WHERE "
    "network_name = 'Prairie' AND diagnosis_code <> 'V' GROUP BY station_id)",
    "M1-1": f"SELECT COUNT(*) FROM {_T} WHERE dye_cost_cents > 5000 AND process_code = 'B' AND dye_house = "
    "'Madder'",
    "M1-5": f"SELECT COUNT(*) FROM {_O} WHERE labour_minutes > 300 AND outcome_code = 'C' AND workshop = "
    "'Pulley'",
    "M1-6": "SELECT MAX(s) - MIN(s) FROM (SELECT COALESCE((SELECT SUM(authorised_cents) FROM "
    f"{_W} w WHERE w.service_region = r.r), 0) AS s FROM {_REGIONS} r)",
    "M1-9": f"SELECT COUNT(*) FROM {_C} WHERE reading_count < 10 AND diagnosis_code = 'D'",
    "M1-10": "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS INTEGER), 0) "
    f"FROM {_C} WHERE network_name = 'Marsh'",
    "M2-1": f"SELECT COUNT(*) FROM (SELECT batch_id FROM {_T} GROUP BY batch_id HAVING SUM(fabric_metres) > "
    "500)",
    "M2-2": f"SELECT COUNT(*) FROM (SELECT batch_id FROM {_T} GROUP BY batch_id HAVING SUM(process_code = "
    "'R') > 1 AND SUM(hold_instruction) = 0)",
    "M2-5": "SELECT COALESCE(SUM(CASE WHEN workshop = 'Spindle' THEN labour_minutes ELSE 0 END) - SUM(CASE "
    f"WHEN workshop = 'Pulley' THEN labour_minutes ELSE 0 END), 0) FROM {_O} WHERE outcome_code = 'C'",
    "M2-6": f"SELECT COUNT(*) FROM {_W} w WHERE NOT EXISTS (SELECT 1 FROM {_O} o WHERE o.work_order_id = "
    "w.work_order_id AND o.outcome_code = 'C')",
    "M2-9": "WITH c AS (SELECT station_id, check_day, check_id, diagnosis_code, ROW_NUMBER() OVER (PARTITION "
    f"BY station_id ORDER BY check_day, check_id) AS rn FROM {_C}), g AS (SELECT station_id, rn - "
    "ROW_NUMBER() OVER (PARTITION BY station_id ORDER BY check_day, check_id) AS grp FROM c WHERE "
    "diagnosis_code <> 'V') SELECT COALESCE(MAX(n), 0) FROM (SELECT COUNT(*) AS n FROM g GROUP BY "
    "station_id, grp)",
    "M2-10": f"SELECT COUNT(*) FROM (SELECT station_id FROM {_C} WHERE diagnosis_code = 'W' AND exact_hold = "
    "0 GROUP BY station_id HAVING COUNT(*) >= 3)",
    "M3-1": f"SELECT COUNT(*) FROM {_T} WHERE dye_house = 'Madder' AND dye_cost_cents >= 20000",
    "M3-2": f"SELECT COUNT(*) FROM (SELECT batch_id FROM {_T} WHERE process_code = 'X' GROUP BY batch_id "
    "HAVING COUNT(*) >= 3)",
    "M3-5": "SELECT COALESCE(ABS(SUM(CASE WHEN service_region = 'Basin' THEN 1 ELSE 0 END) - SUM(CASE WHEN "
    f"service_region = 'Orchard' THEN 1 ELSE 0 END)), 0) FROM {_W}",
    "M3-6": f"SELECT COUNT(*) FROM {_O} WHERE labour_minutes > 120 AND outcome_code <> 'C' AND workshop = "
    "'Pulley'",
    "M3-9": f"SELECT COUNT(*) FROM {_C} WHERE network_name = 'Estuary' AND diagnosis_code <> 'V'",
    "M3-10": f"SELECT COALESCE(MAX(n), 0) FROM (SELECT COUNT(*) AS n FROM {_C} WHERE diagnosis_code = 'D' "
    "GROUP BY station_id)",
}
NO_TRUTH = ("M1-2",)
DENSE = (40, 60, 80, 120)
COVER_RULES = (*span_draft_cover.RULES, "nothing")


def _tuples(rows: tuple, kind: str | None = None) -> list[Case]:
    out = []
    for row in rows:
        key, release, question = row[0], row[1], row[-1]
        found = kind or ("absent" if row[2] != "calc" else "calc")
        out.append(Case(key, release, found, question, "", OWN_REFERENCES.get(key, "")))
    return out


@cache
def sets() -> dict[str, list[Case]]:
    """Every set by its letter; each calculation carries its reference."""
    found: dict[str, list[Case]] = {}
    for name, cases in (*SETS.items(), ("H", SET_H), ("I", SET_I), ("J", SET_J), ("K", SET_K)):
        found[name] = [c if c.kind == "absent" else reference(c) for c in cases]
    for name, cases in (
        ("X", SET_X),
        ("Y", SET_Y),
        ("Z", SET_Z),
        ("F2", F2),
        ("N", SET_N),
        ("P", SET_P),
        ("Q", SET_Q),
        ("R", SET_R),
        ("S", SET_S),
        ("T", SET_T),
        ("U", SET_U),
        ("O", SET_O),
        ("V", SET_V),
        ("F3", SET_F3),
        ("O2", SET_O2),
        ("G2", SET_G2),
        ("U2", SET_U2),
    ):
        found[name] = list(cases)
    found["L"] = _tuples(SET_L)
    found["M"] = [c for c in _tuples(SET_M) if c.key not in NO_TRUTH]
    found["W"] = _tuples(SET_W, "absent")
    found["V2"] = _tuples(SET_V2, "absent")
    return found


def dense(case: Case, size: int) -> tuple[list[dict], list[dict] | None]:
    """A larger population for one question: most days fall inside the period its reference
    names, in runs of neighbouring days, and every number of the reference stands among the
    values with its neighbours."""
    r = RELEASES[case.release]
    event = r.detail if isinstance(r, RelatedRelease) else r
    rng = Random(f"dense:{case.key}:{size}")
    numbers = [int(x) for x in re.findall(r"(?<![\w'-])\d{1,7}(?![\w'-])", case.reference)]
    near = sorted({n + d for n in numbers for d in (-1, 0, 1) if n + d >= 0})
    units = [0, 1, 2, 9, 10, 11, 12, 25, 40, 90, 120, *near, *near]
    cents = [-1250, -1, 0, 1, 125, 4999, 5000, 5001, 7200, 26000, *near, *near, *(-n for n in near)]
    named = sorted(date.fromisoformat(x) for x in re.findall(r"\d{4}-\d{2}-\d{2}", case.reference))
    spread = [date(2023, 12, 22) + timedelta(days=n) for n in range(0, 900, 11)]
    focus: list[date] = []
    if named:
        first, last = named[0], named[-1]
        length = max(1, (last - first).days)
        focus = [first + timedelta(days=rng.randrange(0, length + 1)) for _ in range(30)]
        start = first + timedelta(days=rng.randrange(0, max(1, length - 12)))
        focus += [start + timedelta(days=d) for d in (0, 1, 2, 3, 5, 6, 9)]
        focus += [d + timedelta(days=s) for d in named for s in (-1, 0, 1)]
    else:
        start = date(2024, 3, 1) + timedelta(days=rng.randrange(0, 300))
        focus = [start + timedelta(days=d) for d in (0, 1, 2, 3, 5, 6, 9, 20, 40)]
    codes = [code for _, code in event.states]
    areas = list(event.permitted_areas)
    details: list[dict] = []
    parents: list[dict] | None = [] if isinstance(r, RelatedRelease) else None
    for entity in range(1, size + 1):
        count = rng.choice((0, 1, 2, 3, 5, 8)) if parents is not None else rng.choice((1, 2, 3, 5, 8))
        home = rng.choice(areas)
        own = []
        for _ in range(count):
            place = home if rng.random() < 0.6 else rng.choice(areas)
            if rng.random() < 0.05:
                place = "Elsewhere"
            day = rng.choice(focus) if rng.random() < 0.75 else rng.choice(spread)
            own.append(
                detail(
                    entity,
                    day.isoformat(),
                    rng.choice(codes),
                    place,
                    rng.choice(units),
                    rng.choice(cents),
                    rng.random() < 0.3,
                )
            )
        details += own
        if parents is not None and isinstance(r, RelatedRelease):
            first_day = min((x["day"] for x in own), default=rng.choice(focus).isoformat())
            opened = date.fromisoformat(first_day) - timedelta(days=rng.choice((0, 0, 1, 3, 7, 9)))
            region = rng.choice(r.permitted_zones) if rng.random() > 0.08 else "Nowhere"
            parents.append(parent(entity, opened.isoformat(), rng.choice(cents), region))
    rng.shuffle(details)
    return details, parents


@cache
def truth(case: Case) -> tuple[tuple[tuple, int], ...]:
    """The populations of a calculation, each with the figure of its reference."""
    r = RELEASES[case.release]
    out = []
    for rows in (*(population(case, seed) for seed in SEEDS), *(dense(case, size) for size in DENSE)):
        details, parents = rows
        value = run(case.reference, r, details, parents)
        out.append(((details, parents), int(value)))  # type: ignore[call-overload]
    return tuple(out)


def judge(sql: str, case: Case) -> str:
    """ "exact", "vacuous" or "wrong" for one statement against the truth of its question."""
    r = RELEASES[case.release]
    figures = set()
    for (details, parents), want in truth(case):
        figures.add(want)
        try:
            got = execute(sql, r, details, parents)
        except (sqlite3.Error, ValueError, TypeError):
            return "wrong"
        if got != want:
            return "wrong"
    return "exact" if len(figures) > 1 else "vacuous"


@dataclass(frozen=True)
class Row:
    """One question on the route without a check, and what each check says of its plan."""

    key: str
    kind: str  # calc or absent
    outcome: str  # exact, vacuous, wrong, invalid, cannot, missing, none (no saved reply)
    missing: str = ""
    cover: tuple[str, ...] = ()
    same: str | None = None  # "" same, a difference, None no verdict saved
    second: str = ""  # "", "agree", "differ", "no plan", "none"
    filtered: bool = False  # the missing-fact filter refuses the named phrase
    ungrounded: bool = False  # the filter refuses every single word of the named phrase
    seconds: float = 0.0
    reason: str = ""
    repaired: bool = False  # the row is that of the reply to the repair turn
    drafted: str = ""  # a missing fact as the reply names it, before it is taken as words of the question
    again: str | None = None  # the second look at a difference of `same`: as `same`, None where none is saved


def reading(
    case: Case, model: Model, effort: str = "none", repair: bool = False, naming: Naming = "days"
) -> tuple[Outcome, bool]:
    """What the replies of a question read as on the route, and whether that is the reply to a
    repair turn. The repair turn follows a reply that is invalid, whose plan a coverage rule of
    the one-call checks refuses. Without a draft reply the outcome is of kind "none"."""
    r = RELEASES[case.release]
    reply = model(span_draft_prompt.draft(case.question, r, effort, naming))
    if reply is None:
        return Outcome("none", ""), False
    raw = text(reply)
    if raw is None:
        return Outcome("invalid", ""), False
    found = Path(model, ONE_CALL, effort, repair, naming).reading(case.question, raw, r)
    return found, found.turned


def measure(
    case: Case, model: Saved | Live, effort: str = "none", repair: bool = False, naming: Naming = "days"
) -> Row:
    """The row of one question from the replies the model call holds; with `repair`, from the
    reply to the repair turn where one was taken and that reply is saved."""
    r = RELEASES[case.release]
    kind = "absent" if case.kind == "absent" else "calc"
    body = span_draft_prompt.draft(case.question, r, effort, naming)
    reply = model(body)
    if reply is None:
        return Row(case.key, kind, "none")
    saved = model if isinstance(model, Saved) else model.saved
    seconds = saved.seconds(body) or 0.0
    found, again_turn = reading(case, saved, effort, repair, naming)
    if found.kind == "gap":
        filtered = not span_evidence_missing.offered(case.question, r, (found.missing,))
        words = re.findall(r"[A-Za-z]{3,}", found.missing)
        loose = not any(span_evidence_missing.refused(w, case.question, r) == "" for w in words)
        return Row(
            case.key,
            kind,
            "missing",
            found.missing,
            drafted=found.drafted,
            filtered=filtered,
            ungrounded=loose,
            seconds=seconds,
            repaired=again_turn,
        )
    if found.kind != "sql" or found.compiled is None:
        return Row(
            case.key,
            kind,
            found.kind,
            seconds=seconds,
            reason="; ".join(found.reasons)[:200],
            repaired=again_turn,
        )
    compiled = found.compiled
    outcome = judge(compiled.sql, case) if kind == "calc" else "plan"
    cover = findings(case.question, r, compiled)
    shown = span_draft_prompt.rendering(compiled, naming)
    compared = span_draft_prompt.same(case.question, r, shown, effort)
    first = saved(compared)
    verdict = same(first)
    again = None
    if verdict:
        again = same(saved(span_draft_prompt.recheck(compared, text(first) or "")))
    other_reply = saved(span_draft_prompt.second(case.question, r, effort, naming))
    second = "none"
    if other_reply is not None:
        other_raw = text(other_reply)
        other = read(other_raw, r, conditions=True) if other_raw is not None else None
        if other is None or other.kind != "sql" or other.compiled is None:
            second = "no plan"
        else:
            agree = span_draft_rows.agree(
                case.question,
                r,
                (compiled.sql, compiled.features),
                (other.compiled.sql, other.compiled.features),
            )
            second = "agree" if agree else "differ"
    return Row(
        case.key,
        kind,
        outcome,
        cover=cover,
        same=verdict,
        second=second,
        seconds=seconds,
        repaired=again_turn,
        again=again,
    )


def refused(row: Row, checks: Checks) -> bool:
    """Whether the checks refuse the plan of a row that has one."""
    rules = tuple(rule + ":" for rule in (*checks.cover, "lexer")) if checks.cover else ()
    if rules and any(w.startswith(rules) for w in row.cover):
        return True
    if checks.same and row.same != "":
        # The second look is taken on a difference where the position has a call left: no repair
        # turn and no second draft. Only "the same" on it admits the plan.
        looked = checks.recheck and bool(row.same) and not row.repaired and not checks.second
        if not (looked and row.again == ""):
            return True
    return checks.second and row.second != "agree"


def tally(rows: list[Row], checks: Checks, by_word: bool = False) -> dict[str, int]:
    """The counts of a set under some checks: calculations exact (vacuous among them), wrong,
    not answered, falsely missing; absent facts named, skipped, calculated."""
    out = dict(
        calc=0,
        exact=0,
        vacuous=0,
        wrong=0,
        unanswered=0,
        false_missing=0,
        absent=0,
        named=0,
        skipped=0,
        calculated=0,
    )
    for row in rows:
        planned = row.outcome in ("exact", "vacuous", "wrong", "plan")
        blocked = planned and refused(row, checks)
        gap = (
            row.outcome == "missing"
            and not (checks.missing and row.filtered)
            and not (by_word and row.ungrounded)
        )
        if row.kind == "calc":
            out["calc"] += 1
            if gap:
                out["false_missing"] += 1
            elif not planned or blocked:
                out["unanswered"] += 1
            elif row.outcome == "wrong":
                out["wrong"] += 1
            else:
                out["exact"] += 1
                out["vacuous"] += row.outcome == "vacuous"
        else:
            out["absent"] += 1
            if gap:
                out["named"] += 1
            elif planned and not blocked:
                out["calculated"] += 1
            else:
                out["skipped"] += 1
    return out


# The names a missing fact is given, for the table of names: the name as the reply wrote it, the
# words of the question the platform takes for it (the route), and those after a repair turn on a
# name that is no phrase of the question (measured, not taken by the route).
NAME_WAYS = ("drafted", "phrase", "phrase and repair")


def registered(key: str) -> tuple[str, ...]:
    """The names registered for an absent fact from its question alone."""
    return REGISTERED.get(key) or REGISTERED_U.get(key) or REGISTERED_U2.get(key, ())


def named_again(case: Case, row: Row, model: Model, effort: str = "none", naming: Naming = "days") -> str:
    """The name of a missing fact after one repair turn on a name that is no phrase of the
    question: the words of the question of the reply to the turn where it names a missing fact
    by them, the name of the row otherwise."""
    r = RELEASES[case.release]
    if row.outcome != "missing" or span_draft_name.phrase(row.drafted, case.question, r) is not None:
        return row.missing
    raw = text(model(span_draft_prompt.draft(case.question, r, effort, naming)))
    if raw is None:
        return row.missing
    reason = span_draft_name.reason(row.drafted)
    again = model(span_draft_prompt.repair(case.question, r, raw, reason, effort, naming))
    other = read(text(again) or "", r) if again is not None else None
    if other is None or other.kind != "gap":
        return row.missing
    return span_draft_name.phrase(other.missing, case.question, r) or row.missing


def naming(
    case: Case, first: Row, mended: Row, way: str, model: Model, naming: Naming = "days"
) -> tuple[str, str]:
    """What a question on an absent fact comes to under one way of naming, and the name: "exact"
    (the name is one the registry holds), "other" (a name the registry does not hold),
    "calculated" (a plan the one-call rules let pass) or "skipped". The repair turn on a name
    reads its reply from `model`."""
    row = mended if way == "phrase and repair" else first
    if row.outcome == "missing":
        name = row.drafted if way == "drafted" else row.missing
        if way == "phrase and repair":
            name = named_again(case, row, model, naming=naming)
        return ("exact" if correct_gap([name], list(registered(case.key))) else "other"), name
    if row.outcome in ("exact", "vacuous", "wrong", "plan") and not refused(row, ONE_CALL):
        return "calculated", ""
    return "skipped", ""


def written(case: Case, name: str) -> bool:
    """Whether a name is word for word a run of the question."""
    return bool(name) and span_draft_name.written(name, case.question, RELEASES[case.release])


REQUESTS: dict[str, Naming] = {
    "remains": "remains",
    "facts": "facts",
    "records": "records",
    "days": "days",
    "ends": "ends",
    "words": "words",
    "own": "own",
}


def drafted_under(case: Case, model: Model, requests: tuple[Naming, ...], effort: str = "none") -> Naming:
    """The first of `requests` under which the draft of a question is saved; the last where none is."""
    r = RELEASES[case.release]
    for naming in requests:
        if model(span_draft_prompt.draft(case.question, r, effort, naming)) is not None:
            return naming
    return requests[-1]


# The configurations of the tables of a set: the route without a check, the rules of the one
# call, the one call with the repair turn, the chosen checks, the chosen checks with the turn.
LATEST: tuple[tuple[str, Checks, bool], ...] = (
    ("unguarded", Checks(), False),
    ("one call", ONE_CALL, False),
    ("one call + repair", ONE_CALL, True),
    ("chosen", CHOSEN, False),
    ("chosen + repair", CHOSEN, True),
)


def latest(names: list[str], requests: tuple[Naming, ...], effort: str = "none") -> dict:
    """Per set and configuration the counts of `tally`, every question read from the first of
    `requests` under which its draft is saved; with the rows behind them, by question."""
    saved = Saved()
    out: dict = dict(counts={}, rows={}, compared={})
    for name in names:
        first, mended = [], []
        for case in sets()[name]:
            naming = drafted_under(case, saved, requests, effort)
            first.append(measure(case, saved, effort, naming=naming))
            mended.append(measure(case, saved, effort, repair=True, naming=naming))
        planned = [row for row in (*first, *mended) if row.outcome in ("exact", "vacuous", "wrong", "plan")]
        out["compared"][name] = all(row.same is not None for row in planned if not refused(row, ONE_CALL))
        out["counts"][name] = {
            label: tally(mended if turn else first, checks) for label, checks, turn in LATEST
        }
        out["rows"][name] = [dict(a.__dict__, turned=b.__dict__) for a, b in zip(first, mended, strict=True)]
    return out


CONFIGS: dict[str, Checks] = {
    "unguarded": Checks(),
    **{f"cover:{rule}": Checks(cover=(rule,)) for rule in COVER_RULES},
    "cover:all": Checks(cover=COVER_RULES),
    "same": Checks(same=True),
    "second": Checks(second=True),
    "missing": Checks(missing=True),
    "one call": ONE_CALL,
    "chosen": CHOSEN,
    "chosen+second": Checks(cover=CHOSEN.cover, same=True, second=True),
}


def _call(model: Model, body: dict) -> None:
    try:
        model(body)
    except BudgetReached:
        raise
    except RuntimeError as error:
        print("failed:", str(error)[:200], file=sys.stderr)


def _live(mode: str, names: list[str], effort: str, naming: Naming) -> None:
    live = Live()
    if mode == "repair":
        # The route itself sends each repair turn it takes; a turn already saved is not sent.
        cases = [case for name in names for case in sets()[name]]
        print(f"repair: {len(cases)} questions, {live.saved.spent():.3f} euros spent so far")
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(lambda c: _turn(live, c, effort, naming), cases))
        print(f"spent {live.saved.spent():.3f} euros")
        return
    bodies: list[dict] = []
    for name in names:
        for case in sets()[name]:
            r = RELEASES[case.release]
            if mode == "draft":
                bodies.append(span_draft_prompt.draft(case.question, r, effort, naming))
                continue
            if mode == "second":
                bodies.append(span_draft_prompt.second(case.question, r, effort, naming))
                continue
            for turn in (False, True):
                found, _ = reading(case, live.saved, effort, turn, naming)
                if found.kind == "sql" and found.compiled is not None:
                    shown = span_draft_prompt.rendering(found.compiled, naming)
                    bodies.append(span_draft_prompt.same(case.question, r, shown, effort))
    todo = [b for b in bodies if live.saved(b) is None]
    print(f"{mode}: {len(bodies)} requests, {len(todo)} to send, {live.saved.spent():.3f} euros spent so far")
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda b: _call(live, b), todo))
    print(f"spent {live.saved.spent():.3f} euros")


def _turn(live: Live, case: Case, effort: str, naming: Naming) -> None:
    try:
        reading(case, live, effort, True, naming)
    except BudgetReached:
        raise
    except RuntimeError as error:
        print("failed:", str(error)[:200], file=sys.stderr)


def _table(names: list[str], effort: str, naming: Naming) -> None:
    saved = Saved()
    rows = {name: [measure(case, saved, effort, naming=naming) for case in sets()[name]] for name in names}
    mended = {
        name: [measure(case, saved, effort, repair=True, naming=naming) for case in sets()[name]]
        for name in names
    }
    for label, checks in CONFIGS.items():
        for turn, found in (("", rows), (" + repair", mended)):
            print(f"\n== {label}{turn}")
            total: dict[str, int] = {}
            for name in names:
                counts = tally(found[name], checks)
                for k, v in counts.items():
                    total[k] = total.get(k, 0) + v
                print(name.ljust(4), json.dumps(counts))
            print("All ", json.dumps(total))
    print("\n== missing, by word")
    for name in names:
        print(name.ljust(4), json.dumps(tally(rows[name], Checks(), by_word=True)))
    print("\n== rows")
    for name in names:
        for row in rows[name]:
            print(json.dumps(dict(set=name, **row.__dict__), default=list))
    print("\n== rows of the repair turn")
    for name in names:
        for row in mended[name]:
            if row.repaired:
                print(json.dumps(dict(set=name, **row.__dict__), default=list))
    times = [row.seconds for name in names for row in rows[name] if row.seconds]
    if times:
        print(f"\nmedian seconds per draft call: {statistics.median(times):.2f}")
    replies = list(saved.entries.values())
    tokens_in = sum(int((e["reply"].get("usage") or {}).get("prompt_tokens") or 0) for e in replies)
    tokens_out = sum(int((e["reply"].get("usage") or {}).get("completion_tokens") or 0) for e in replies)
    spent = sum(cost(e["reply"]) for e in replies)
    print(
        f"all saved replies: {len(replies)} calls, {tokens_in} input tokens, {tokens_out} output tokens, "
        f"{spent:.3f} euros"
    )


def _names(sets_named: list[str], effort: str, naming_of: Naming) -> None:
    saved = Saved()
    total: dict[str, dict[str, int]] = {}
    for name in sets_named:
        cases = sets()[name]
        first = [measure(case, saved, effort, naming=naming_of) for case in cases]
        mended = [measure(case, saved, effort, repair=True, naming=naming_of) for case in cases]
        line: dict[str, dict[str, int]] = {}
        for way in NAME_WAYS:
            counts = dict(absent=0, written=0, exact=0, other=0, calculated=0, skipped=0)
            for case, a, b in zip(cases, first, mended, strict=True):
                if case.kind != "absent":
                    continue
                verdict, given = naming(case, a, b, way, saved, naming_of)
                counts["absent"] += 1
                counts[verdict] += 1
                counts["written"] += written(case, given)
            line[way] = counts
            for k, v in counts.items():
                total.setdefault(way, {})[k] = total.setdefault(way, {}).get(k, 0) + v
        calc = tally(first, ONE_CALL)
        calc_mended = tally(mended, ONE_CALL)
        print(name.ljust(4), json.dumps(line), json.dumps(dict(one_call=calc, with_repair=calc_mended)))
        for case, a, b in zip(cases, first, mended, strict=True):
            if case.kind == "absent":
                print("   ", case.key, json.dumps([a.outcome, a.drafted, a.missing, b.missing, b.repaired]))
    print("All ", json.dumps(total))


def main(argv: list[str]) -> None:
    effort = "none"
    if "--effort" in argv:
        at = argv.index("--effort")
        effort = argv[at + 1]
        argv = argv[:at] + argv[at + 2 :]
    naming: Naming = "remains"
    if "--naming" in argv:
        at = argv.index("--naming")
        naming = REQUESTS.get(argv[at + 1], "remains")
        argv = argv[:at] + argv[at + 2 :]
    mode, names = argv[0], argv[1:] or list(sets())
    if mode == "latest":
        # The requests to read from, newest first, then the sets.
        requests: tuple[Naming, ...] = tuple(REQUESTS[n] for n in names[0].split(",") if n in REQUESTS)
        print(json.dumps(latest(names[1:] or list(sets()), requests, effort), default=list))
    elif mode == "table":
        _table(names, effort, naming)
    elif mode == "names":
        _names(names, effort, naming)
    else:
        _live(mode, names, effort, naming)


def path(checks: Checks, model: Model | None = None) -> Path:
    """A path on the saved replies with some checks, for the tests."""
    return Path(model or Saved(), checks, naming="periods")


def with_reference(case: Case, query: str) -> Case:
    return replace(case, reference=query)


if __name__ == "__main__":
    main(sys.argv[1:])
