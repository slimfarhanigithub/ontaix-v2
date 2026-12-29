"""The drafting route. For measurement only: nothing calls this module.

A model drafts the structure of a calculation as a typed plan over the release catalog; the
platform checks the plan against the catalog, compiles the statement itself and runs its checks
on the draft. The model writes no statement and no figure.

    reply                                        outcome
    a plan that checks, every check passes       the compiled statement ("sql")
    a plan that checks, a check refuses          refused ("blocked", attempted)
    a plan that does not check, or a reply       invalid: cannot answer. The platform never
    that is not exactly one of the three forms   repairs or guesses

    {"missing": name}                            the named missing fact ("gap"); with the
                                                 missing-fact filter, a name that cannot name a
                                                 fact is cannot answer
    {"cannot": reason}                           cannot answer ("blocked", not attempted)

With `repair`, a reply that is invalid, or whose plan a coverage rule refuses, goes back to the
model once with what the platform found, and the model replies again. That reply is read and
checked exactly as strictly as a first one, and there is no second turn.

Under the requests "spans", the default, "safe", "near", "groups", "remains" and "facts", the name
of a missing fact is the business fact as the reply names it, trimmed of its qualifiers
(`span_draft_name.fact`). Under the earlier requests it is taken as words of the question
(`span_draft_name.phrase`): the platform finds the run of the question the name stands for and
trims its qualifiers. A name with
no such run stays as drafted: the request asks for plain words where the question has none for
the fact (today's date behind "the last 30 days"), and a repair turn on such a name brings back
the words of the condition instead of the fact. A name never goes back to the model, so a named
missing fact never becomes a calculation.

The checks, each off unless chosen (`Checks`):

    cover      rules of `span_draft_cover` that refuse a plan, and the rule `nothing`: run on
               tables without any row, the statement gives the same figure when every "if" is
               undefined where its condition is undefined, so no undefined comparison stands in
               for the default
    same       a second model call that sees only the question, what holds for the data of the
               release and the plain rendering of the plan, and says whether they mean the same
    recheck    with same: where the comparison names a difference, the plan passes every other
               check and the position has a call left, the same conversation goes on with one turn
               that asks to read the calculation once more on that point. Only "the same" on that
               turn admits the plan: a verdict on the rendering of exactly this statement. A plan
               drafted again is never admitted without a comparison of its own
    second     a second draft under another prompt; both must check and give the same figure on
               every generated population of `span_draft_rows`
    missing    `span_evidence_missing` on the phrase a reply names as the missing fact

A position has at most `MAX_CALLS` model calls: the draft, the repair turn where one is taken, the
comparison, the second draft where chosen, and the second look only with a call that is left.

Under the requests "spans", the default, "safe", "near" and "groups", a path that runs the rules
of the platform also runs the rule `groups` of `span_draft_cover`: an order or a largest or
smallest value over groups is admitted only where the question says which groups take part, and
the plan takes those. A plan refused because the question says neither goes back to nobody: no
plan answers that question.
The draft, the second draft, the repair turn and the comparison of "groups" are those of
"remains", so every saved reply of "remains" replays under it; "near" is "groups" but for the draft
of a question that relates a row to another a number of days before or after it, which also
describes the day window of "exists". "safe" is "near" word for word; under it the path also runs
the rule `negative` (no rounding of a value that can be below 0 where the question does not say
how such a value is rounded), and a plan that averages or counts across groups whose groups depend
on the reading (`Features.spread`) has no second look: its first refusal stands. "spans" is "safe"
but for the draft of a question that speaks of months or of pairs, which also describes the months
between two days and the last day of a month, or the pairs of rows of a step; under it the path
also runs the rule `months`.

`Path(model, checks, repair=...)` holds the model call that the checks and the repair turn use,
so a harness injects a live call or the saved replies. `ONE_CALL` is the route with the one
model call of a question: the draft, and the checks the platform computes itself. `CHOSEN` adds
the comparison call and its second look. The module's own `request`, `decide`, `program`, `kind`
and `audit` run on the saved replies with the chosen checks and the repair turn; a check whose
reply is not saved refuses, and a repair whose reply is not saved leaves the reply invalid.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import (
    span_algebra_route,
    span_draft_cover,
    span_draft_name,
    span_draft_prompt,
    span_draft_rows,
    span_evidence_missing,
)
from trial.candidate_adapter import Decision
from trial.postgres_load import _sha
from trial.span_draft_catalog import Catalog, catalog
from trial.span_draft_model import Model, Saved, text
from trial.span_draft_plan import Compiled, PlanError, compile_plan
from trial.span_draft_prompt import Naming

MAX_MISSING = 120
# The model calls of one position: the draft, the repair turn, the comparison and the second
# look share them, in that order.
MAX_CALLS = 3


@dataclass(frozen=True)
class Checks:
    cover: tuple[str, ...] = ()
    same: bool = False
    second: bool = False
    missing: bool = False
    recheck: bool = False  # with same: the second look at a difference, where a call is left


@dataclass(frozen=True)
class Outcome:
    """What the route makes of one reply."""

    kind: str  # sql, gap, cannot, invalid, refused, incomplete
    digest: str
    plan: dict | None = None
    compiled: Compiled | None = None
    missing: str = ""
    reasons: tuple[str, ...] = field(default=())
    drafted: str = ""  # a missing fact as the reply names it, before it is taken as words of the question
    turned: bool = False  # the reply read is the reply to the repair turn


# The checks the platform computes itself, with no model call: no state, place or region in the
# plan that the question does not name; no written day that the question does not give; no
# signed answer to a difference stated without a direction; no end day of a number of days
# counted without the question's word for it; no smallest value over places that leaves out one
# with nothing; no entity counted once per place; no value of a parent record summed or averaged
# over its detail rows; no count of a step that keeps one row; no undefined comparison that
# decides the answer on no rows.
ONE_CALL = Checks(
    cover=("invented", "dated", "direction", "ends", "left_out", "pairs", "repeated", "one_row", "nothing")
)
# The checks a path runs unless told otherwise: those, the comparison of the question with the
# rendering of the plan by a second call, and the second look at a difference it names where the
# position has a call left. The missing-fact filter stays off: it accepts only phrases written in
# the question, and a drafted fact is worded freely.
CHOSEN = Checks(cover=ONE_CALL.cover, same=True, recheck=True)
# The requests under which the platform adds the rule `groups` to the rules a path runs, where
# it runs any.
GROUPED: tuple[Naming, ...] = ("algebra", "periods", "looks", "spans", "safe", "near", "groups")
# The requests under which the platform also adds the rule `negative` and takes no second look at
# a plan that averages or counts across groups whose groups depend on the reading.
SAFE: tuple[Naming, ...] = ("algebra", "periods", "looks", "spans", "safe")
# The requests under which the platform also adds the rule `months`.
SPANS: tuple[Naming, ...] = ("algebra", "periods", "looks", "spans")
# The requests whose second look asks for the words of the calculation that differ, and admits a
# plan whose only difference is a convention of the plan language the question does not address;
# under them the platform also adds the rule `backward`.
LOOKS: tuple[Naming, ...] = ("algebra", "periods", "looks")
# The requests under which the platform also adds the rules `shifted` and `years`.
PERIODS: tuple[Naming, ...] = ("algebra", "periods")
# The requests whose plans are plans of the algebra (`span_algebra`), compiled by its Trino target.
ALGEBRA: tuple[Naming, ...] = ("algebra",)


class Path:
    """The five calls of a path, with the model call its checks use."""

    def __init__(
        self,
        model: Model,
        checks: Checks = CHOSEN,
        effort: str = "none",
        repair: bool = False,
        naming: Naming = "periods",
    ):
        self.model = model
        self.checks = checks
        self.effort = effort
        self.repair = repair
        self.naming: Naming = naming
        self.compiler = span_algebra_route.compile_algebra if naming in ALGEBRA else compile_plan
        # The rules of the platform this path runs: those of the checks, and under the request
        # "groups" also the rule on which groups take part in a pick.
        grouped = naming in GROUPED and bool(checks.cover) and "groups" not in checks.cover
        self.cover: tuple[str, ...] = (*checks.cover, "groups") if grouped else checks.cover
        if naming in SAFE and checks.cover and "negative" not in self.cover:
            self.cover = (*self.cover, "negative", "spread")
        if naming in SPANS and checks.cover and "months" not in self.cover:
            self.cover = (*self.cover, "months")
        if naming in LOOKS and checks.cover and "backward" not in self.cover:
            self.cover = (*self.cover, "backward")
        if naming in PERIODS and checks.cover and "shifted" not in self.cover:
            self.cover = (*self.cover, "shifted", "years")

    def kind(self, question: str, release: Release) -> str | None:
        """Always 'draft': what a question becomes is known only from the reply."""
        _checked(release)
        return "draft"

    def request(self, question: str, release: Release) -> dict:
        """The one request of a question: the draft."""
        return span_draft_prompt.draft(question, _checked(release), self.effort, self.naming)

    def decide(self, question: str, response: object, release: Release) -> Decision:
        found = self.outcome(question, response, release)
        if found.kind == "sql" and found.compiled is not None:
            proposed = json.dumps(found.plan, ensure_ascii=True, sort_keys=True)
            return Decision("sql", True, found.digest, sql=found.compiled.sql, proposed=proposed)
        if found.kind == "gap":
            return Decision("gap", False, found.digest, missing=(found.missing,))
        if found.kind == "cannot":
            return Decision("blocked", False, found.digest)
        if found.kind == "refused":
            return Decision("blocked", True, found.digest)
        if found.kind == "incomplete":
            return Decision("incomplete", False, found.digest)
        return Decision("invalid", True, found.digest)

    def program(self, question: str, response: object, release: Release) -> dict | None:
        """For review: the typed plan behind an admitted reply, its rendering and its statement."""
        found = self.outcome(question, response, release)
        if found.kind != "sql" or found.compiled is None:
            return None
        return dict(
            mode="draft",
            typed=found.plan,
            roles=dict(source="draft", checks=_names(self.checks, self.cover)),
            explanation=found.compiled.text,
            sql=found.compiled.sql,
        )

    def audit(self, question: str, release: Release) -> dict:
        """The route, its checks, and what the saved reply of the question's request gives."""
        r = _checked(release)
        out: dict = dict(route="draft", checks=_names(self.checks, self.cover))
        reply = self.model(self.request(question, r))
        if reply is None:
            return dict(out, reply="none")
        found = self.outcome(question, reply, r)
        return dict(out, reply=found.kind, reasons=list(found.reasons), missing=found.missing)

    def outcome(self, question: str, response: object, release: Release) -> Outcome:
        """The outcome of one reply. Never raises for a reply of any shape."""
        r = _checked(release)
        raw = text(response) if isinstance(response, dict) and _complete(response) else None
        if raw is None:
            wire = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
            return Outcome("incomplete", _sha(wire))
        found = self.reading(question, raw, r)
        digest = found.digest
        if found.kind == "gap":
            if self.checks.missing and not span_evidence_missing.offered(question, r, (found.missing,)):
                why = span_evidence_missing.refused(found.missing, question, r)
                return Outcome("cannot", digest, reasons=(f"missing: {found.missing} ({why})",))
            return Outcome("gap", digest, missing=found.missing, drafted=found.drafted, turned=found.turned)
        if found.kind != "sql" or found.compiled is None:
            return Outcome(found.kind, digest, reasons=found.reasons)
        reasons = self.refusals(question, r, found.compiled, found.turned)
        kind = "refused" if reasons else "sql"
        return Outcome(kind, digest, found.plan, found.compiled, reasons=reasons)

    def reading(self, question: str, raw: str, r: Release) -> Outcome:
        """A reply text read with the repair turn where it is chosen, and a missing fact taken as
        words of the question. The digest of the outcome is the text that was read last."""
        found = replace(read(raw, r, compiler=self.compiler), digest=_sha(raw))
        reason = unusable(found, question, r, self.cover) if self.repair else ""
        if reason:
            second = self._again(question, r, raw, reason)
            if second is not None:
                found = replace(read(second, r, compiler=self.compiler), digest=_sha(second), turned=True)
        if found.kind != "gap":
            return found
        taken = (
            span_draft_name.fact
            if self.naming
            in ("algebra", "periods", "looks", "spans", "safe", "near", "groups", "remains", "facts")
            else span_draft_name.phrase
        )
        named = taken(found.missing, question, r)
        return replace(found, missing=named or found.missing, drafted=found.missing)

    def _again(self, question: str, r: Release, raw: str, reason: str) -> str | None:
        """The text of the reply to the repair turn, or None."""
        body = span_draft_prompt.repair(question, r, raw, reason, self.effort, self.naming)
        again = self.model(body)
        return text(again) if isinstance(again, dict) and _complete(again) else None

    def refusals(
        self, question: str, r: Release, compiled: Compiled, turned: bool = False
    ) -> tuple[str, ...]:
        """Why the chosen checks refuse a compiled plan; () where none does. `turned` says that
        the plan is that of the reply to the repair turn, which took one call of the position."""
        out = list(covered(question, r, compiled, self.cover))
        if self.checks.same:
            shown = span_draft_prompt.rendering(compiled, self.naming)
            compared = span_draft_prompt.same(question, r, shown, self.effort, self.naming)
            reply = self.model(compared)
            verdict = same(reply)
            if verdict is None:
                out.append("same: no verdict")
            elif verdict:
                out.append("same: " + verdict)
                used = 2 + turned + self.checks.second
                # A plan that averages or counts across groups whose groups depend on the reading
                # keeps its refusal: the difference may be just that.
                spread = self.naming in SAFE and bool(compiled.features.spread)
                if len(out) == 1 and self.checks.recheck and used < MAX_CALLS and not spread:
                    # The second look at the difference: only "the same" on exactly this
                    # rendering admits the plan.
                    looks = self.naming in LOOKS
                    ask = span_draft_prompt.recheck_clause if looks else span_draft_prompt.recheck
                    second = self.model(ask(compared, text(reply) or ""))
                    again = same(second)
                    if again == "":
                        out.clear()
                    elif again and looks and span_draft_cover.convention(_clause(second), shown, question):
                        # The words that differ are a convention of the plan language that the
                        # question does not address: no difference.
                        out.clear()
                    elif again:
                        out.append("same again: " + again)
        if self.checks.second:
            reply = self.model(span_draft_prompt.second(question, r, self.effort, self.naming))
            raw = text(reply) if reply is not None and _complete(reply) else None
            other = read(raw, r, conditions=True, compiler=self.compiler) if raw is not None else None
            if other is None or other.kind != "sql" or other.compiled is None:
                out.append("second: no plan")
            elif not span_draft_rows.agree(
                question,
                r,
                (compiled.sql, compiled.features),
                (other.compiled.sql, other.compiled.features),
            ):
                out.append("second: another figure")
        return tuple(out)


def read(
    raw: str,
    release: Release,
    conditions: bool = False,
    compiler: Callable[[object, Catalog], Compiled] = compile_plan,
) -> Outcome:
    """A reply text read strictly: exactly one of the three forms, and a plan that checks against
    the catalog. `conditions` admits the list of conditions the second prompt asks for; `compiler`
    checks and compiles the plan, the route's own or that of the algebra."""
    try:
        obj = json.loads(raw, object_pairs_hook=_once)
    except (ValueError, RecursionError):
        return Outcome("invalid", "", reasons=("not JSON, or a key written twice",))
    if not isinstance(obj, dict):
        return Outcome("invalid", "", reasons=("not an object",))
    keys = set(obj)
    if conditions and "conditions" in keys and "plan" in keys:
        listed = obj["conditions"]
        if not isinstance(listed, list) or not all(isinstance(x, str) for x in listed):
            return Outcome("invalid", "", reasons=("conditions are a list of texts",))
        keys.discard("conditions")
    if keys == {"missing"}:
        name = obj["missing"]
        if not isinstance(name, str) or not name.strip() or len(name) > MAX_MISSING:
            return Outcome("invalid", "", reasons=("a missing fact is a short text",))
        return Outcome("gap", "", missing=" ".join(name.split()))
    if keys == {"cannot"}:
        if not isinstance(obj["cannot"], str):
            return Outcome("invalid", "", reasons=("cannot gives a text",))
        return Outcome("cannot", "", reasons=(obj["cannot"][:300],))
    if keys != {"plan"}:
        named = ", ".join(sorted(str(k)[:20] for k in obj)[:6]) or "none"
        return Outcome(
            "invalid",
            "",
            reasons=(
                'not one of the three forms: the object holds exactly one key, "plan", "missing" or '
                f'"cannot", and "steps", "answer" and "empty" stand inside "plan" (found: {named})',
            ),
        )
    try:
        compiled = compiler(obj["plan"], catalog(release))
    except span_algebra_route.TargetRefused as error:
        return Outcome("cannot", "", reasons=(str(error),))
    except PlanError as error:
        return Outcome(
            "invalid", "", plan=obj["plan"] if isinstance(obj["plan"], dict) else None, reasons=(str(error),)
        )
    return Outcome("sql", "", obj["plan"], compiled)


def covered(question: str, r: Release, compiled: Compiled, cover: tuple[str, ...]) -> tuple[str, ...]:
    """Why the chosen coverage rules refuse a compiled plan; () where none does."""
    if not cover:
        return ()
    rules = tuple(rule + ":" for rule in (*cover, "lexer"))
    return tuple(w for w in findings(question, r, compiled) if w.startswith(rules))


def findings(question: str, r: Release, compiled: Compiled) -> tuple[str, ...]:
    """What every rule the platform computes finds in a compiled plan, each as "rule: detail"."""
    out = list(span_draft_cover.uncovered(question, r, compiled.features))
    figure = span_draft_rows.on_nothing(compiled.sql, r)
    strict = span_draft_rows.on_nothing(compiled.strict, r)
    if figure is None or strict is None:
        out.append("nothing: the statement does not run on tables without rows")
    elif figure != strict:
        out.append(
            f'nothing: with no row at all an "if" whose condition is undefined decides the answer '
            f'({figure}, and {strict} without it); test the value with ["null", x] or let the answer '
            'be undefined so that "empty" is reported'
        )
    return tuple(out)


def unusable(found: Outcome, question: str, r: Release, cover: tuple[str, ...]) -> str:
    """What the platform found in a reply it cannot use, as the repair turn states it: why the
    reply is invalid, or why a coverage rule refuses its plan. "" for a reply it can use."""
    if found.kind == "invalid":
        return "; ".join(found.reasons) or "the reply is not one JSON object of the three forms"
    if found.kind == "sql" and found.compiled is not None:
        reasons = covered(question, r, found.compiled, cover)
        if any(
            w.startswith(("groups:", "negative:", "spread:", "months:", "shifted:"))
            and span_draft_cover.UNSAID in w
            for w in reasons
        ):
            # No plan answers a question that does not say which groups take part in a pick: the
            # reply is refused as it stands and does not go back.
            return ""
        return "; ".join(reasons)
    return ""


def same(reply: dict | None) -> str | None:
    """The verdict of a comparison reply: "" for the same meaning, the difference where it names
    one, None where the reply is no verdict."""
    raw = text(reply) if reply is not None and _complete(reply) else None
    if raw is None:
        return None
    try:
        obj = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get("same"), bool):
        return None
    if obj["same"]:
        return "" if set(obj) == {"same"} else None
    difference = obj.get("difference")
    return difference[:300] if isinstance(difference, str) and difference.strip() else "not the same"


# The route of the trial drafts under the request "algebra"; a path built without a request drafts
# under "periods", the last request of the route's own plan language.
_SAVED = Path(Saved(), repair=True, naming="algebra")


def kind(question: str, release: Release) -> str | None:
    return _SAVED.kind(question, release)


def request(question: str, release: Release) -> dict:
    return _SAVED.request(question, release)


def decide(question: str, response: object, release: Release) -> Decision:
    return _SAVED.decide(question, response, release)


def program(question: str, response: object, release: Release) -> dict | None:
    return _SAVED.program(question, response, release)


def audit(question: str, release: Release) -> dict:
    return _SAVED.audit(question, release)


def _clause(reply: dict | None) -> str:
    """The words of the calculation a second look names as differing, "" where it names none."""
    raw = text(reply) if reply is not None and _complete(reply) else None
    try:
        obj = json.loads(raw) if raw else None
    except (ValueError, RecursionError):
        return ""
    clause = obj.get("clause") if isinstance(obj, dict) else None
    return clause[:300] if isinstance(clause, str) else ""


def _once(pairs: list[tuple[str, object]]) -> dict:
    """An object of a reply; a key written twice is no reading."""
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("A key is written twice")
    return out


def _complete(response: dict) -> bool:
    """One finished choice with a text."""
    choices = response.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return False
    return choices[0].get("finish_reason") == "stop"


def _names(checks: Checks, cover: tuple[str, ...]) -> list[str]:
    out = [f"cover:{rule}" for rule in cover]
    out += [
        name
        for name, on in (("same", checks.same), ("second", checks.second), ("missing", checks.missing))
        if on
    ]
    return out
