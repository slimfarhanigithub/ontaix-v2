"""Adapt bound parameters to the isolated HTTP trial without Python string interpolation."""

from __future__ import annotations

import sqlglot
from sqlglot import exp

from ontaix_engine.analytics import Prepared
from trial.postgres_load import _check


def materialize(q: Prepared) -> str:
    tree = sqlglot.parse_one(q.sql, read="trino")
    operands = [x for x in tree.walk(bfs=False) if isinstance(x, exp.Placeholder)]
    for node, value in zip(operands, q.parameters, strict=True):
        _check(type(value) in (str, int))
        node.replace(exp.convert(value))
    return tree.sql(dialect="trino")
