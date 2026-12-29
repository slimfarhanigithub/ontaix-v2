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

from ontaix_engine.analytics.scoped_draft import Release
from trial import compose_review, span_chart, span_gaps, span_normal, span_parse, span_reader, stage_path
from trial.relation_path import _ERRORS
from trial.span_canon import Canon, canonical
from trial.span_frame import MAX_TEXTS, Frame, programs, restated
from trial.span_guard import daily, violations
from trial.suggestion_catalog import compact
from trial.synth_check import Rejected, precheck, verify
from trial.synth_ground import Grounded, ground

# Re-exported: the frame's program enumeration and its once-per-parent restatement live with the
# frame, so the scope module can derive checked reference plans without importing composition.
__all__ = ["MAX_CHECKED", "MAX_SHOWN", "MAX_TEXTS", "Composed", "compose", "programs", "restated"]

MAX_CHECKED = 12
MAX_SHOWN = 6


@dataclass(frozen=True)
class Composed:
    """How far one question got: the first stage that stopped it, or "composed" with its options."""

    stage: str
    canon: Canon | None = None
    grounded: Grounded | None = None
    frame: Frame | None = None
    candidates: tuple[tuple[str, str], ...] = ()
    options: dict[str, dict] = field(default_factory=dict)
    reason: str = ""  # machine-readable: why nothing (or not one bounded set) was composed


def _ground_reason(question: str, r: Release) -> str:
    """Why grounding stopped: an unreleased field, a calendar window, unread words, or another refusal."""
    try:
        tokens = stage_path._tokens(question, r)
    except _ERRORS:
        return "ground-unlinkable"
    if "@opened" in tokens:
        return "unsupported-field:parent-day"
    if "@note" in tokens:
        return "unsupported-field:note"
    if set(tokens) & stage_path._PERIODS:
        return "calendar-window"
    if span_gaps.missing(question, r):
        return "unread-words"
    return "ground-refused"


def _verdict_reason(verdicts: dict[str, str]) -> str:
    """The most frequent named rejection among candidates, as "verify:<stage>"."""
    stages = [v.removeprefix("rejected at ").split(" ")[0] for v in verdicts.values() if v != "admitted"]
    if not stages:
        return "no-candidate"
    return "verify:" + max(sorted(set(stages)), key=stages.count)


def compose(question: str, r: Release) -> Composed:
    """The verified calculations one question's frame allows. Deterministic; no model, no data.

    Where the typed chart reads the question (span_chart: the earlier readers do not), the
    reading below runs on the chart's restatement, and its options are cross-checked with the
    chart's own programs (`_charted`). A question no reader can read composes nothing; it never
    raises.
    """
    try:
        found = _compose(question, r)
        chart = _chart(question, r)
        if chart is None:
            return found
        return _charted(question, r, found, chart)
    except _ERRORS:
        return Composed("unreadable", reason="unreadable")


def _chart(question: str, r: Release) -> span_chart.Chart | None:
    try:
        norm = span_normal.normalize(question, r)
    except _ERRORS:
        return None
    if not norm.chart:
        return None
    return span_chart.read(question, r)


def _charted(question: str, r: Release, found: Composed, chart: span_chart.Chart) -> Composed:
    """The chart's own programs, verified and guarded, agreeing with the reader's options.

    Each program goes through the unchanged opt-in chain (verify: syntax, meanings, unit,
    wording, lower, compile, consistency, output, screen, obligation, admission of the question
    itself), then its plan must state exactly the chart's typed obligations (span_chart.met),
    then every guard. When the span reader also composes from the restatement, only plans both
    produce are offered; when they disagree nothing is offered.
    """
    try:
        # The same grounding the shared reading gives the restatement.
        g = ground(canonical(chart.text).question, r, windows=True, opened=True)
    except _ERRORS:
        return Composed("chart", found.canon, reason="chart:ground")
    verdicts: dict[str, str] = {}
    own: dict[str, dict] = {}
    for text in chart.programs:
        try:
            selected = verify(question, r, g, text, windows=True, wording=chart.text)
        except Rejected as exc:
            verdicts[text] = "rejected at " + exc.stage
            continue
        if not span_chart.met(chart, selected["typed"], r):
            verdicts[text] = "rejected at chart-obligations"
            continue
        broken = violations(question, r, selected["typed"])
        if broken:
            verdicts[text] = "rejected at guard " + ",".join(broken)
            continue
        verdicts[text] = "admitted"
        own.setdefault(compact(selected["typed"]), selected)
    candidates = (*found.candidates, *((x, verdicts[x]) for x in chart.programs))
    if not own:
        reason = "chart:" + _verdict_reason(verdicts).removeprefix("verify:")
        return Composed("chart", found.canon, g, found.frame, candidates, reason=reason)
    if found.options:
        theirs = {compact(v["typed"]) for v in found.options.values()}
        if not theirs & set(own):
            return Composed("chart", found.canon, g, found.frame, candidates, reason="chart:disagree")
        own = {k: v for k, v in own.items() if k in theirs}
    options = {compose_review._identity(question, r, s["typed"]): s for s in own.values()}
    if len(options) != len(own) or len(options) > MAX_SHOWN:
        return Composed("chart", found.canon, g, found.frame, candidates, reason="chart:options")
    return Composed("composed", found.canon, g, found.frame, candidates, options)


def _compose(question: str, r: Release) -> Composed:
    try:
        canonical(question)
    except _ERRORS as exc:
        kind = "unordered" if "difference" in str(exc) else "partial"
        return Composed("canonical", reason="canonical:" + kind)
    # The one shared reading: canonical text, opt-in grounding with day windows, and the frame,
    # read from the proven lexical normal form (span_normal); identity and admission stay the
    # question's own.
    said = span_normal.wording(question, r)
    found_reading = span_reader.reading(question, r)
    canon, g, frame = found_reading.canon, found_reading.grounded, found_reading.frame
    if g is None:
        return Composed("ground", canon, reason=_ground_reason(question, r))
    if frame is None:
        # The bounded phrase parser reads a qualified question the frame stops on generically
        # (or by a calendar-day grouping): the same readings the guard proves plans against.
        try:
            per_day = daily(stage_path._tokens(said, r)) or g.daily
        except _ERRORS:
            per_day = g.daily
        parsed = span_parse.parse(found_reading, r, per_day)
        if not parsed.texts or parsed.grounded is None:
            stopped = found_reading.reason or "unexplained-token"
            if stopped.startswith("unsupported-field:"):
                # A released field the frame reads but cannot lower here keeps its own reason.
                return Composed("frame", canon, g, reason=stopped)
            return Composed("frame", canon, g, reason="frame:" + stopped)
        texts = list(parsed.texts)
        g = parsed.grounded
    else:
        g = restated(g, frame)
        try:
            texts = programs(frame)
        except _ERRORS:
            return Composed("programs", canon, g, frame, reason="programs:too-many-alternatives")
    verdicts: dict[str, str] = {}
    passing: list[str] = []
    for text in texts:
        try:
            precheck(g, text, windows=True)
        except Rejected as exc:
            verdicts[text] = "rejected at " + exc.stage
            continue
        passing.append(text)
    if len(passing) > MAX_CHECKED:
        listed = tuple((x, verdicts.get(x, "checked")) for x in texts)
        return Composed("bounds", canon, g, frame, listed, reason="bounds:too-many-checked")
    found: dict[str, dict] = {}
    for text in passing:
        try:
            selected = verify(question, r, g, text, windows=True, wording=said)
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
    if not found:
        return Composed("options", canon, g, frame, candidates, reason=_verdict_reason(verdicts))
    if len(found) > MAX_SHOWN:
        return Composed("options", canon, g, frame, candidates, reason="options:too-many-readings")
    options = {compose_review._identity(question, r, s["typed"]): s for s in found.values()}
    if len(options) != len(found):
        return Composed("options", canon, g, frame, candidates, reason="options:identity-collision")
    return Composed("composed", canon, g, frame, candidates, options)
