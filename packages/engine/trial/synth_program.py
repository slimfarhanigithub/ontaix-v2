"""Parse one compact synthesis program into a closed tree. Pure: no release, no model, no data.

The language has no literal number, name, field outside a closed list, or
text. Released values and written integers are referenced only as the
numbered meanings pN and nN of the grounded question.

    program := stage (";" stage)*
    stage   := "keep" row
             | "rank" ("first"|"last") ["overall"] [row]
             | "group" key ["+" key]
             | "qualify" test ("and" test)*
             | "report" result
    row     := term (("and"|"or") term)*          one joiner per level
    term    := ["not"] atom
    atom    := "(" row ")" | pN | nN "(" ("units"|"cents") ")"
             | "day" cmp ("first"|"last") "(" [row] ")"
               [opt-in only: "within" nN ["to" nN]]
             | opt-in only: "day" cmp "opened" ["within" nN ["to" nN]]
    key     := "entity" | "day" | "area"
    test    := ("any"|"none"|"all") "(" row ")" | nN "(" (measure|"budget") ")"
             | ["not"] pN | measure cmp (measure|"budget")
    measure := "rows" ["(" row ")"] | "sum" "(" ("units"|"cents") ["," row] ")"
             | "distinct" "(" ("day"|"area"|"entity") ["," row] ")"
    result  := "groups" | "budget" | ("max"|"min") "(" measure ")"
             | measure ["-" (measure|"budget")]
    cmp     := ">" | "<" | ">=" | "<=" | "=" | "!="

Stages appear in the order keep..., rank, keep..., group, qualify, report.
Only report is required and it is always last.

Tree nodes are tuples:
    row      ("p", i) | ("n", i, field) | ("day", op, which, row | None)
             | ("not", row) | ("and", rows) | ("or", rows)
    measure  ("rows", row | None) | ("sum", field, row | None) | ("distinct", field, row | None)
    test     ("any" | "none" | "all", row) | ("bound", i, measure | "budget")
             | ("parent", i, negated) | ("cmp", op, measure, measure | "budget")
    result   ("groups",) | ("budget",) | ("max" | "min", measure)
             | ("value", measure, measure | "budget" | None)
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require

MAX_TEXT = 240
MAX_LEXEMES = 96
MAX_DEPTH = 4
CHARS = r"[a-z0-9 ;,()<>=!+-]+"
PATTERN = "^" + CHARS + "$"

_LEX = re.compile(r" *(>=|<=|!=|[<>=();,+-]|[a-z]+[1-9][0-9]?|[a-z]+)")
_P = re.compile(r"p[1-9][0-9]?")
_N = re.compile(r"n[1-9][0-9]?")
CMP = {">": "gt", "<": "lt", ">=": "ge", "<=": "le", "=": "eq", "!=": "ne"}
SYMBOL = {v: k for k, v in CMP.items()}
KEYS = ("entity", "area", "day")


@dataclass(frozen=True)
class Program:
    before: tuple = ()  # keep rows before any ranking
    rank: tuple | None = None  # (which, overall, row | None)
    after: tuple = ()  # keep rows after ranking
    group: tuple[str, ...] = ()
    qualify: tuple = ()
    report: tuple = ("groups",)


def lex(text: object) -> list[str]:
    if not isinstance(text, str) or not 0 < len(text) <= MAX_TEXT or text != text.strip():
        raise ValueError("Program text out of bounds")
    if re.fullmatch(CHARS, text) is None:
        raise ValueError("Character outside the program language")
    out: list[str] = []
    i = 0
    while i < len(text):
        m = _LEX.match(text, i)
        if m is None or m.end() <= i:
            raise ValueError("Unknown lexeme")
        out.append(m[1])
        i = m.end()
    require(0 < len(out) <= MAX_LEXEMES)
    return out


class _Parser:
    def __init__(self, lexemes: list[str], windows: bool = False):
        self.t = lexemes
        self.i = 0
        self.windows = windows

    def peek(self) -> str | None:
        return self.t[self.i] if self.i < len(self.t) else None

    def next(self) -> str:
        require(self.i < len(self.t))
        self.i += 1
        return self.t[self.i - 1]

    def take(self, *words: str) -> str:
        word = self.next()
        require(word in words)
        return word

    def cmp(self) -> str:
        return CMP[self.take(*CMP)]

    def ref(self, pattern: re.Pattern) -> int:
        word = self.next()
        require(pattern.fullmatch(word) is not None)
        return int(word[1:])

    def row(self, depth: int) -> tuple:
        require(depth <= MAX_DEPTH)
        items = [self.term(depth)]
        joiner = None
        while self.peek() in ("and", "or"):
            word = self.next()
            require(joiner in (None, word))
            joiner = word
            items.append(self.term(depth))
        require(len(items) <= 8)
        return items[0] if joiner is None else (joiner, tuple(items))

    def term(self, depth: int) -> tuple:
        if self.peek() == "not":
            self.next()
            return ("not", self.atom(depth))
        return self.atom(depth)

    def atom(self, depth: int) -> tuple:
        word = self.peek()
        if word == "(":
            self.next()
            inner = self.row(depth + 1)
            self.take(")")
            return inner
        if word == "day":
            self.next()
            op = self.cmp()
            if self.windows and self.peek() == "opened":
                # Opt-in: "day>opened [within nN [to nN]]", the row's day against its own parent's
                # opening day.
                self.next()
                limits: list[int] = []
                if self.peek() == "within":
                    self.next()
                    limits.append(self.ref(_N))
                    if self.peek() == "to":
                        self.next()
                        limits.append(self.ref(_N))
                return ("opened", op, *limits)
            which = self.take("first", "last")
            self.take("(")
            inner = None if self.peek() == ")" else self.row(depth + 1)
            self.take(")")
            if self.windows and self.peek() == "within":
                # Opt-in: "day>first(R) within nN", the days from the anchor bounded by nN, or
                # "within nA to nB", the days from the anchor between nA and nB inclusive.
                self.next()
                n = self.ref(_N)
                if self.peek() == "to":
                    self.next()
                    return ("day", op, which, inner, n, self.ref(_N))
                return ("day", op, which, inner, n)
            return ("day", op, which, inner)
        if word is not None and _N.fullmatch(word):
            n = self.ref(_N)
            self.take("(")
            field = self.take("units", "cents")
            self.take(")")
            return ("n", n, field)
        return ("p", self.ref(_P))

    def measure(self) -> tuple:
        word = self.take("rows", "sum", "distinct")
        if word == "rows":
            if self.peek() != "(":
                return ("rows", None)
            self.next()
            inner = self.row(1)
            self.take(")")
            return ("rows", inner)
        self.take("(")
        field = self.take("units", "cents") if word == "sum" else self.take(*KEYS)
        inner = None
        if self.peek() == ",":
            self.next()
            inner = self.row(1)
        self.take(")")
        return (word, field, inner)

    def other(self) -> tuple | str:
        if self.peek() == "budget":
            self.next()
            return "budget"
        return self.measure()

    def test(self) -> tuple:
        word = self.peek()
        if word in ("any", "none", "all"):
            self.next()
            self.take("(")
            inner = self.row(1)
            self.take(")")
            return (word, inner)
        if word == "not":
            self.next()
            return ("parent", self.ref(_P), True)
        if word is not None and _P.fullmatch(word):
            return ("parent", self.ref(_P), False)
        if word is not None and _N.fullmatch(word):
            n = self.ref(_N)
            self.take("(")
            bounded = self.other()
            self.take(")")
            return ("bound", n, bounded)
        left = self.measure()
        op = self.cmp()
        return ("cmp", op, left, self.other())

    def result(self) -> tuple:
        word = self.peek()
        if word in ("groups", "budget"):
            self.next()
            return (word,)
        if word in ("max", "min"):
            self.next()
            self.take("(")
            m = self.measure()
            self.take(")")
            return (word, m)
        m = self.measure()
        if self.peek() != "-":
            return ("value", m, None)
        self.next()
        return ("value", m, self.other())

    def program(self) -> Program:
        before: list = []
        after: list = []
        rank = None
        group: tuple[str, ...] = ()
        qualify: tuple = ()
        report = None
        phase = 0  # 0 before ranking, 1 after ranking, 2 grouped, 3 qualified
        while True:
            word = self.next()
            require(report is None)
            if word == "keep":
                require(phase in (0, 1))
                (before if phase == 0 else after).append(self.row(1))
            elif word == "rank":
                require(phase == 0 and rank is None)
                which = self.take("first", "last")
                overall = self.peek() == "overall"
                if overall:
                    self.next()
                cond = None if self.peek() in (";", None) else self.row(1)
                rank = (which, overall, cond)
                phase = 1
            elif word == "group":
                require(phase < 2)
                keys = [self.take(*KEYS)]
                if self.peek() == "+":
                    self.next()
                    keys.append(self.take(*KEYS))
                require(len(set(keys)) == len(keys))
                group = tuple(k for k in KEYS if k in keys)
                phase = 2
            elif word == "qualify":
                require(phase == 2)
                tests = [self.test()]
                while self.peek() == "and":
                    self.next()
                    tests.append(self.test())
                require(len(tests) <= 6)
                qualify = tuple(tests)
                phase = 3
            else:
                require(word == "report")
                report = self.result()
            if self.peek() is None:
                break
            self.take(";")
        if report is None or len(before) + len(after) > 3:
            raise ValueError("A program ends with one report")
        return Program(tuple(before), rank, tuple(after), group, qualify, report)


def parse(text: object, windows: bool = False) -> Program:
    """The tree of one program. Raises ValueError on any doubt.

    `windows` (default off) also reads "day<cmp>first(R) within nN": the row's day is after (or
    before) its entity's anchor and the days between them are bounded by the opt-in day-window
    number nN. Without it the language is exactly the established one.
    """
    return _Parser(lex(text), windows).program()


def _row(x: tuple) -> str:
    kind = x[0]
    if kind == "p":
        return f"p{x[1]}"
    if kind == "n":
        return f"n{x[1]}({x[2]})"
    if kind == "opened":
        limits = [f"n{n}" for n in x[2:]]
        window = (" within " + " to ".join(limits)) if limits else ""
        return f"day{SYMBOL[x[1]]}opened{window}"
    if kind == "day":
        match x:
            case ("day", op, which, inner):
                window = ""
            case ("day", op, which, inner, n):
                window = f" within n{n}"
            case ("day", op, which, inner, low, high):
                window = f" within n{low} to n{high}"
            case _:
                raise ValueError("A malformed day comparison")
        text = "" if inner is None else _row(inner)
        return f"day{SYMBOL[op]}{which}({text}){window}"
    if kind == "not":
        inner = _row(x[1])
        return "not " + (f"({inner})" if x[1][0] in ("and", "or") else inner)
    parts = [f"({_row(y)})" if y[0] in ("and", "or") else _row(y) for y in x[1]]
    return f" {kind} ".join(parts)


def _measure(m: tuple) -> str:
    if m[0] == "rows":
        return "rows" if m[1] is None else f"rows({_row(m[1])})"
    inner = "" if m[2] is None else "," + _row(m[2])
    return f"{m[0]}({m[1]}{inner})"


def _other(x: tuple | str) -> str:
    return x if isinstance(x, str) else _measure(x)


def _test(t: tuple) -> str:
    kind = t[0]
    if kind in ("any", "none", "all"):
        return f"{kind}({_row(t[1])})"
    if kind == "parent":
        return ("not " if t[2] else "") + f"p{t[1]}"
    if kind == "bound":
        return f"n{t[1]}({_other(t[2])})"
    return f"{_measure(t[2])}{SYMBOL[t[1]]}{_other(t[3])}"


def _result(v: tuple) -> str:
    if v[0] in ("groups", "budget"):
        return v[0]
    if v[0] in ("max", "min"):
        return f"{v[0]}({_measure(v[1])})"
    return _measure(v[1]) + ("" if v[2] is None else "-" + _other(v[2]))


def render(p: Program) -> str:
    """The canonical text of a program. render(parse(render(p))) == render(p)."""
    stages = [f"keep {_row(x)}" for x in p.before]
    if p.rank is not None:
        which, overall, cond = p.rank
        words = ["rank", which] + (["overall"] if overall else []) + ([] if cond is None else [_row(cond)])
        stages.append(" ".join(words))
    stages += [f"keep {_row(x)}" for x in p.after]
    if p.group:
        stages.append("group " + "+".join(p.group))
    if p.qualify:
        stages.append("qualify " + " and ".join(_test(t) for t in p.qualify))
    stages.append("report " + _result(p.report))
    return "; ".join(stages)
