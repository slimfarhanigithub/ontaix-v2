"""The requests of the drafting route. Every word that names data comes from the release catalog;
the rest describes the plan language and the reply.

    draft     the catalog and the question; the reply is one JSON object: a plan, a named missing
              fact, or cannot answer
    second    the same task under a prompt built another way: the question first, the conditions
              listed before the plan
    same      the question, what holds for the data of the release whatever the question, and
              the plain rendering of a compiled plan; the reply says whether question and plan
              mean the same and what differs
"""

from __future__ import annotations

from ontaix_engine.analytics.scoped_draft import Release
from trial.span_draft_catalog import catalog, facts, text
from trial.span_draft_model import DEPLOYMENT

MAX_QUESTION = 4000
DRAFT_TOKENS = 1600
SAME_TOKENS = 400

_REPLY = (
    "Reply with exactly one JSON object, one of:\n"
    '{"plan": {"steps": [STEP, ...], "answer": EXPR, "empty": N}}\n'
    '{"missing": "the fact the question needs and the catalog does not hold, as a short noun '
    'phrase"}\n'
    '{"cannot": "why no plan of this language answers the question"}\n'
    "\n"
    'Reply "missing" when the question depends on something the catalog does not record: a person, '
    "a time of day, a reason, a measure, a category, a place, region or state that is not listed. "
    'Never stand in another column for such a fact and never drop the condition. Reply "cannot" '
    "when the data is there and this language cannot state the calculation, or the question is not "
    "one calculation with one whole-number answer."
)

_LANGUAGE = (
    "THE PLAN LANGUAGE\n"
    "\n"
    "Sources: rows, parents, places, regions as the catalog lists them, and every earlier step by "
    "its name. The listed places and regions are the approved ones and the only ones that exist: "
    '"the approved", "our" or "all" places mean exactly the list, so do not test for the whole '
    "list and do not ask which are approved.\n"
    "\n"
    'STEP is {"name": NAME, "from": SOURCE, "do": [OPERATION, ...]}. The operations run in the '
    "order you write them, each on the rows the one before left; use any of them as often as you "
    "need:\n"
    '- {"filter": COND} keeps the rows for which COND is true.\n'
    '- {"group": [columns], "agg": {name: AGG}} makes one row per combination that occurs among '
    "the rows; [] gives exactly one row. Afterwards the columns are the group columns and the "
    "aggregates only.\n"
    '- {"calc": {name: EXPR}} adds columns; a later entry may use an earlier one.\n'
    '- {"window": {name: {"fn": F, "of": EXPR, "per": [columns], "order": ORDER}}} adds columns '
    'from other rows. F is lag or lead (with "of" and "order"), row_number, rank or dense_rank '
    '(with "order", never "of"), or sum, min, max (with "of") and count (no "of") over all rows of '
    'the same "per"; with an "order" these four run from the first row up to the current one. '
    '"per" restarts the window for every combination of its columns (per station, per batch); '
    "leave it out for one window over all rows.\n"
    '- {"join": {"step": S, "on": [columns]}} adds the other columns of the earlier step S, whose '
    "last group columns are exactly these; they are undefined where S has no such row.\n"
    '- {"top": {"order": ORDER, "n": 1, "skip": 0}} keeps the rows skip+1 to skip+n in that order.\n'
    'ORDER is [[column, "asc" or "desc"], ...] over column names only. An order that picks a row '
    "(top, first, last, lag, lead, row_number) must end with the columns that identify a row: the "
    "identifier of rows, the group columns of a grouped step, the place, the region, the parent "
    "identifier. Break ties as the question states.\n"
    "\n"
    'AGG: ["count"]; ["count", COND]; ["sum", EXPR] or ["sum", EXPR, COND] (0 on nothing); ["min", '
    'EXPR], ["max", EXPR], ["avg", EXPR], each also with a COND (undefined on nothing); '
    '["distinct", EXPR] or with a COND (the number of different values); ["first", EXPR, ORDER] '
    'and ["last", EXPR, ORDER], each also with a COND.\n'
    "\n"
    "EXPR: a whole number; a column name; a listed value in quotes where it is compared with its "
    'column (a state by its listed name); a day "YYYY-MM-DD"; ["add", a, b]; ["sub", a, b]; '
    '["mul", a, b] (add and sub also move a day by a whole number of days); ["div", a, b, MODE]; '
    '["percent", a, b, MODE] (100 * a / b); ["round", x, MODE]; ["days", d1, d2] (whole days from '
    'd1 to d2); ["weekday", d] (1 Monday to 7 Sunday); ["year", d]; ["month", d]; ["daynum", d] (a '
    'day as a running number); ["abs", x]; ["least", a, b]; ["greatest", a, b]; ["if", COND, a, '
    'b]; ["coalesce", a, b]; ["from", SOURCE, AGG] (one value over a whole source or earlier step, '
    'usable anywhere); ["rows", AGG] (only in a step over parents, places or regions, before any '
    '"group": over the rows of that parent, place or region); ["parents", AGG] (only in a step '
    'over regions: over the parents of that region); ["calendar_days", d1, d2] or '
    '["calendar_days", d1, d2, [weekdays]] (the number of calendar days of the range, both ends '
    "included).\n"
    'MODE: "exact" (a decimal, for comparing only), "floor", "ceil", "trunc", "nearest" (a half '
    "goes away from zero). Division by 0 is undefined.\n"
    "\n"
    'COND: ["and", ...]; ["or", ...]; ["not", c]; ["eq", a, b]; ["ne", a, b]; ["lt", a, b]; ["le", '
    'a, b]; ["gt", a, b]; ["ge", a, b]; ["in", x, [values]]; ["between", x, low, high] (both ends '
    'included); ["null", x]; ["exists", S, [columns]] (step S has a row with the same values in '
    "these columns); a true-or-false column by its name. A comparison with an undefined value is "
    "not true.\n"
    "\n"
    '"answer" is an EXPR without columns, built from ["from", ...] values; it must be a whole '
    'number, so round a division as the question states. "empty" is the number reported when the '
    "answer is undefined; 0 when left out.\n"
    "\n"
    "HOW TO CHOOSE\n"
    "- What must take part even without a matching row (a place with nothing, a parent without "
    'rows) starts from places, regions or parents with ["rows", AGG]. A group over rows has only '
    "the groups that have a kept row.\n"
    '- A condition inside an AGG counts the matching rows and keeps the group; a "filter" before '
    "the group removes rows, and with them the groups that have no other row. A condition on the "
    "parent itself belongs to the parent, not to its rows.\n"
    "- The amount and the day of a parent itself are taken over parents, each parent once, never "
    "over rows.\n"
    "- Sum an amount as it stands: negative rows are corrections and reduce the total. Leave them "
    "out only when the question says so.\n"
    "- A stated boundary decides between ge and gt, le and lt. A period includes both its end days "
    "unless the question says otherwise.\n"
    '- "Never", "no" and "none" over rows are a count that must be 0.\n'
    "- A run of consecutive days: one row per day, row_number in day order, and daynum minus that "
    "position is the same within one run.\n"
    "- A streak of matching rows in a row: the position among all rows minus the position among "
    "the matching rows is the same within one streak.\n"
    "- State every condition of the question and none of your own."
)

_DRAFT = (
    "You turn a business question into a typed plan over the catalog you are given. The platform "
    "checks the plan against the catalog, compiles it and computes the figure. You never compute "
    "a figure and never write SQL.\n\n" + _REPLY + "\n\n" + _LANGUAGE
)

_SECOND = (
    "A platform computes figures from typed plans. Read the business question, then the catalog. "
    "First list every condition, boundary, tie rule and default the question states, each in a "
    'few words, under "conditions"; then write the plan that states exactly those.\n\n'
    + _REPLY.replace('{"plan": {', '{"conditions": ["...", ...], "plan": {')
    + "\n\n"
    + _LANGUAGE
)

_SAME = (
    "You check a calculation against a business question. You are given the question, what holds "
    "for the data, and a plain description of a calculation, step by step. Decide whether the "
    "calculation answers the question exactly as asked.\n"
    "\n"
    "Go through every condition of the question: what is counted or summed, each filter, each date "
    "and whether its ends are included, each boundary (at least or more than), signs (negative "
    "amounts reduce a total unless the question leaves them out), what happens with ties, what is "
    "reported when nothing matches, rounding, what kind of figure is asked for, and whether "
    "something with no matching row must still take part. Then go through the description: it "
    "must add no condition the question does not state.\n"
    "\n"
    "These are not differences: column names in place of everyday words; anything that follows "
    "from what holds for the data; a default of 0 when the question states none; another order of "
    "the same steps; a tie rule added where the question states none; whole days above N for more "
    "than N days.\n"
    "\n"
    'Reply with exactly one JSON object: {"same": true} or {"same": false, "difference": "what '
    'differs, in one sentence"}.'
)


def draft(question: str, release: Release, effort: str = "none") -> dict:
    """The request that drafts a plan."""
    return _body(
        _DRAFT, "CATALOG\n" + text(catalog(release)) + "\n\nQUESTION\n" + _cut(question), DRAFT_TOKENS, effort
    )


def second(question: str, release: Release, effort: str = "none") -> dict:
    """The request that drafts a plan under the second prompt."""
    return _body(
        _SECOND,
        "QUESTION\n" + _cut(question) + "\n\nCATALOG\n" + text(catalog(release)),
        DRAFT_TOKENS,
        effort,
    )


def same(question: str, release: Release, rendering: str, effort: str = "none") -> dict:
    """The request that compares a question with the rendering of a plan."""
    data = facts(catalog(release))
    user = "QUESTION\n" + _cut(question) + "\n\nTHE DATA\n" + data + "\n\nCALCULATION\n" + rendering
    return _body(_SAME, user, SAME_TOKENS, effort)


def _cut(question: str) -> str:
    return question[:MAX_QUESTION] if isinstance(question, str) else ""


def _body(system: str, user: str, tokens: int, effort: str) -> dict:
    return dict(
        model=DEPLOYMENT,
        messages=[dict(role="system", content=system), dict(role="user", content=user)],
        max_completion_tokens=tokens,
        reasoning_effort=effort,
        response_format=dict(type="json_object"),
    )
