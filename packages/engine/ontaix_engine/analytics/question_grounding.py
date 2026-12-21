"""Review-only English proposals grounded in a trusted, release-specific vocabulary."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Self

from pydantic import Field, model_validator

from ontaix_engine.analytics.business_query import (
    Access,
    Binding,
    Checked,
    Filter,
    Key,
    Period,
    Selection,
    authorize,
    unique,
)
from ontaix_engine.analytics.explicit_query import Wording, phrase
from ontaix_engine.analytics.question_calendar import MONTH_NAMES, Words, interval

_NUMBERS = {n: i for i, n in enumerate("one two three four five six seven eight nine ten".split(), 1)}
_RESERVED = (
    frozenset(
        (
            "for by where with and or is from to through between during on show top per except excluding "
            "without at across within grouped broken combined highest lowest daily before after until"
        ).split()
    )
    | MONTH_NAMES
)


class Clarify(ValueError):
    """No complete, authorized reading of this question."""


class English(Checked):
    """Trusted synonyms belong to one approved vocabulary. Never derive them from a question."""

    wording: Wording
    aliases: tuple[tuple[Key, str], ...] = Field(default=(), max_length=512)
    count_fields: tuple[tuple[Key, str], ...] = Field(default=(), max_length=128)

    standalone: tuple[Key, ...] = Field(default=(), max_length=128)

    @model_validator(mode="after")
    def distinct(self) -> Self:
        base = self.wording.metrics + self.wording.dimensions
        keys = {k for k, _ in base}
        unique(key for key, _ in self.count_fields)
        for key, label in self.count_fields:
            if key not in dict(self.wording.metrics) or not re.fullmatch(
                r"[A-Za-z][A-Za-z0-9]*( [A-Za-z0-9]+)*", label
            ):
                raise ValueError("Invalid counted field")
        all_names = base + self.aliases + self.count_fields
        unique(name.lower() for _, name in all_names)
        names = {name.lower(): k for k, name in all_names}
        members = {c.lower() for _, codes in self.wording.members for c in codes}
        starts = {n.split()[0] for n in names}
        unique(self.standalone)
        code_counts = Counter(c for _, codes in self.wording.members for c in codes)
        for key in self.standalone:
            items = dict(self.wording.members).get(key)
            if not items or any(
                code_counts[c] != 1
                or not re.fullmatch(r"[A-Z][A-Z0-9_-]+", c)
                or c.lower() in starts | _RESERVED | {"the", "in", "all", "each", "only"}
                for c in items
            ):
                raise ValueError("Ambiguous standalone member")
        metrics = {k for k, _ in self.wording.metrics}
        for key, name in all_names:
            parts = name.lower().split()
            if name.lower().startswith(
                ("give me ", "can i see ", "break down ", "how many ", "count of records with ")
            ):
                raise ValueError("Name uses a question prefix")
            if (
                key not in keys
                or len(name) > 120
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*( [A-Za-z0-9]+)*", name)
            ):
                raise ValueError("Invalid vocabulary entry")
            if set(parts) & _RESERVED or parts[0] in {
                "the",
                "which",
                "what",
                "how",
                "in",
                "list",
                "rank",
                "please",
                "records",
                "rows",
            }:
                raise ValueError("Name contains a clause")
            # Only a final unit may follow "in". It cannot name a field, scope or period.
            if "in" in parts and (
                key not in metrics
                or parts.index("in") != len(parts) - 2
                or not parts[-1].isalpha()
                or parts[-1] in starts
                or parts[-1] in members
            ):
                raise ValueError("Ambiguous unit suffix")
            for i in range(1, len(parts)):
                other = names.get(" ".join(parts[:i]))
                if other is not None and other != key:
                    raise ValueError("Overlapping names")
        return self


@dataclass(frozen=True)
class Suggestion:
    selection: Selection
    review: str


def _tokens(text: str) -> Words:
    if not isinstance(text, str) or not text.isascii() or not 1 <= len(text) <= 2000:
        raise ValueError
    text = re.sub(r"[?.]$", "", text.strip())
    if text.count(".") > 1 or ("." in text and ". " not in text):
        raise ValueError
    if not re.fullmatch(r"[A-Za-z0-9_,. \t\r\n-]+", text):
        raise ValueError
    words = tuple(text.replace(",", " , ").replace(".", " . ").split())
    if not 1 <= len(words) <= 160:
        raise ValueError
    return words


class _Reader:
    """Only advance past a complete clause. All state belongs to this single request."""

    def __init__(self, question: str, b: Binding, a: Access, v: English):
        self.words = _tokens(question)
        labels = v.wording
        if (labels.tenant, labels.source, labels.revision) != (b.tenant, b.source, b.revision):
            raise ValueError
        self.names = {tuple(n.lower().split()): k for k, n in labels.metrics + labels.dimensions + v.aliases}
        self.metrics = {m.key: m.operation for m in b.metrics if m.key in a.allowed_metrics}
        self.count_fields = {tuple(label.lower().split()): k for k, label in v.count_fields}
        self.dimensions = set(a.allowed_dimensions)
        self.dates = [d.key for d in b.dimensions if d.kind == "date"]
        self.codes = {k: set(codes) for k, codes in labels.members if k in self.dimensions}
        for restriction in a.scope:
            if restriction.key in self.codes:
                self.codes[restriction.key].intersection_update(restriction.members)
        self.standalone = {code: key for key in v.standalone for code in self.codes.get(key, ())}
        self.whole = False
        self.groups: tuple[str, ...] = ()
        self.filters: list[Filter] = []
        self.period: Period | None = None
        self.top: int | None = None
        self.combined: set[str] = set()
        self.all_across: set[str] = set()
        self.nested = False
        self.combine_total = False
        self.alternatives = False
        self.per_group = False

    def take(self, *phrases: str) -> bool:
        for text in phrases:
            n = len(text.split())
            if tuple(w.lower() for w in self.words[:n]) == tuple(text.split()):
                self.words = self.words[n:]
                return True
        return False

    def name(self) -> str:
        # Match against the entire release before checking permission. A hidden
        # longer term must never silently become an allowed shorter one.
        tokens = tuple(w.lower() for w in self.words[:60])
        for length in range(len(tokens), 0, -1):
            if key := self.names.get(tokens[:length]):
                self.words = self.words[length:]
                return key
        raise ValueError

    def dimension(self) -> str:
        key = self.name()
        if key not in self.dimensions:
            raise ValueError
        return key

    def grouping(self, *, extend: bool = False):
        if self.groups and not extend:
            raise ValueError
        keys = [self.dimension()]
        while self.take("and"):
            keys.append(self.dimension())
        if self.groups:
            self.nested = True
        self.groups += tuple(keys)

    def limit(self):
        if self.top is not None or not self.words:
            raise ValueError
        amount = self.words[0].lower()
        self.words = self.words[1:]
        if amount in _NUMBERS:
            self.top = _NUMBERS[amount]
        elif re.fullmatch(r"[1-9][0-9]{0,2}", amount):
            self.top = int(amount)
        else:
            raise ValueError

    def calendar(self) -> bool:
        part = interval(self.words)
        if part is None:
            return False
        if self.period or len(self.dates) != 1 or self.dates[0] not in self.dimensions:
            raise ValueError
        start, end, self.words = part
        self.period = Period(key=self.dates[0], start=start, end=end)
        if part and start != end:
            self.take(", inclusive")
        return True

    def code(self, key: str) -> str:
        if not self.words or self.words[0] not in self.codes.get(key, ()):
            raise ValueError
        value = self.words[0]
        self.words = self.words[1:]
        return value

    def condition(self, where: bool):
        if self.alternatives:
            raise ValueError
        if not where and self.words and self.words[0] in self.standalone:
            key = self.standalone[self.words[0]]
            self.filters.append(Filter(key=key, members=(self.code(key),)))
            return
        if not where and self.take("the"):
            if not self.words:
                raise ValueError
            value = self.words[0]
            self.words = self.words[1:]
            key = self.dimension()
            if value not in self.codes.get(key, ()):
                raise ValueError
            self.filters.append(Filter(key=key, members=(value,)))
            return
        while True:
            key = self.dimension()
            copula = self.take("is")
            if where and not copula:
                raise ValueError
            values = [self.code(key)]
            if self.take("or"):
                self.alternatives = True
                values.append(self.code(key))
                while self.take("or"):
                    values.append(self.code(key))
            elif not copula:
                while self.take("and"):
                    values.append(self.code(key))
            self.filters.append(Filter(key=key, members=tuple(values)))
            if len(values) > 1 and not copula and self.take("combined"):
                self.combined.add(key)
            if not (where and len(values) == 1 and self.take("and")):
                break

    def ranking(self, *, which: bool = False, rank: bool = False):
        top = self.take("top")
        if not (which or rank or top):
            return
        if self.groups or which and top:
            raise ValueError
        self.limit()
        self.grouping()
        if self.take("pairs") and len(self.groups) != 2:
            raise ValueError
        if not self.calendar() and self.take("in", "for", "at"):
            self.condition(False)
        marks = (
            ("by",)
            if top
            else ("had the highest", "had the most", "have the highest")
            if which
            else ("with the highest",)
        )
        if not self.take(*marks):
            raise ValueError

    def count_field(self) -> str:
        for words, key in self.count_fields.items():
            if tuple(w.lower() for w in self.words[: len(words)]) == words:
                if self.metrics.get(key) != "count":
                    raise ValueError
                self.words = self.words[len(words) :]
                return key
        raise ValueError

    def counted_rows(self) -> str:
        if self.take("in", "for", "at"):
            self.condition(False)
        if not self.take("have", "had"):
            raise ValueError
        if self.take("a nonblank value in the"):
            key = self.count_field()
            if not self.take("column", "field"):
                raise ValueError
        elif self.take("a nonblank"):
            key = self.count_field()
            if not self.take("field", "column"):
                raise ValueError
        elif self.take("the"):
            key = self.count_field()
            if not self.take("field filled in", "column filled in"):
                raise ValueError
        else:
            raise ValueError
        return key

    def head(self) -> str:
        count = self.take("how many")
        if count and self.take("records", "rows"):
            return self.counted_rows()
        if not count:
            rank = self.take("rank")
            if not rank:
                self.take(
                    "show me",
                    "show",
                    "give me",
                    "what were",
                    "what was",
                    "what is",
                    "what are",
                    "list",
                    "can i see",
                )
            self.take("the")
            self.ranking(which=not rank and self.take("which"), rank=rank)
            self.combine_total = self.take("combined")
            if self.take("a daily", "daily"):
                if len(self.dates) != 1 or self.dates[0] not in self.dimensions or self.top:
                    raise ValueError
                self.groups += (self.dates[0],)
            if self.take("count of records with nonblank", "count of rows with nonblank"):
                return self.count_field()
        metric = self.name()
        if metric not in self.metrics or count and self.metrics[metric] != "count":
            raise ValueError
        if count:
            self.take("were there", "are there", "were recorded")
        return metric

    def tail(self, leading_group: bool):
        if self.calendar():
            if self.words and self.take(",") and not self.words:
                raise ValueError
        elif self.take(", broken down by"):
            parent = self.groups
            self.grouping(extend=True)
            if len(parent) != 1 or not self.take("within each") or self.dimension() != parent[0]:
                raise ValueError
        elif self.take("for each", "in each", "per"):
            self.per_group = True
            self.grouping(extend=leading_group)
        elif self.take("by", "grouped by", "broken down by"):
            self.grouping(extend=leading_group)
        elif self.take("across all"):
            key = self.dimension()
            if key in self.all_across:
                raise ValueError
            self.all_across.add(key)
        elif self.take("where"):
            self.condition(True)
        elif self.take("for", "in", "at", "with"):
            self.condition(False)
        elif self.take("top"):
            self.limit()
            if self.words:
                raise ValueError
        else:
            raise ValueError

    def followup(self):
        if self.take("include only"):
            self.condition(False)
            while self.take("in", "at"):
                self.condition(False)
        elif self.take("break ties by") and self.top is not None and len(self.groups) == 1:
            if self.take("earliest date"):
                if self.dates != list(self.groups):
                    raise ValueError
            else:
                key = self.dimension()
                if key != self.groups[0] or key in self.dates:
                    raise ValueError
                self.take("code")
                if not self.take("in ascending order"):
                    raise ValueError
        else:
            raise ValueError
        if self.words:
            raise ValueError

    def read(self) -> Selection:
        self.take("please")
        leading = self.calendar()
        if not leading and self.take("across all"):
            if self.take("records", "rows"):
                self.whole = True
            else:
                self.all_across.add(self.dimension())
            leading = True
        leading_group = False
        if not leading and self.take("for each"):
            self.grouping()
            self.calendar()
            leading_group = True
            self.per_group = True
            leading = True
        if leading and not self.take(","):
            raise ValueError
        breakdown = self.take("break down")
        metric = self.head()
        while self.words:
            if self.take("."):
                self.followup()
                break
            self.tail(leading_group)
            leading_group = False
        if (breakdown and not self.groups) or ((self.nested or self.per_group) and self.top is not None):
            raise ValueError
        if self.whole and (self.groups or self.filters or self.period):
            raise ValueError
        if self.combine_total and self.groups:
            raise ValueError
        if self.combined.intersection(self.groups):
            raise ValueError
        filtered = {f.key for f in self.filters}
        if self.period:
            filtered.add(self.period.key)
        if self.all_across.intersection(filtered.union(self.groups)):
            raise ValueError
        return Selection(
            metric=metric, group_by=self.groups, filters=tuple(self.filters), period=self.period, top=self.top
        )


def suggest(question: str, binding: Binding, access: Access, english: English) -> Suggestion:
    b, a = Binding.model_validate(binding), Access.model_validate(access)
    authorize(b, a)
    v = English.model_validate(english)
    try:
        s = _Reader(question, b, a, v).read()
        return Suggestion(s, phrase(s, b, a, v.wording))
    except ValueError:
        raise Clarify("Please clarify the measure, grouping, conditions, dates or ranking") from None
