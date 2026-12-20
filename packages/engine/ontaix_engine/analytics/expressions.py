"""Small, typed expressions for event calculations. No identifiers or SQL from a model."""

from __future__ import annotations

from dataclasses import dataclass

from ontaix_engine.analytics.contracts import EventRelease


def require(condition: bool) -> None:
    if not condition:
        raise ValueError("Invalid or unauthorized calculation")


@dataclass(frozen=True)
class Term:
    sql: str
    kind: str
    label: str
    empty_zero: bool = False

    def expect(self, *kinds: str) -> Term:
        require(self.kind in kinds)
        return self


def unpack(item: object) -> tuple[str, list]:
    if not isinstance(item, list) or not item or not isinstance(item[0], str):
        raise ValueError("Expected an operation")
    return item[0], item[1:]


COMPARISONS = {"eq": "=", "ne": "<>", "lt": "<", "gt": ">", "le": "<=", "ge": ">="}
SYMBOLS = {"add": "+", "sub": "-", "mul": "*"}
NUMERIC = ("number", "count")


class Expressions:
    def __init__(self, release: EventRelease) -> None:
        self.release = release
        self.values: list[str | int] = []
        self.fields: dict[str, Term] = {}
        self.states = {code: name for name, code in release.states}

    def bind(self, value: str | int) -> str:
        self.values.append(value)
        return f":arg{len(self.values) - 1}"

    def field(self, name: object) -> Term:
        if not isinstance(name, str) or name not in self.fields:
            raise ValueError("Unknown or unavailable field")
        return self.fields[name]

    def expr(self, item: object) -> Term:
        if isinstance(item, str):
            return self.field(item)
        if isinstance(item, bool):
            return Term("TRUE" if item else "FALSE", "bool", str(item).lower())
        if isinstance(item, int):
            require(abs(item) <= 2**63 - 1)
            return Term(self.bind(item), "number", str(item))
        op, args = unpack(item)
        if op in ("state", "place"):
            require(len(args) == 1 and isinstance(args[0], str))
            code = args[0]
            if op == "state":
                require(code in self.states)
                return Term(self.bind(code), "state", self.states[code])
            require(code in self.release.permitted_areas)
            return Term(self.bind(code), "place", code)
        if op == "exact":
            require(len(args) == 2 and args[0] == "note" and isinstance(args[1], str))
            note = self.field("note").sql
            phrase = args[1]
            require(len(phrase) <= 128 and "\x00" not in phrase)
            return Term(
                f"COALESCE({note} = {self.bind(phrase)}, FALSE)",
                "bool",
                f"note equals the complete text {phrase!r}",
            )
        if op == "contains":
            require(len(args) == 2 and args[0] == "note" and isinstance(args[1], str))
            note = self.field("note").sql
            phrase = args[1]
            require(0 < len(phrase) <= 128 and "\x00" not in phrase)
            return Term(
                f"(STRPOS(COALESCE({note}, ''), {self.bind(phrase)}) > 0)",
                "bool",
                f"note contains the exact text {phrase!r}",
            )
        if op in ("and", "or"):
            require(2 <= len(args) <= 8)
            predicates = [self.expr(a).expect("bool") for a in args]
            joined = f" {op.upper()} ".join(p.sql for p in predicates)
            label = f" {op} ".join(p.label for p in predicates)
            return Term(f"({joined})", "bool", f"({label})")
        if op == "if":
            require(len(args) in (2, 3))
            test = self.expr(args[0]).expect("bool")
            yes = self.expr(args[1])
            no = self.expr(args[2]) if len(args) == 3 else Term("NULL", yes.kind, "null")
            require(yes.kind == no.kind or (yes.kind in NUMERIC and no.kind in NUMERIC))
            return Term(
                f"(CASE WHEN {test.sql} THEN {yes.sql} ELSE {no.sql} END)",
                "number" if yes.kind in NUMERIC else yes.kind,
                f"(if {test.label}, use {yes.label}, otherwise {no.label})",
            )
        if op in ("not", "null", "weekday", "month", "pairs"):
            require(len(args) == 1)
            val = self.expr(args[0])
            if op == "not":
                val.expect("bool")
                return Term(f"(NOT {val.sql})", "bool", f"not ({val.label})")
            if op == "null":
                return Term(f"({val.sql} IS NULL)", "bool", f"{val.label} is null")
            if op == "pairs":
                val.expect("count")
                require(isinstance(args[0], str))
                return Term(
                    f"(({val.sql} * ({val.sql} - 1)) / 2)", "number", f"unordered pairs from {val.label}"
                )
            val.expect("date")
            if op == "weekday":
                return Term(f"DAY_OF_WEEK({val.sql})", "number", f"weekday of {val.label} (Monday is 1)")
            return Term(f"DATE_TRUNC('month', {val.sql})", "date", f"calendar month of {val.label}")
        require(len(args) == 2)
        left = self.expr(args[0])
        right = self.expr(args[1])
        if op == "days":
            left.expect("date")
            right.expect("date")
            return Term(
                f"DATE_DIFF('day', {left.sql}, {right.sql})",
                "number",
                f"days from {left.label} to {right.label}",
            )
        if op in COMPARISONS:
            require(left.kind == right.kind or (left.kind in NUMERIC and right.kind in NUMERIC))
            require(op in ("eq", "ne") or left.kind in (*NUMERIC, "date", "id", "entity"))
            sign, kind = COMPARISONS[op], "bool"
        else:
            require(op in SYMBOLS)
            left.expect(*NUMERIC)
            right.expect(*NUMERIC)
            sign, kind = SYMBOLS[op], "number"
        return Term(f"({left.sql} {sign} {right.sql})", kind, f"({left.label} {sign} {right.label})")

    def aggregate(self, item: object, *, window: bool = False, final: bool = False) -> Term:
        op, args = unpack(item)
        if op == "count":
            require(not args)
            return Term("COUNT(*)", "count", "row count")
        require(len(args) == 1)
        val = self.expr(args[0])
        if op == "count_if":
            val.expect("bool")
            return Term(f"COUNT(CASE WHEN {val.sql} THEN 1 END)", "count", f"count where {val.label}")
        if op == "distinct":
            require(not window)
            return Term(f"COUNT(DISTINCT {val.sql})", "count", f"distinct count of {val.label}")
        if op == "sum":
            val.expect(*NUMERIC)
            return Term(f"SUM({val.sql})", "number", f"sum of {val.label}", empty_zero=True)
        require(not final and op in ("min", "max"))
        val.expect(*NUMERIC, "id", "entity", "date", "place", "state")
        return Term(f"{op.upper()}({val.sql})", val.kind, f"{op} of {val.label}")
