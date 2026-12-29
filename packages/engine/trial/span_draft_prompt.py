"""The requests of the drafting route. Every word that names data comes from the release catalog;
the rest describes the plan language and the reply.

    draft     the catalog and the question; the reply is one JSON object: a plan, a missing fact
              named as the business fact itself, or cannot answer
    second    the same task under a prompt built another way: the question first, the conditions
              listed before the plan
    repair    the draft request, the reply the platform could not use and what it found; the
              reply is again one JSON object of the three forms
    same      the question, what holds for the data of the release whatever the question, and
              the plain rendering of a compiled plan; the reply says whether question and plan
              mean the same and what differs
    recheck   a comparison request, the difference its reply named, and one turn that asks to
              read the calculation once more on that point; the reply is again a verdict
"""

from __future__ import annotations

import re
from typing import Literal

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_algebra_prompt, span_algebra_route
from trial.span_draft_catalog import catalog, facts, text
from trial.span_draft_model import DEPLOYMENT
from trial.span_draft_plan import Compiled

# The request a reply is drafted under. "periods" is "looks" word for word, except that a question
# that speaks of a day some years or months after another is drafted with the shifted day
# (`_SHIFT_WORDS`), and one that speaks of the years of a written range with the listed years
# (`_YEAR_RANGE`); under it the route adds the rule on the month-end rule of a shifted day.
# "looks" is "spans" word for word for the draft, the second
# draft, the repair turn and the comparison; its second look asks for the words of the calculation
# that differ (`recheck_clause`). "spans" is "safe" word for word, except that a question
# that speaks of months is drafted with the months between two days and the last day of a month
# (`_MONTH_WORDS`), and one that speaks of pairs with the pairs of rows of a step (`_PAIR_WORDS`);
# under it the route adds the rule on the month-end rule of a number of months. "safe" is "near"
# word for word; under it the route adds the rule on rounding a value that can be below 0 and
# takes no second look at a plan that averages or counts across groups (`span_draft_path.SAFE`).
# "near" is "groups" word for word,
# except that a question that relates a row to another a number of days before or after it
# (`_DAY_WINDOW`) is drafted
# with one more sentence of the plan language: the day window of "exists". "groups" is "remains"
# word for word, the draft, the second
# draft, the repair turn and the comparison; under it the route adds the rule of the platform on
# which groups take part in a pick (`span_draft_path.GROUPED`). "remains" is "facts" for the draft,
# the second draft and
# the repair turn, word for word, and the comparison sees the rendering in which a step that
# filters or picks rows is read as the rows that remain at the end of it (`Compiled.remains_text`).
# "facts" is "records" with two differences: a missing fact
# is named as the business fact itself, in a short noun phrase, and not by whatever words of the
# question describe it (a unit, one end of a span, the holder of the fact, a condition on it);
# and the comparison sees the rendering that also says, of a group over the listed places or
# regions that occur among the rows of a step, that one without any of those rows takes no part
# (`Compiled.part_text`). "days" names a missing fact by the words of the question,
# takes a number of days as the difference of its two days unless the question says in words
# that both end days count, reads a sentence that makes several rows of one day one day as a
# list of distinct days and not as a word on the end days, and takes a smallest value or an
# average over places or regions over those with a matching row unless the question asks for
# those with none. "ends" is the same without the line on several rows of one day. "words" names
# a missing fact the same way under the earlier conventions on days and places; "own" names it
# as a short noun phrase of the model's own words. "records" is "days" for the draft, the second
# draft and the repair turn, and the comparison sees the rendering in which an aggregate over the
# parent records of a region names those records, each once (`rendering`); under the other four
# it sees `Compiled.rows_text`. The replies drafted under each replay under it.
Naming = Literal[
    "algebra",
    "periods",
    "looks",
    "spans",
    "safe",
    "near",
    "groups",
    "remains",
    "facts",
    "records",
    "days",
    "ends",
    "words",
    "own",
]

MAX_QUESTION = 4000
DRAFT_TOKENS = 1600
SAME_TOKENS = 400
MAX_REPLY = 6000
MAX_REASON = 500

_MISSING_OWN = (
    '{"missing": "the fact the question needs and the catalog does not hold, as a short noun phrase"}\n'
)
_MISSING_WORDS = '{"missing": "the words of the question that name the fact the catalog does not hold"}\n'
_REPLY_HEAD = (
    "Reply with exactly one JSON object, one of:\n"
    '{"plan": {"steps": [STEP, ...], "answer": EXPR, "empty": N}}\n'
)
_REPLY_TAIL = (
    '{"cannot": "why no plan of this language answers the question"}\n'
    "\n"
    'Reply "missing" when the question depends on something the catalog does not record: a person, '
    "a time of day, a reason, a measure, a category, a place, region or state that is not listed, a "
    "currency the catalog does not name. Today's date is not recorded either: a period counted from "
    'today ("the last 30 days", "this year", "recently") is missing unless the question states the '
    'day. Never stand in another column for such a fact and never drop the condition. Reply "cannot" '
    "when the data is there and this language cannot state the calculation, or the question is not "
    "one calculation with one whole-number answer."
)
_NAMING = (
    "\n\nName a missing fact by the words the question uses for the thing itself, copied as "
    'written, singular or plural as written ("the operator", "start times", "air temperature"), '
    "and only those: no word of your own around them, nothing that says which rows it belongs to "
    '("for each ...", "of each ...", "per ..."), no unit and no "status". Where the question only '
    'states a condition on the thing and has no word for it ("before noon", "on a rainy day"), '
    'name the thing in two or three plain words ("time of day", "weather"); a period counted from '
    "today needs today's date. When the question needs several facts the catalog does not hold, "
    "name the first it writes."
)
_MISSING_FACT = (
    '{"missing": "the name of the business fact the question needs and the catalog does not hold"}\n'
)
_NAMING_FACT = (
    "\n\nName a missing fact as a careful colleague would name the business fact itself: a short "
    "noun phrase of one to three words for the thing that is measured or recorded. Where the "
    'question has a noun for that thing, use it as written, singular or plural as written ("the '
    'operator", "start times", "air temperature"). Where the question only describes the thing, '
    'name the thing and not the description: not the unit it is given in ("how many tonnes of '
    'grain did we load": "grain loaded", not "tonnes of grain"), not one end of a span ("the '
    'minutes from the start to the end of a call": "call duration", not "start"), not the verb or '
    'the object of an act ("how much did we spend on advertising": "advertising cost"), not the '
    'holder of the fact ("orders of customers who signed up before 2020": "sign-up date", not '
    '"customers"), and not the condition the question puts on it ("orders the customer '
    'complained about": "complaint"; "before noon": "time of day"; "on a rainy day": "weather"). '
    'Add nothing that says which rows it belongs to ("for each ...", "of each ...", "per ..."), '
    'no unit and no "status". A period counted from today needs today\'s date. When the question '
    "needs several facts the catalog does not hold, name the first it writes."
)
_REPLY = _REPLY_HEAD + _MISSING_WORDS + _REPLY_TAIL + _NAMING
_REPLY_FACT = _REPLY_HEAD + _MISSING_FACT + _REPLY_TAIL + _NAMING_FACT
_REPLY_OWN = _REPLY_HEAD + _MISSING_OWN + _REPLY_TAIL

_LANGUAGE = (
    "THE PLAN LANGUAGE\n"
    "\n"
    "Sources: rows, parents, places, regions as the catalog lists them, and every earlier step by "
    "its name. The listed places and regions are the approved ones and the only ones that exist: "
    '"the approved", "our" or "all" places mean exactly the list, so do not test for the whole '
    "list and do not ask which are approved.\n"
    "\n"
    'STEP is {"name": NAME, "from": SOURCE, "do": [OPERATION, ...]}. "steps" is a flat list: a step '
    'never holds another step, and "answer" and "empty" stand beside "steps" inside "plan". A step '
    "reads a source or a step written before it, never itself. The operations run in the order you "
    "write them, each on the rows the one before left; use any of them as often as you need:\n"
    '- {"filter": COND} keeps the rows for which COND is true.\n'
    '- {"group": [columns], "agg": {name: AGG}} makes one row per combination that occurs among '
    "the rows; [] gives exactly one row. Afterwards the columns are the group columns and the "
    "aggregates only.\n"
    '- {"calc": {name: EXPR}} adds columns; a later entry may use an earlier one. A column added '
    "by calc, window or join takes a name the step does not have yet.\n"
    '- {"window": {name: {"fn": F, "of": EXPR, "per": [columns], "order": ORDER}}} adds columns '
    'from other rows. F is lag or lead (with "of" and "order"; "offset": N reaches N rows back or '
    'ahead instead of 1), first or last (with "of" and "order": the value of the first or last row '
    'of the same "per"), row_number, rank or dense_rank (with "order", never "of"), or sum, min, '
    'max, avg (with "of") and count (no "of") over all rows of the same "per"; with an "order" '
    'these five run from the first row up to the current one, with "frame": "before" over the '
    'earlier rows only, without the current one, and with "frame": N over the current row and the '
    'N-1 rows before it. "per" restarts the window for every combination of its columns (per '
    "station, per batch); leave it out for one window over all rows. A window holds no other key. "
    "A later entry may use an earlier one. A rank orders by the ranked value only, so rows with "
    "the same value share a rank; a position with a tie rule is row_number.\n"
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
    '["percent", a, b, MODE] (100 * a / b); ["round", x, MODE]; ["days", d1, d2, ENDS] (the '
    'number of days from d1 to d2; ENDS is required: "gap" is d2 minus d1, so the same day is 0 '
    'and the next day 1; "both" counts both end days, so the same day is 1, and gives 0 when d2 '
    'is before d1); ["weekday", d] (1 Monday to 7 Sunday); ["year", d]; ["month", d]; ["day", d] (the '
    'day of the month, 1 to 31); ["daynum", d] (a day as a running number, only to subtract from '
    "another or to tell runs apart: never an answer, never compared with a written number); "
    '["abs", x]; ["least", a, b]; ["greatest", a, b]; ["if", COND, a, '
    'b]; ["coalesce", a, b]; ["from", SOURCE, AGG] (one value over a whole source or earlier step, '
    "usable anywhere; it never sees the current row, so a row is compared with other rows through "
    'a window or a join); ["rows", AGG] (only in a step over parents, places or regions, before any '
    '"group": over the rows of that parent, place or region); ["parents", AGG] (only in a step '
    'over regions: over the parents of that region); ["calendar_days", d1, d2, [weekdays]] (as '
    '["days", d1, d2, "both"], counting only the days that fall on the listed weekdays; d1 and '
    "d2 are written days or day columns).\n"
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
    'number, so round a division or an average as the question states. "empty" is the number '
    "reported when the answer is undefined; 0 when left out.\n"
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
    '- "The difference between" two things, with no direction stated, is the size of the gap: '
    '["abs", ["sub", a, b]]. Keep the sign only where the question says which is taken from which '
    '("how many more A than B", "by how much A exceeds B") or allows a negative result.\n'
    '- "Which one has the most" or "the highest" picks one that has a matching row. When no row '
    'matches at all nothing is picked and the answer is "empty": keep the picked row only if it '
    "has a matching row.\n"
    "- The smallest, the fewest, the lowest or an average across places or regions counts one "
    "with nothing as 0: start from places or regions. Leave those with nothing out only where "
    "the question says so.\n"
    '- A number of days between two days is the "gap" unless the question says in words that '
    'both end days count ("inclusive", "both days included", "the first day is day 1"), asks how '
    "long a run of consecutive days is, or asks for the number of days of a written period: then "
    'it is "both". Never add 1 to a gap. "Strictly between" is the gap minus 1.\n'
    "- To count the things the rows belong to, group by their identifier alone: grouped together "
    "with the place, one with rows at two places is counted twice.\n"
    '- With no row at all the answer must come out as "empty": an ["if", ...] never turns an '
    "undefined value into another figure.\n"
    "- State every condition of the question and none of your own."
)

# The two lines of the earlier requests on places with nothing and on end days, and the lines of
# the request "ends" that stand in their place.
_PLACES_EARLIER = (
    "- The smallest, the fewest, the lowest or an average across places or regions counts one "
    "with nothing as 0: start from places or regions. Leave those with nothing out only where "
    "the question says so.\n"
)
_PLACES = (
    "- The smallest, the fewest, the lowest or an average over places or regions is taken over "
    "those that have a matching row: a group over the rows. Start from places or regions, so that "
    'one with nothing takes part as 0, only where the question asks for those with none ("one '
    'with none counts as 0", "including any with none"), names them one by one ("A or B, '
    'whichever had fewer") or names the whole list ("all four side by side", "each of the five").\n'
)
_DAYS_EARLIER = (
    '- A number of days between two days is the "gap" unless the question says in words that '
    'both end days count ("inclusive", "both days included", "the first day is day 1"), asks how '
    "long a run of consecutive days is, or asks for the number of days of a written period: then "
    'it is "both". Never add 1 to a gap. "Strictly between" is the gap minus 1.\n'
)
_DAYS = (
    "- A number of days from one day to another, between two days, between consecutive days or "
    "rows, from the first or earliest to the last or latest, or how long something took or lasted "
    'is the "gap": d2 minus d1. "Calendar days", "whole days", "span", "stretch", "consecutive" '
    'and "in a row" say nothing of the end days. It is "both" only where the question says in '
    'words that leave no doubt that both end days count ("inclusive" said of the number of days '
    'itself, "counting both the first and the last day", "the first day is day 1"), asks how '
    "many days long a run of consecutive days is, or asks for the number of days of a written "
    'period. "Inclusive" or "both days included" written '
    "after a period or a range of numbers is about that period or range only. Never add 1 to a "
    'gap. "Strictly between" is the gap minus 1.\n'
)
# The line on days of the request "days": that of "ends" and two sentences on a list of days.
_DAYS_ONE_DAY = _DAYS[:-1] + (
    ' A sentence that several rows of one day count as one day ("several checks on the same day '
    'count as one day") makes a list of distinct days and says nothing of the end days: the days '
    "from the first to the last of them, or between two consecutive ones, are still the gap. "
    '"A single day is a span of 1" says that both end days count.\n'
)
_LANGUAGE_ENDS = _LANGUAGE.replace(_PLACES_EARLIER, _PLACES).replace(_DAYS_EARLIER, _DAYS)
_LANGUAGE_DAYS = _LANGUAGE.replace(_PLACES_EARLIER, _PLACES).replace(_DAYS_EARLIER, _DAYS_ONE_DAY)

# Words that relate one row to another a number of days before or after it.
_DAY_WINDOW = re.compile(
    r"(?i)\b(?:days?|weeks?)\s+(?:after|before|earlier|later|prior\s+to|apart)\b"
    r"|\bwithin\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|a)\s+(?:calendar\s+)?days?\b"
)
_EXISTS = "these columns); a true-or-false column by its name."
_EXISTS_WITHIN = (
    'these columns); ["exists", S, [columns], [day, low, high]] (step S has a row with the same values '
    "in these columns whose day lies from low to high days after this row's day, both ends included, "
    "and a negative number counts days before: [day, -7, -1] is from 7 days before to 1 day before this "
    "row's day, [day, 0, 30] from the same day to 30 days after it; the day column has the same name on "
    "both sides); a true-or-false column by its name."
)

# Words that speak of months, and of pairs.
_MONTH_WORDS = re.compile(
    r"(?i)\bmonths\b|\bmonth[- ]ends?\b|\b(?:first|last) days? of (?:the|that|a|its|their|each) month\b"
    r"|\b(?:end|start) of (?:the|that|a|its|their|each) month\b"
)
_PAIR_WORDS = re.compile(r"(?i)\bpairs?\b|\beach other\b|\btwo different\b")
_CALENDAR = "d2 are written days or day columns)"
_MONTHS_TEXT = (
    '; ["months", d1, d2, RULE] (the months from d1 to d2, undefined when d2 is before d1: RULE '
    '"clamped" counts whole months, n months after d1 keeping its day of the month or the last day of a '
    'shorter month; "day" counts whole months reached only on the same day of the month, so 31 January '
    'to 28 February is 0; "calendar" counts the months from the month of d1 to the month of d2); '
    '["month_end", d] (the last day of the month of d)'
)
# Words that speak of a day some years or months after another, and of the years of a range.
_SHIFT_WORDS = re.compile(
    r"(?i)\banniversar\w*|\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve|a|an)\s+"
    r"(?:calendar\s+)?(?:years?|months?)\s+(?:after|before|later|earlier|on\s+from|from)\b"
)
_YEAR_RANGE = re.compile(
    r"(?i)\byears?\b[^.?!;]{0,40}?\b(?:19|20)\d\d\s*(?:to|through|until|-)\s*(?:19|20)\d\d\b"
)
_SHIFT_TEXT = (
    '; ["shift", d, N, UNIT, RULE] (the day N years, UNIT "years", or N months, UNIT "months", after '
    "d; N a whole number, negative for before; RULE says where a day of the month that the month "
    'reached lacks goes: "clamped" to the last day of that month, so 29 February plus one year is 28 '
    'February and 31 January plus one month is the last day of February; "next" to the first day of '
    "the next month, so 29 February plus one year is 1 March)"
)
_YEARS_TEXT = (
    ' A step may also read {"years": [Y1, Y2]}: one row per year from Y1 to Y2, both included, in the '
    "column year, also a year without any row; join to it a step grouped by a column named year, and "
    'take ["coalesce", x, 0] where a year without rows counts as 0.'
)
_SOURCES = "and every earlier step by its name."
_PAIRS_TEXT = (
    ' A step may also read {"pairs": S}: every pair of two different rows of an earlier step S, each '
    "pair once, the columns of one row ending in _a and those of the other in _b."
)

_DRAFT_HEAD = (
    "You turn a business question into a typed plan over the catalog you are given. The platform "
    "checks the plan against the catalog, compiles it and computes the figure. You never compute "
    "a figure and never write SQL.\n\n"
)
_SECOND_HEAD = (
    "A platform computes figures from typed plans. Read the business question, then the catalog. "
    "First list every condition, boundary, tie rule and default the question states, each in a "
    'few words, under "conditions"; then write the plan that states exactly those.\n\n'
)
_CONDITIONS = ('{"plan": {', '{"conditions": ["...", ...], "plan": {')
_REPLY_ALGEBRA = span_algebra_prompt.REPLY_HEAD + _MISSING_FACT + _REPLY_TAIL + _NAMING_FACT
_DRAFT = {
    "algebra": _DRAFT_HEAD + _REPLY_ALGEBRA + "\n\n" + span_algebra_prompt.LANGUAGE,
    "periods": _DRAFT_HEAD + _REPLY_FACT + "\n\n" + _LANGUAGE_DAYS,
    "looks": _DRAFT_HEAD + _REPLY_FACT + "\n\n" + _LANGUAGE_DAYS,
    "spans": _DRAFT_HEAD + _REPLY_FACT + "\n\n" + _LANGUAGE_DAYS,
    "safe": _DRAFT_HEAD + _REPLY_FACT + "\n\n" + _LANGUAGE_DAYS,
    "near": _DRAFT_HEAD + _REPLY_FACT + "\n\n" + _LANGUAGE_DAYS,
    "groups": _DRAFT_HEAD + _REPLY_FACT + "\n\n" + _LANGUAGE_DAYS,
    "remains": _DRAFT_HEAD + _REPLY_FACT + "\n\n" + _LANGUAGE_DAYS,
    "facts": _DRAFT_HEAD + _REPLY_FACT + "\n\n" + _LANGUAGE_DAYS,
    "records": _DRAFT_HEAD + _REPLY + "\n\n" + _LANGUAGE_DAYS,
    "days": _DRAFT_HEAD + _REPLY + "\n\n" + _LANGUAGE_DAYS,
    "ends": _DRAFT_HEAD + _REPLY + "\n\n" + _LANGUAGE_ENDS,
    "words": _DRAFT_HEAD + _REPLY + "\n\n" + _LANGUAGE,
    "own": _DRAFT_HEAD + _REPLY_OWN + "\n\n" + _LANGUAGE,
}
_SECOND = {
    "algebra": _SECOND_HEAD
    + _REPLY_ALGEBRA.replace('{"plan": {', '{"conditions": ["...", ...], "plan": {')
    + "\n\n"
    + span_algebra_prompt.LANGUAGE,
    "periods": _SECOND_HEAD + _REPLY_FACT.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "looks": _SECOND_HEAD + _REPLY_FACT.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "spans": _SECOND_HEAD + _REPLY_FACT.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "safe": _SECOND_HEAD + _REPLY_FACT.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "near": _SECOND_HEAD + _REPLY_FACT.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "groups": _SECOND_HEAD + _REPLY_FACT.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "remains": _SECOND_HEAD + _REPLY_FACT.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "facts": _SECOND_HEAD + _REPLY_FACT.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "records": _SECOND_HEAD + _REPLY.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "days": _SECOND_HEAD + _REPLY.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_DAYS,
    "ends": _SECOND_HEAD + _REPLY.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE_ENDS,
    "words": _SECOND_HEAD + _REPLY.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE,
    "own": _SECOND_HEAD + _REPLY_OWN.replace(*_CONDITIONS) + "\n\n" + _LANGUAGE,
}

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
    "than N days; the size of the gap for a difference stated without a direction; no pick, and so "
    "the default, where the question asks which one has the most and not one row matches.\n"
    "\n"
    'Reply with exactly one JSON object: {"same": true} or {"same": false, "difference": "what '
    'differs, in one sentence"}.'
)

_RECHECK = (
    "Read the calculation once more for that point only, word by word, against the question and "
    "what holds for the data. If the calculation does state exactly what the question asks there "
    'and nothing else differs, reply {"same": true}. Otherwise reply {"same": false, "difference": '
    '"what differs, in one sentence"}.'
)


_RECHECK_CLAUSE = (
    "Read the calculation once more for that point only, word by word, against the question and "
    "what holds for the data. If the calculation does state exactly what the question asks there "
    'and nothing else differs, reply {"same": true}. Otherwise reply {"same": false, "clause": "the '
    'words of the calculation that differ from the question, copied exactly", "difference": "what '
    'differs, in one sentence"}.'
)


def draft(question: str, release: Release, effort: str = "none", naming: Naming = "days") -> dict:
    """The request that drafts a plan."""
    return _body(
        _language(_DRAFT[naming], question, naming),
        "CATALOG\n" + _catalog(release, naming) + "\n\nQUESTION\n" + _cut(question),
        DRAFT_TOKENS,
        effort,
    )


def second(question: str, release: Release, effort: str = "none", naming: Naming = "days") -> dict:
    """The request that drafts a plan under the second prompt."""
    return _body(
        _language(_SECOND[naming], question, naming),
        "QUESTION\n" + _cut(question) + "\n\nCATALOG\n" + _catalog(release, naming),
        DRAFT_TOKENS,
        effort,
    )


def rendering(compiled: Compiled, naming: Naming) -> str:
    """The plain rendering of a compiled plan that the comparison sees under a request."""
    if naming in ("periods", "looks", "spans", "safe", "near", "groups", "remains") and compiled.remains_text:
        return compiled.remains_text
    if (
        naming in ("periods", "looks", "spans", "safe", "near", "groups", "remains", "facts")
        and compiled.part_text
    ):
        return compiled.part_text
    if (
        naming in ("periods", "looks", "spans", "safe", "near", "groups", "remains", "facts", "records")
        or not compiled.rows_text
    ):
        return compiled.text
    return compiled.rows_text


def same(
    question: str, release: Release, rendering: str, effort: str = "none", naming: Naming | None = None
) -> dict:
    """The request that compares a question with the rendering of a plan. Under "algebra" the facts
    of the data also say what the free-text field a plan may read holds."""
    data = facts(catalog(release))
    if naming == "algebra":
        data += "".join(
            "\n" + span_algebra_prompt.fact_note(n) for n in span_algebra_route.text_fields(release)
        )
    user = "QUESTION\n" + _cut(question) + "\n\nTHE DATA\n" + data + "\n\nCALCULATION\n" + rendering
    return _body(_SAME, user, SAME_TOKENS, effort)


def recheck(compared: dict, reply: str) -> dict:
    """The request that looks once more at a difference a comparison named: the comparison request,
    its reply as it was given, and one turn on that point. Every other field is the comparison's."""
    return dict(
        compared,
        messages=[
            *compared["messages"],
            dict(role="assistant", content=reply[:MAX_REPLY]),
            dict(role="user", content=_RECHECK),
        ],
    )


def recheck_clause(compared: dict, reply: str) -> dict:
    """The second look that also asks, where a difference stands, for the words of the calculation
    that differ, copied exactly."""
    return dict(
        compared,
        messages=[
            *compared["messages"],
            dict(role="assistant", content=reply[:MAX_REPLY]),
            dict(role="user", content=_RECHECK_CLAUSE),
        ],
    )


def _catalog(release: Release, naming: Naming) -> str:
    """The catalog of a request: under "algebra" with the free-text fields a plan may read."""
    found = text(catalog(release))
    if naming != "algebra":
        return found
    notes = [span_algebra_prompt.catalog_note(n) for n in span_algebra_route.text_fields(release)]
    if not notes:
        return found
    lines = found.split("\n")
    flag = catalog(release).role("flag").name
    at = next(i for i, line in enumerate(lines) if line.startswith(f"  {flag}:")) + 1
    return "\n".join([*lines[:at], *notes, *lines[at:]])


def repair(
    question: str, release: Release, reply: str, reason: str, effort: str = "none", naming: Naming = "days"
) -> dict:
    """The request after a reply the platform could not use: the draft request, the reply as it
    was given, and what the platform found. It asks for the whole reply again."""
    body = draft(question, release, effort, naming)
    found = (
        "The platform could not use this reply: "
        + " ".join(reason.split())[:MAX_REASON]
        + ". Reply again with exactly one JSON object as described, complete. Keep what the "
        "question asks; correct what the platform found."
    )
    body["messages"] = [
        *body["messages"],
        dict(role="assistant", content=reply[:MAX_REPLY]),
        dict(role="user", content=found),
    ]
    return body


def _language(system: str, question: str, naming: Naming) -> str:
    """The system text of a draft: under "spans", "safe" and "near" with the day window of "exists" where the
    question relates a row to another a number of days before or after it."""
    if not isinstance(question, str):
        return system
    if naming in ("periods", "looks", "spans", "safe", "near") and _DAY_WINDOW.search(question):
        assert system.count(_EXISTS) == 1
        system = system.replace(_EXISTS, _EXISTS_WITHIN)
    shifted = naming == "periods" and _SHIFT_WORDS.search(question) is not None
    if naming in ("periods", "looks", "spans") and _MONTH_WORDS.search(question):
        assert system.count(_CALENDAR) == 1
        system = system.replace(_CALENDAR, _CALENDAR + _MONTHS_TEXT + (_SHIFT_TEXT if shifted else ""))
    elif shifted:
        assert system.count(_CALENDAR) == 1
        system = system.replace(_CALENDAR, _CALENDAR + _SHIFT_TEXT)
    if naming in ("periods", "looks", "spans") and _PAIR_WORDS.search(question):
        assert system.count(_SOURCES) == 1
        system = system.replace(_SOURCES, _SOURCES + _PAIRS_TEXT)
    if naming == "periods" and _YEAR_RANGE.search(question):
        assert system.count(_SOURCES) == 1
        system = system.replace(_SOURCES, _SOURCES + _YEARS_TEXT)
    return system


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
