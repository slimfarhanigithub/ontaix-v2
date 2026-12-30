"""Generated rows on which two compiled plans of one question are compared.

The rows are built from the release and from what the two plans name: every number and every day
of either plan stands among the values with its neighbours, so a bound has a row on it and on
each side. They hold rows outside the permitted places and regions too. The seed is the
question, so the same question always meets the same rows.

`agree` runs both statements on every population in an in-memory database and says whether they
give the same figure each time. `on_nothing` runs one statement on tables without any row. Neither
reads client data.
"""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_draft_plan import Features
from trial.span_staged_eval import detail, execute, parent

SIZES = (0, 2, 5, 9, 14, 20, 28, 36)
_UNITS = (0, 1, 2, 9, 10, 11, 12, 25, 40, 90, 120)
_CENTS = (-1250, -1, 0, 1, 125, 4999, 5000, 5001, 7200, 26000)


def populations(
    question: str, release: Release, features: tuple[Features, ...]
) -> list[tuple[list, list | None]]:
    """The populations of one question, as (detail rows, parent rows or None)."""
    event = release.detail if isinstance(release, RelatedRelease) else release
    numbers = sorted({abs(n) for f in features for n in f.numbers})
    near = sorted({n + d for n in numbers for d in (-1, 0, 1) if n + d >= 0})
    named = sorted({date.fromisoformat(d) for f in features for d in f.dates})
    days = [date(2023, 12, 22) + timedelta(days=n) for n in range(0, 110, 3)]
    for day in named:
        days += [day + timedelta(days=d) for d in (-1, 0, 1)]
    if len(named) > 1:
        length = (named[-1] - named[0]).days
        step = max(1, length // 40)
        step += step % 7 == 0
        days += [named[0] + timedelta(days=d) for d in range(0, length + 1, step)]
        # Runs of neighbouring days inside the named period.
        days += [named[0] + timedelta(days=d) for d in range(2, min(length, 9))]
    units = [*_UNITS, *near]
    cents = [*_CENTS, *near, *(-n for n in near)]
    codes = [code for _, code in event.states]
    areas = list(event.permitted_areas)
    seed = hashlib.sha256(question.encode("utf-8")).hexdigest()
    out: list[tuple[list, list | None]] = []
    for size in SIZES:
        rng = Random(f"{seed}:{size}")
        details: list[dict] = []
        parents: list[dict] | None = [] if isinstance(release, RelatedRelease) else None
        for entity in range(1, size + 1):
            count = (
                rng.choice((0, 1, 1, 2, 3, 5, 8)) if parents is not None else rng.choice((1, 1, 2, 3, 5, 8))
            )
            home = rng.choice(areas)
            own = []
            for _ in range(count):
                place = home if rng.random() < 0.6 else rng.choice(areas)
                if rng.random() < 0.08:
                    place = "Elsewhere"
                own.append(
                    detail(
                        entity,
                        rng.choice(days).isoformat(),
                        rng.choice(codes),
                        place,
                        rng.choice(units),
                        rng.choice(cents),
                        rng.random() < 0.3,
                    )
                )
            details += own
            if parents is not None and isinstance(release, RelatedRelease):
                first = min((x["day"] for x in own), default=rng.choice(days).isoformat())
                opened = date.fromisoformat(first) - timedelta(days=rng.choice((0, 0, 1, 3, 9)))
                region = rng.choice(release.permitted_zones) if rng.random() > 0.1 else "Nowhere"
                parents.append(parent(entity, opened.isoformat(), rng.choice(cents), region))
        rng.shuffle(details)
        out.append((details, parents))
    return out


def on_nothing(sql: str, release: Release) -> int | None:
    """The figure a statement gives when the tables of the release hold no row at all; None where
    it fails."""
    try:
        return execute(sql, release, [], [] if isinstance(release, RelatedRelease) else None)
    except (sqlite3.Error, ValueError, TypeError):
        return None


def agree(question: str, release: Release, first: tuple[str, Features], second: tuple[str, Features]) -> bool:
    """Whether two statements give the same figure on every population of the question. A
    statement that fails on one counts as a difference."""
    try:
        for details, parents in populations(question, release, (first[1], second[1])):
            if execute(first[0], release, details, parents) != execute(second[0], release, details, parents):
                return False
    except (sqlite3.Error, ValueError, TypeError):
        return False
    return True
