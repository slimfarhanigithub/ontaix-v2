"""A small backtracking matcher of token patterns for the staged reader. Pure.

A pattern is written as words separated by spaces:

    word            one plain word (never a release term)
    a|b|c           one of several plain words
    $KIND           one token of that kind, kept under the lower-case kind name
    $name:KIND      the same, kept under `name`
    <rule>          a named rule, its value kept under the rule name
    <name:rule>     the same, kept under `name`
    ( x y | z )     a group of alternatives
    x? x* x+        optional, any number, one or more (after a word, a token, a rule or a group)

`$NUM` also accepts a number written as a word ("two"). A rule has a pattern and an action; the
action receives what the pattern kept and returns the rule's value, or None to refuse that way of
matching. Every way a pattern can match is followed, so a caller sees every reading of a token
run. Work is bounded: a run that needs more than MAX_WORK steps raises ValueError.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from trial.span_staged_terms import NUM, WORD, Tok

MAX_WORK = 400_000
MAX_RESULTS = 64

Caps = tuple[tuple[str, object], ...]


class Kept:
    """What one pattern kept, by name."""

    def __init__(self, caps: Caps):
        self.caps = caps

    def all(self, name: str) -> list:
        return [v for k, v in self.caps if k == name]

    def has(self, name: str) -> bool:
        return any(k == name for k, _ in self.caps)

    def one(self, name: str) -> object:
        found = self.all(name)
        if len(found) != 1:
            raise ValueError("Expected one kept value")
        return found[0]

    def get(self, name: str, default: Any = None) -> Any:
        found = self.all(name)
        return found[0] if len(found) == 1 else default


@dataclass(frozen=True)
class _Node:
    kind: str  # lit, tok, rule, seq, alt, opt, star, plus
    words: frozenset[str] = frozenset()
    name: str = ""
    target: str = ""
    parts: tuple[_Node, ...] = ()


_ITEM = re.compile(r"\(|\)|\||[^\s()|]+(?:\|[^\s()|]+)*")


def _compile(pattern: str) -> _Node:
    items = _ITEM.findall(pattern)
    pos = 0

    def alts() -> _Node:
        nonlocal pos
        options = [seq()]
        while pos < len(items) and items[pos] == "|":
            pos += 1
            options.append(seq())
        return options[0] if len(options) == 1 else _Node("alt", parts=tuple(options))

    def seq() -> _Node:
        nonlocal pos
        parts: list[_Node] = []
        compact = False
        while pos < len(items) and items[pos] not in (")", "|"):
            compact = compact or "|" in items[pos]
            parts.append(item())
        if compact and len(parts) > 1:
            # "a|b" stands alone in its group, so a phrase of several words is never cut by mistake.
            raise ValueError("A compact alternation must be alone in its group: " + pattern)
        return parts[0] if len(parts) == 1 else _Node("seq", parts=tuple(parts))

    def item() -> _Node:
        nonlocal pos
        raw = items[pos]
        pos += 1
        suffix = ""
        if raw == "(":
            node = alts()
            if pos >= len(items) or items[pos] != ")":
                raise ValueError("Unclosed group in a pattern")
            pos += 1
            # A suffix after a group is its own item: ")?" is written ") ?" by the tokenizer.
            if pos < len(items) and items[pos] in ("?", "*", "+"):
                suffix = items[pos]
                pos += 1
        else:
            if len(raw) > 1 and raw[-1] in "?*+" and raw not in (">=", "<="):
                raw, suffix = raw[:-1], raw[-1]
            if raw.startswith("$"):
                name, _, kind = raw[1:].rpartition(":")
                node = _Node("tok", name=name or kind.lower(), target=kind)
            elif raw.startswith("<") and raw.endswith(">"):
                name, _, rule = raw[1:-1].rpartition(":")
                node = _Node("rule", name=name or rule, target=rule)
            else:
                node = _Node("lit", words=frozenset(raw.split("|")))
        if suffix:
            node = _Node({"?": "opt", "*": "star", "+": "plus"}[suffix], parts=(node,))
        return node

    out = alts()
    if pos != len(items):
        raise ValueError("Unbalanced pattern")
    return out


class Grammar:
    """Named rules: each a pattern and an action on what the pattern kept."""

    def __init__(self) -> None:
        self.rules: dict[str, tuple[_Node, Callable[[Kept], object] | None]] = {}

    def rule(self, name: str, pattern: str, action: Callable[[Kept], object] | None = None) -> None:
        # ")?" and the like: split the suffix from the bracket so the tokenizer sees both.
        spaced = re.sub(r"\)([?*+])", r") \1", pattern)
        self.rules[name] = (_compile(spaced), action)

    def check(self) -> None:
        """Every rule a pattern names exists."""

        def visit(node: _Node) -> None:
            if node.kind == "rule" and node.target not in self.rules:
                raise ValueError("Unknown rule " + node.target)
            for part in node.parts:
                visit(part)

        for node, _ in self.rules.values():
            visit(node)


class Matcher:
    """Every reading of one token run by one grammar."""

    def __init__(self, grammar: Grammar, tokens: tuple[Tok, ...]):
        self.g = grammar
        self.t = tokens
        self.memo: dict[tuple[int, int], tuple[tuple[int, Caps], ...]] = {}
        self.rule_memo: dict[tuple[str, int], tuple[tuple[int, object], ...]] = {}
        self.active: set[tuple[str, int]] = set()
        self.work = 0

    def parse(self, rule: str) -> list[object]:
        """The distinct values of a rule that reads the whole run."""
        out: list[object] = []
        for end, value in self._rule(rule, 0):
            if end == len(self.t) and value not in out:
                out.append(value)
                if len(out) > MAX_RESULTS:
                    raise ValueError("Too many readings")
        return out

    def _rule(self, name: str, i: int) -> tuple[tuple[int, object], ...]:
        key = (name, i)
        if key in self.rule_memo:
            return self.rule_memo[key]
        if key in self.active:
            return ()  # a rule that needs itself at the same place reads nothing more there
        self.active.add(key)
        node, action = self.g.rules[name]
        found: list[tuple[int, object]] = []
        for end, caps in self._run(node, i):
            value: object = caps if action is None else action(Kept(caps))
            if value is None:
                continue
            if (end, value) not in found:
                found.append((end, value))
        self.active.discard(key)
        self.rule_memo[key] = tuple(found)
        return self.rule_memo[key]

    def _run(self, node: _Node, i: int) -> tuple[tuple[int, Caps], ...]:
        key = (id(node), i)
        if key in self.memo:
            return self.memo[key]
        self.work += 1
        if self.work > MAX_WORK:
            raise ValueError("Sentence too complex")
        out: list[tuple[int, Caps]] = []

        def add(end: int, caps: Caps) -> None:
            if (end, caps) not in out:
                out.append((end, caps))

        kind = node.kind
        tok = self.t[i] if i < len(self.t) else None
        if kind == "lit":
            if tok is not None and tok.kind in (WORD, "p", NUM) and tok.text in node.words:
                add(i + 1, ())
        elif kind == "tok":
            if tok is not None:
                if tok.kind == node.target:
                    add(i + 1, ((node.name, tok.value if tok.value is not None else tok.text),))
                elif node.target == NUM and tok.kind == WORD and isinstance(tok.value, int):
                    add(i + 1, ((node.name, tok.value),))
        elif kind == "rule":
            for end, value in self._rule(node.target, i):
                add(end, ((node.name, value),))
        elif kind == "alt":
            for part in node.parts:
                for end, caps in self._run(part, i):
                    add(end, caps)
        elif kind == "seq":
            states: list[tuple[int, Caps]] = [(i, ())]
            for part in node.parts:
                nxt: list[tuple[int, Caps]] = []
                for at, caps in states:
                    for end, more in self._run(part, at):
                        if (end, caps + more) not in nxt:
                            nxt.append((end, caps + more))
                states = nxt
                if not states:
                    break
            for end, caps in states:
                add(end, caps)
        elif kind == "opt":
            add(i, ())
            for end, caps in self._run(node.parts[0], i):
                add(end, caps)
        else:  # star, plus
            frontier: list[tuple[int, Caps]] = [(i, ())]
            if kind == "star":
                add(i, ())
            seen: set[tuple[int, Caps]] = {(i, ())}
            while frontier:
                at, caps = frontier.pop()
                for end, more in self._run(node.parts[0], at):
                    if end == at:
                        continue  # an empty repetition adds nothing
                    state = (end, caps + more)
                    if state not in seen:
                        seen.add(state)
                        add(*state)
                        frontier.append(state)
        self.memo[key] = tuple(out)
        return self.memo[key]
