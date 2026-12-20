"""Adapt bound parameters to the isolated HTTP trial without Python string interpolation."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.tokenizer_core import TokenType

from ontaix_engine.analytics import Prepared
from trial.postgres_load import _check


def materialize(q: Prepared) -> str:
    # SQLGlot can normalize the child order (for example DATE_DIFF). Preserve
    # lexical positions before parsing and use the AST only to insert values.
    tokens = sqlglot.tokenize(q.sql, read="trino")
    slots = [token for token in tokens if token.token_type == TokenType.PLACEHOLDER]
    parts = []
    values = {}
    start = 0
    for i, (token, value) in enumerate(zip(slots, q.parameters, strict=True)):
        _check(token.text == "?" and type(value) in (str, int))
        name = f"p{i}"
        parts.extend((q.sql[start : token.start], ":" + name))
        values[name] = value
        start = token.end + 1
    parts.append(q.sql[start:])
    tree = sqlglot.parse_one("".join(parts), read="trino")
    for node in list(tree.find_all(exp.Placeholder)):
        _check(node.name in values)
        node.replace(exp.convert(values.pop(node.name)))
    _check(not values)
    return tree.sql(dialect="trino")
