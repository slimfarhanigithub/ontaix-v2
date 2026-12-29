"""The text of the request `algebra`: the plan algebra as the model reads it, and what it may say
of the free-text field of a release. `span_draft_prompt` builds the requests from it."""

from __future__ import annotations

REPLY_HEAD = (
    "Reply with exactly one JSON object, one of:\n"
    '{"plan": {"steps": [STEP, ...], "answer": {"step": S, "column": C}, "empty": N}}\n'
)

LANGUAGE = (
    "THE PLAN LANGUAGE\n"
    "\n"
    'STEP is {"name": NAME, "from": SOURCE, "do": [OPERATION, ...]}. "steps" is a flat list; a step '
    "reads only sources and steps written before it. The answer is column C of step S, a step of at "
    'most one row (one that groups on [] or orders with "take": 1), and C is a whole number; "empty" '
    "is the figure when that step has no row or C is undefined, 0 when left out.\n"
    "\n"
    'SOURCE: "rows" or "parents" as the catalog lists them; the name of an earlier step; '
    '{"list": "places"}, {"list": "regions"} or {"list": "states"}: one row per listed value, also '
    'one without any row; {"periods": UNIT, "from": DAY, "to": DAY}: one row per day, week (Monday to '
    "Sunday), month, quarter or year from the one that holds the first DAY to the one that holds "
    "the second, both included, also one without any row, with the column period (its first day) "
    'and year and month, year and quarter, or iso_year and iso_week; a DAY is "YYYY-MM-DD" or '
    '{"step": S, "column": C}, a day of a step of at most one row; {"cross": [A, B]}: every pair of a '
    'row of A with a row of B, where A or B may be {"source": SOURCE, "suffix": "_a"} to end its '
    "column names in the suffix. The listed places and regions are the approved ones and the only "
    "ones that exist.\n"
    "\n"
    "OPERATIONS, applied in the order written, each to the rows the one before left:\n"
    '- {"filter": COND} keeps the rows for which COND is true.\n'
    '- {"derive": {name: EXPR}} adds values per row; a later entry may use an earlier one.\n'
    '- {"group": [columns], "agg": {name: AGG}}: one row per combination that occurs; [] gives exactly '
    "one row, also on no row. Afterwards the columns are the group columns and the aggregates.\n"
    '- {"join": {"step": S, "kind": K, "on": [[MINE, THEIRS], ...], "where": COND}}, "where" only '
    'where it is needed: K is "inner", '
    '"left" (the columns of S undefined where it has no match), "semi" (keeps the rows with a match), '
    '"anti" (keeps the rows without), or "mark" with "as": NAME (adds true or false: whether a match '
    'exists). "on" pairs a column of this step with one of S, ["day", "day"] where both are called '
    'day; "where" may name a column C of S as ["their", C]. "inner" and "left" add the other columns '
    "of S and need S to have at most one row per value of its THEIRS columns: S grouped on them, or "
    'S of one row with "on": []. To compare a row with a value of a whole step, group that step on '
    '[] and join it with "on": [].\n'
    '- {"order": ORDER, "take": N, "skip": K} keeps the rows K+1 to K+N in that order.\n'
    '- {"window": {name: {"fn": F, "of": EXPR, "per": [columns], "order": ORDER, "offset": N, "frame": '
    'R}}}: a value from the other rows of the same "per". F is row_number, rank or dense_rank (order, '
    "no of), lag or lead (of, order, offset rows back or ahead, 1 when left out), first or last (of, "
    "order: the value of the first or last row), or sum, count (no of), min, max, avg over the whole "
    'group, or with an order from the first row up to this one; "frame": "before" leaves this row '
    "out, a number N takes this row and the N - 1 before it.\n"
    '- {"distinct": [columns]} keeps the different combinations of these columns.\n'
    '- {"union": S}, {"intersect": S}, {"except": S}: with a step of the same columns, each '
    "different row once.\n"
    'ORDER is [[column, "asc" or "desc"], ...]. An order that picks rows (order, row_number, lag, '
    "lead, first, last, a running window) must end with the columns that identify a row: the "
    "identifier of rows, the group columns, the listed value, the period, the parent's "
    "identifier. A rank orders by the ranked values only, so equal rows share a rank. Break ties "
    "as the question states.\n"
    "\n"
    'AGG: ["count"], ["count", COND], ["sum", EXPR], ["sum", EXPR, COND] (0 on nothing); ["avg", '
    'EXPR], ["min", EXPR], ["max", EXPR], each also with a COND (undefined on nothing); '
    '["count_distinct", EXPR] or with a COND; ["first", EXPR, ORDER] and ["last", EXPR, ORDER], also '
    'with a COND; ["any", COND], ["all", COND] (true or false).\n'
    "\n"
    "EXPR: a whole number; a column name; a listed value in quotes where it is compared with its "
    'column (a state by its listed name); a day "YYYY-MM-DD"; a text ["text", "..."]; ["add", a, b], '
    '["sub", a, b] (also a day and a whole number of days), ["mul", a, b]; ["div", a, b, MODE], '
    '["percent", a, b, MODE] (100 * a / b); ["round", x, MODE]; ["mod", a, b] (the remainder, with the '
    'sign of a); ["abs", x]; ["least", a, b]; ["greatest", a, b]; ["if", COND, a, b]; ["coalesce", a, '
    'b]; ["days_between", d1, d2] (d2 minus d1 in days: the same day is 0, the next 1); ["count_days", '
    'd1, d2] or ["count_days", d1, d2, [weekdays]] (the days from d1 to d2, both included, 0 when d2 '
    'is before d1, only those on the listed weekdays, 1 Monday to 7 Sunday); ["months_between", d1, '
    'd2, RULE] (RULE "end": whole months, n months after d1 keeping its day of the month or the last '
    'day of a shorter month; "day": whole months reached only on the same day of the month; '
    '"calendar": from the month of d1 to the month of d2; undefined when d2 is before d1); '
    '["add_months", d, n, RULE] (RULE "end": a day of the month that the month reached lacks becomes '
    'its last day; "next": the first day of the next month); ["period_start", d, UNIT], ["period_end", '
    'd, UNIT] (UNIT week, month, quarter, year); ["year", d], ["month", d], ["quarter", d], '
    '["day_of_month", d], ["weekday", d] (1 Monday to 7 Sunday), ["iso_week", d], ["iso_year", d], '
    '["day_number", d] (only to subtract from another); ["length", t], ["trim", t] (spaces only), '
    '["contains", t, s], ["starts_with", t, s], ["ends_with", t, s] on the text fields the catalog '
    'names. MODE: "exact" (a decimal, to compare only), "floor", "ceil", "trunc", "nearest" (a half '
    "away from zero). A division by 0 is undefined.\n"
    "\n"
    'COND: ["and", ...], ["or", ...], ["not", c], ["eq" | "ne" | "lt" | "le" | "gt" | "ge", a, b], '
    '["in", x, [values]], ["between", x, low, high] (both ends included), ["is_undefined", x], a '
    "true-or-false column. A comparison with an undefined value is not true.\n"
    "\n"
    "HOW TO CHOOSE\n"
    "- What must take part even without a matching row (a place with nothing, a year with no row, a "
    "parent without rows) starts from a list, periods or parents, and gets its totals from a step "
    'grouped on the rows by a "left" join, then ["coalesce", total, 0]. A group over the rows holds '
    "only what has a kept row.\n"
    '- A condition inside an AGG counts the matching rows and keeps the group; a "filter" before a '
    "group removes rows, and with them the groups that have no other row.\n"
    "- The amount and the day of a parent are taken over parents, each once, never over rows.\n"
    "- Sum an amount as it stands: negative rows are corrections. Leave them out only where the "
    "question says so.\n"
    "- A stated boundary decides between ge and gt, le and lt. A period includes both its end days "
    "unless the question says otherwise.\n"
    '- "Never", "no" and "none" over rows are a count that must be 0, or an "anti" join.\n'
    '- "The difference between" two things with no direction stated is ["abs", ["sub", a, b]].\n'
    '- "Which one has the most" picks one that has a matching row; with no matching row at all the '
    'answer is "empty".\n'
    "- A number of days between two days is days_between unless the question says that both end "
    "days count, asks how long a run of days is, or counts the days of a period: then count_days. "
    "Never add 1 to days_between.\n"
    "- To count the things the rows belong to, group by their identifier alone.\n"
    '- A year, a month or a weekday is tested with ["year", d], ["month", d] or ["weekday", d]; write '
    "a day only where the question writes that day.\n"
    "- State every condition of the question and none of your own."
)


def catalog_note(note: str) -> str:
    """The line of the catalog on a free-text field a plan may read."""
    return (
        f"  {note}: free text, the note as written, undefined where there is none; read it only with "
        'length, trim, contains, starts_with, ends_with and is_undefined, a written text as ["text", "..."]'
    )


def fact_note(note: str) -> str:
    """The fact of the data on a free-text field, for the comparison."""
    return f"{note}: the free text of the note as written, undefined where there is none."
