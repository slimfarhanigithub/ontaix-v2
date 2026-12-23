"""Compose a bounded set of verified calculations from one typed clause frame.

The frame (span_frame) fixes every role: which values and numbers each test,
measure or shared modifier binds, which operand is subtracted from which, and
where the wording leaves two readings. This module only takes the product of
those alternatives, renders each as a synth_program text, and gives every text
to the unchanged synth_check chain: syntax, meanings, unit, wording, lower,
compile, consistency, output, screen, obligation and admission, then to the
span guards (span_guard). Nothing is repaired; a text that fails any check is
dropped with its named verdict.

Bounds: at most MAX_TEXTS texts, at most MAX_CHECKED past the pure checks,
and 1 to MAX_SHOWN distinct admitted plans; otherwise nothing is offered.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.scoped_draft import Release
from trial import compose_review
from trial.relation_path import _ERRORS
from trial.span_canon import Canon, canonical
from trial.span_frame import Frame, read
from trial.span_guard import violations
from trial.suggestion_catalog import compact
from trial.synth_build import _measure, conj
from trial.synth_check import Rejected, precheck, verify
from trial.synth_ground import Grounded, ground

MAX_TEXTS = 64
MAX_CHECKED = 12
MAX_SHOWN = 6


def _report(frame: Frame, modes: tuple[str, ...]) -> str:
    unit = frame.unit
    if frame.report == "groups":
        return "groups"
    if frame.report == "budget":
        return "budget"
    focus = conj(list(frame.left))
    if frame.report == "peak":
        m = _measure(unit, focus)
        require(bool(m))
        return f"{frame.peak}({m})"
    if frame.report == "measure":
        m = _measure(unit, focus)
        require(bool(m))
        return m
    require(frame.report == "difference" and len(modes) == len(frame.shared))
    both = [s.part for s, mode in zip(frame.shared, modes, strict=True) if mode == "both"]
    a = _measure(unit, conj([*frame.left, *both]))
    b = _measure(unit, conj([*frame.right, *(s.part for s in frame.shared)]))
    require(bool(a) and bool(b))
    return f"{b}-{a}" if frame.reverse else f"{a}-{b}"


def programs(frame: Frame) -> list[str]:
    """Every program text the frame allows, in a fixed order. Raises above MAX_TEXTS."""
    out: list[str] = []
    tests = [x.options for x in frame.tests]
    shared = [s.modes for s in frame.shared]
    for combo in product(*tests):
        for modes in product(*shared):
            stages = [f"keep {conj(list(frame.keeps))}"] if frame.keeps else []
            if frame.grouped:
                stages.append("group entity")
                if combo:
                    stages.append("qualify " + " and ".join(combo))
            stages.append("report " + _report(frame, modes))
            text = "; ".join(stages)
            if text not in out:
                out.append(text)
                require(len(out) <= MAX_TEXTS)
    return out


@dataclass(frozen=True)
class Composed:
    """How far one question got: the first stage that stopped it, or "composed" with its options."""

    stage: str
    canon: Canon | None = None
    grounded: Grounded | None = None
    frame: Frame | None = None
    candidates: tuple[tuple[str, str], ...] = ()
    options: dict[str, dict] = field(default_factory=dict)


def compose(question: str, r: Release) -> Composed:
    """The verified calculations one question's frame allows. Deterministic; no model, no data."""
    try:
        canon = canonical(question)
    except _ERRORS:
        return Composed("canonical")
    try:
        g = ground(canon.question, r)
    except _ERRORS:
        return Composed("ground", canon)
    try:
        frame = read(g, canon)
    except _ERRORS:
        return Composed("frame", canon, g)
    try:
        texts = programs(frame)
    except _ERRORS:
        return Composed("programs", canon, g, frame)
    verdicts: dict[str, str] = {}
    passing: list[str] = []
    for text in texts:
        try:
            precheck(g, text)
        except Rejected as exc:
            verdicts[text] = "rejected at " + exc.stage
            continue
        passing.append(text)
    if len(passing) > MAX_CHECKED:
        return Composed("bounds", canon, g, frame, tuple((x, verdicts.get(x, "checked")) for x in texts))
    found: dict[str, dict] = {}
    for text in passing:
        try:
            selected = verify(question, r, g, text)
        except Rejected as exc:
            verdicts[text] = "rejected at " + exc.stage
            continue
        broken = violations(question, r, selected["typed"])
        if broken:
            verdicts[text] = "rejected at guard " + ",".join(broken)
            continue
        verdicts[text] = "admitted"
        found.setdefault(compact(selected["typed"]), selected)
    candidates = tuple((x, verdicts[x]) for x in texts)
    if not 1 <= len(found) <= MAX_SHOWN:
        return Composed("options", canon, g, frame, candidates)
    options = {compose_review._identity(question, r, s["typed"]): s for s in found.values()}
    if len(options) != len(found):
        return Composed("options", canon, g, frame, candidates)
    return Composed("composed", canon, g, frame, candidates, options)
