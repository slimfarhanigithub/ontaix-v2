"""Reuse complete typed scalar readings only when newer readers found no interpretation."""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import (
    clause_calendar,
    clause_groups,
    clause_path,
    clause_program,
    clause_ranges,
    clause_rank,
    mention_compare,
    mention_rows,
    mention_time,
    relation_groups,
    relation_path,
    relation_rows,
    relation_time,
    semantic_rank,
    semantic_time,
)
from trial.portable_admission import eligible, screen
from trial.relation_terms import link, requested
from trial.role_path import _normalized
from trial.semantic_terms import terms


def recognized(question: str, release: Release) -> bool:
    """Any existing interpretation, including a failed conflict, precludes a fallback."""
    try:
        r = _checked(release)
        require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
        if any(
            reader.propose(question, r) is not None
            for reader in (clause_ranges, clause_groups, clause_calendar, clause_rank)
        ):
            return True
        # The subject reader returns None on a conflict. Inspect each of
        # its inputs to distinguish that case from an unsupported request.
        q = _normalized(question)
        text = link(q, r)
        return any(
            reader.propose(q, text, r) is not None for reader in (mention_rows, mention_compare, mention_time)
        )
    except relation_path._ERRORS:
        return True


def output(plan: dict) -> str | None:
    """Resolve the unit of a checked output after detail projections and before parent use."""
    match plan["result"], plan["steps"]:
        case ["sum", name], [*_, ["derive", fields]] if name in fields:
            if isinstance(fields[name], list) and fields[name][:1] == ["days"] and len(fields[name]) == 3:
                return "elapsed"
    if plan.get("before"):
        if plan.get("grain") != "parent" or not plan.get("rollup"):
            return None
        # Apply the same unit rules in compiler order, including the detail phase.
        steps = [*plan["before"], ["group", ["entity"], plan["rollup"]], *plan["steps"]]
        return clause_path.output(dict(steps=steps, result=plan["result"], grain="parent"))
    return clause_path.output(plan)


def _row_scope(text: str, report: str, release: Release):
    """Allow a sum over events. Do not recast an entity restriction as an event filter."""
    require(report in {"units", "cents"} and "@event" in text)
    require(not re.search(r"@s\d+ (?:, )?and @s\d+|\b(?:not|except|outside) @s\d+\b", text))
    if re.search(r"@a\d+ (?:, )?and (?:at |in )?@a\d+", text):
        require(bool(re.search(r"\bacross @a\d+ and @a\d+ , |@a\d+ and @a\d+ @event combined\b", text)))
    if "@entity" in text or re.search(r"@r\d+\b", text):
        require(isinstance(release, RelatedRelease))
        # A parent region must qualify the parent itself. A subsequent detail
        # threshold must explicitly be per event, including its scope.
        entity = re.search(r"@r\d+(?: (?:or|and) @r\d+)* @entity\b", text)
        if entity is None:
            raise ValueError
        require(text.count("@entity") == 1)
        require(re.findall(r"@r\d+", text) == re.findall(r"@r\d+", entity[0]))
        tail = text[entity.end() :]
        if "@event" in text[: entity.start()]:
            require(not re.search(r"@s\d+\b", tail))
        require(
            not tail
            or tail.startswith((" , ", " ?", " ."))
            or bool(re.match(r" that [^.,?;]+ per @event\b", tail))
        )


def _agreed(q: str, r: Release, plan: dict, report: str) -> None:
    """The original dispatcher takes the first match. Check other readers too."""
    text = link(q, r)
    asked = requested(q, text)
    require(asked == ("days" if report == "elapsed" else report))
    require(isinstance(asked, str))
    # A status in a comparison is an event state, never a parent attribute.
    if isinstance(r, RelatedRelease):
        require(not re.search(r"than (?:they |it )?(?:were|was|are|is) @s\d+\b", text))
    supported = False
    for reader in (semantic_rank, semantic_time, relation_time, relation_groups, relation_rows):
        body = terms(q, r) if reader is semantic_time else text
        found = reader.build(body, r, asked)
        if found is None:
            continue
        require(found == plan)
        if reader is relation_rows:
            _row_scope(text, report, r)
        elif reader is relation_groups:
            require(report == "entities" and "@event" in text and "@budget" not in text)
            # Presence on at least one day/site cannot prove there was only one.
            # Co-occurrence needs two separate event predicates and a positive
            # anchor. An unrelated event could satisfy two absence tests.
            for step in plan["steps"]:
                if step[0] != "group" or len(step[1]) == 1:
                    continue
                require(" single " not in text and " same " in text)
                require(len(step[2]) >= 2 and plan["steps"][-1][0] == "filter")
                tests = plan["steps"][-1][1]
                require(
                    tests[0] == "and"
                    and any(
                        len(test) == 3
                        and test[1] in step[2]
                        and step[2][test[1]][0] == "count_if"
                        and type(test[2]) is int
                        and (test[0] == "gt" and test[2] >= 0 or test[0] in ("ge", "eq") and test[2] > 0)
                        for test in tests[1:]
                        if isinstance(test, list) and len(test) > 1 and isinstance(test[1], str)
                    )
                )
            require(plan.get("grain") != "parent" and not re.search(r"\b(?:not|never) @s\d+\b", text))
        elif reader is semantic_rank:
            # Only the checked excess ranking rolls details up before using
            # one parent's amount. Never repeat a budget in an event sum.
            require(report in {"units", "cents"} and bool(plan.get("rollup")) == ("@budget" in text))
        elif reader is relation_time:
            continue
        else:
            require(
                report == "elapsed"
                or (
                    report == "entities"
                    and "strictly after" in text
                    and "strictly before" in text
                    and " any " not in text
                    and " or " not in text
                )
            )
        supported = True
    require(supported)


def propose(question: str, release: Release) -> dict | None:
    """A proposal still needs model review, final admission and both Trino plans."""
    if recognized(question, release):
        return None
    try:
        r = _checked(release)
        plan = relation_path.candidate(question, r)
        if plan is None:
            return None
        unit = output(plan)
        if not unit:
            return None
        _agreed(question, r, plan, unit)
        clause_program.prepare(plan, r)
        require(screen(clause_program.widened(plan, r), r) is None)
        return dict(report=unit, typed=plan)
    except relation_path._ERRORS:
        return None
