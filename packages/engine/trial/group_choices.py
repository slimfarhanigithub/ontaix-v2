"""Trial-only operation menu derived from question and release, independent of job identity.

Coverage is deliberately bounded. A candidate is a proposal for review.
Standalone comparisons of two predicates use the same reported unit.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics import entity_measures as em
from ontaix_engine.analytics import entity_terms as terms
from ontaix_engine.analytics.group_comparison import Comparison
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked, location_gap
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


@dataclass(frozen=True)
class Option:
    text: str
    plan: Comparison


def _word(text: str, name: str) -> bool:
    return bool(re.search(r"\b" + em._noun(name) + r"\b", text))


def _subject(text, b):
    r = b.detail if isinstance(b, RelatedRelease) else b
    area = r.fields[7].replace("_", " ")
    keys = {"entity": r.entity, "day": "day", "area": area}
    count = next(
        (m for m in terms._COUNT.finditer(text) if not text[m.end() :].startswith(("each ", "every ", "a "))),
        None,
    )
    if count is None:
        if (
            isinstance(b, RelatedRelease)
            and _word(text, r.entity)
            and re.search(r"\b(?:sum|total|combined)\b", text)
        ):
            amount = b.parent_fields[2].removesuffix("_cents")
            if _word(text, amount):
                return "entity", "parent"
        return None
    tail = text[count.end() :]
    if re.search(r"\b" + re.escape(area) + r"(?: and |-| )day (?:combination|pair)", text):
        return "area_day", "groups"
    if re.search(r"\b" + re.escape(r.entity.casefold()) + r"(?: and |-| )day (?:combination|pair)", text):
        return "entity_day", "groups"
    axis = next((k for k, name in keys.items() if re.match(em._noun(name) + r"\b", tail)), None)
    if not axis and re.match(r"dates?\b", tail):
        axis = "day"
    if not axis:
        return None
    modifiers = set()
    for k, name in keys.items():
        if k != axis and re.search(
            r"\b(?:same|single|given|each|per) " + re.escape(name.casefold()) + r"\b", text
        ):
            modifiers.add(k)
    if len(modifiers) > 1:
        return None
    if not modifiers:
        return axis, "groups"
    axes = {axis, *modifiers}
    return "_".join(k for k in ("entity", "area", "day") if k in axes), {
        "entity": "entities",
        "area": "areas",
        "day": "days",
    }[axis]


def missing(question: str, b: Release) -> str | None:
    subject = terms.missing_subject(question, b)
    if not subject or not re.fullmatch(r"(?:[\w-]+ ){0,3}[\w-]+s", subject):
        return None
    r = b.detail if isinstance(b, RelatedRelease) else b
    if subject.startswith(("are ", "is ", "were ", "did ")):
        return None
    unit = r.fields[4].removesuffix("_count").split("_")[-1]
    known = {"date", "day", "time", "group", "pair", "combination", r.item}
    known.update(f"{name} {unit}" for name, _ in r.states)
    known.update(f"{key} day combination" for key in (r.entity, r.fields[7]))
    if any(re.fullmatch(em._noun(v), subject) for v in known):
        return None
    return subject


def choices(question: str, release: Release) -> dict[str, Option]:
    b = _checked(release)
    r = b.detail if isinstance(b, RelatedRelease) else b
    # Permission to span multiple dates is different from requiring distinct dates.
    raw = re.sub(r"\b(?:can|may) (?:be|occur) on different (?:days|dates)\b", "", terms._text(question))
    text = terms._status_terms(raw, b)
    target = _subject(raw, b)
    if not target or missing(question, b) or location_gap(question, b) or terms._bare_status(question, b):
        return {}
    if isinstance(b, RelatedRelease) and any(em._mentions(text, v) for v in b.permitted_zones):
        return {}
    # Do not silently drop chronology, additional joins, distinct-person or per-row constraints.
    if terms._CALENDAR.search(raw) or re.search(
        r"\b(?:first|second|last|next|earliest|latest|previous|following|before|after|consecutive|"
        r"rolling|between|except|unless|never again|then|another|other than|not counting|"
        r"neither|nor|either|or|outside|exclud\w*|omit\w*|ignore\w*|non-?zero|earlier|later|notes?|"
        r"(?:different|separate) (?:days?|dates?)|"
        r"at most one|exactly|average|mean|median|ratio|percent|hour|hours|over|under)\b",
        raw,
    ):
        return {}
    area = r.fields[7].replace("_", " ")
    if re.search(r"\b(?:different|separate) " + em._noun(area) + r"\b", raw):
        return {}
    grain, report = target
    axes = grain.split("_")
    axis_names = {"entity": r.entity, "day": "day", "area": area}
    for match in re.finditer(r"\bsame ([\w-]+)", raw):
        if match[1] not in {axis_names[k].casefold() for k in axes}:
            return {}

    def ordered(x):
        return text.index(x.casefold())

    statuses = sorted(
        [(label, code) for label, code in r.states if em._mentions(text, label)], key=lambda x: ordered(x[0])
    )
    places = sorted([v for v in r.permitted_areas if em._mentions(text, v)], key=ordered)
    flag = em._mentions(text, r.flag)
    # A comparison across two named places must see both places in the same group.
    if len(places) == 2 and "area" in axes:
        if report not in ("days", "entities") or re.search(r"\bsame " + re.escape(area) + r"\b", raw):
            return {}
        grain, report = ({"days": "day", "entities": "entity"}[report], "groups")
        axes = grain.split("_")
    if len(statuses) == 2 and len(places) == 1:
        return {}
    if len(statuses) == 1 and len(places) == 2:
        # Only a shared measure permits using one status on both sides.
        if not re.search(r"\b(?:each|both) " + em._noun(area) + r"\b", raw):
            return {}
    if len(statuses) > 2 or len(places) > 2 or (len(statuses) == len(places) == 2):
        return {}
    if len({s[0].casefold() for s in statuses}) != len(statuses):
        return {}
    quantity = r.fields[4].removesuffix("_count").split("_")[-1]
    cash = r.fields[5].removesuffix("_cents")
    amount = _word(text, cash)
    units = _word(text, quantity)
    parent = isinstance(b, RelatedRelease) and _word(text, b.parent_fields[2].removesuffix("_cents"))
    signed = bool(re.search(r"\b(?:positive|negative)\b", raw))
    if (amount and units) or (signed and not amount) or (parent and grain != "entity"):
        return {}
    metric = "units" if units else "cents" if amount else "rows"
    pair = len(statuses) == 2 or len(places) == 2
    threshold = re.search(r"\b(at least|more than|fewer than|at most) (\d{1,6}|two|three|four|five)\b", raw)
    remaining = raw if not threshold else raw[: threshold.start()] + raw[threshold.end() :]
    remaining = re.sub(r"\bat least one\b", "", remaining)
    if pair or (parent and amount):
        remaining = re.sub(r"\b(?:more than|less than|fewer than|above|below)\b", "", remaining)
    if terms._THRESHOLD.search(remaining) or re.search(r"\b(?:two|multiple)\b", remaining):
        return {}
    if threshold and (pair or metric != "rows" or not _word(raw, r.item.split()[-1])):
        return {}
    if flag and (pair or parent or signed):
        return {}
    if parent and report != "parent" and (not amount or pair or statuses or places):
        return {}
    if not parent and report == "parent":
        return {}
    output = {
        "groups": "count groups",
        "entities": f"count distinct {r.entity} IDs",
        "days": "count distinct dates",
        "areas": f"count distinct {area} values",
        "parent": "sum the parent amount once per parent",
    }[report]
    basis = " and ".join(axis_names[k] for k in axes)
    catalog = {}

    def add(x, relation, y, description, **kw):
        plan = Comparison.model_validate(
            dict(grain=grain, left=x, relation=relation, right=y, report=report, **kw)
        )
        # Never accept a selection copied from a different question or release.
        key = "Q" + _sha(compact([question, b.model_dump(), plan.model_dump()]))[:6]
        if key in catalog:
            raise ValueError("Ambiguous operation key")
        catalog[key] = Option(f"Group by {basis}. Keep groups where {description}. Then {output}.", plan)

    shared = {}
    if len(statuses) == 1:
        shared["status"] = statuses[0][1]
    if len(places) == 1:
        shared["area"] = places[0]
    shared_text = " ".join(
        [label for label, code in statuses if code == shared.get("status")]
        + [f"at {v}" for v in places if v == shared.get("area")]
    )
    if threshold:
        if not (statuses or places or flag) or signed:
            return {}
        if flag:
            shared["flag"] = not bool(re.search(r"\b(?:no|without|not)\b", raw))
        word = threshold[2]
        n = int(word) if word.isdigit() else ["zero", "one", "two", "three", "four", "five"].index(word)
        rel = {"at least": "ge", "more than": "gt", "fewer than": "lt", "at most": "le"}[threshold[1]]
        suffix = f" with {r.flag}={shared['flag']}" if flag else ""
        add(shared, rel, n, f"the {shared_text} event count{suffix} is {threshold[0]} {n}")
        return catalog
    if signed:
        if pair or parent or flag or not ("negative" in raw and "positive" in raw):
            return {}
        for rel, sign, opposite in [("lt", "negative", "positive"), ("gt", "positive", "negative")]:
            add(
                dict(shared, metric="cents"),
                rel,
                0,
                f"the net {cash} is {sign} and some {shared_text} event has {opposite} {cash}",
                require=dict(shared, sign=opposite),
            )
        return catalog
    if isinstance(b, RelatedRelease) and parent and report == "groups":
        x, y = dict(metric="cents"), dict(metric="parent")
        a, c = f"total {cash}", b.parent_fields[2].replace("_", " ")
    elif pair or flag:
        if len(statuses) == 2:
            (a, u), (c, v) = statuses
            x, y = dict(shared, status=u), dict(shared, status=v)
        elif len(places) == 2:
            a, c = places
            x, y = dict(shared, area=a), dict(shared, area=c)
        else:
            if not (re.search(r"\b(?:without|no|not|unmarked)\b", raw) and re.search(r"\bwith\b", raw)):
                return {}
            a, c = f"with {r.flag}", f"without {r.flag}"
            x, y = dict(shared, flag=True), dict(shared, flag=False)
        label = {"rows": "event count", "units": r.fields[4], "cents": r.fields[5]}[metric]
        a, c = (f"{label} {shared_text} {k}" for k in (a, c))
        if metric == "rows" and not re.search(
            r"\b(?:than|exceed\w*|equal\w*|outnumber\w*|greater|fewer)\b", raw
        ):
            add(x, "both", y, f"{a} and {c} are both positive")
            add(x, "only", y, f"{a} is positive and {c} is zero")
            add(y, "only", x, f"{c} is positive and {a} is zero")
            return catalog
        x, y = dict(x, metric=metric), dict(y, metric=metric)
    else:
        return {}
    for rel, op in [("gt", ">"), ("lt", "<"), ("eq", "="), ("ge", ">="), ("le", "<="), ("ne", "!=")]:
        add(x, rel, y, f"{a} {op} {c}")
    return catalog
