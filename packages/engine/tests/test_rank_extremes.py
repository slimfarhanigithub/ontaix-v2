"""Check the arithmetic in the emitted Trino comparator without running a database."""

import operator
from fractions import Fraction
from random import Random

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.wide_ranking import compile_wide_rank
from trial.integer_requests import binding
from trial.rank_controls import AREA

BASE = 10**19
MAX = 10**38 - 1
DECIMAL = exp.DataType.build("DECIMAL")
OPS = {
    exp.Add: operator.add,
    exp.Sub: operator.sub,
    exp.Mul: operator.mul,
    exp.GT: operator.gt,
    exp.LT: operator.lt,
    exp.EQ: operator.eq,
}


def _eval(node, fields):
    """Evaluate just the generated expression forms. Check every arithmetic result."""
    node = node.unnest()
    kind = type(node)
    if kind is exp.Column:
        return fields[node.name]
    if kind is exp.Dot:
        return fields[node.this.name][node.expression.name]
    if kind is exp.Literal:
        assert node.is_int
        return int(node.this)
    if kind is exp.Cast:
        assert node.to == DECIMAL and node.this.is_string and int(node.this.this) == BASE
        return BASE
    if kind is exp.Neg:
        argument = _eval(node.this, fields)
        assert type(argument) is int
        return -argument
    if kind is exp.Case:
        for branch in node.args["ifs"]:
            if _eval(branch.this, fields):
                return _eval(branch.args["true"], fields)
        return _eval(node.args["default"], fields)
    if kind is exp.Struct:
        top, mid, low, key = (_eval(x, fields) for x in node.expressions)
        assert abs(top) <= MAX and abs(mid) < BASE and abs(low) < BASE
        fields["products"].append((top * BASE + mid) * BASE + low)
        return top, mid, low, key
    x, y = _eval(node.this, fields), _eval(node.expression, fields)
    if kind is exp.Mod:
        # Trino's remainder has the sign of the dividend.
        result = -(abs(x) % y) if x < 0 else x % y
    elif kind is exp.Div:
        assert y == BASE and x % y == 0
        result = x // y
    else:
        result = OPS[kind](x, y)
    assert abs(result) <= MAX
    return result


def _pairs():
    yield 0, MAX, 0, 1
    yield -MAX, MAX, MAX, MAX
    yield 0, 1, -1, MAX
    for sign in (-1, 1):
        # The first two cross products have 76 digits and differ by one.
        yield sign * (MAX - 1), MAX, sign * (MAX - 2), MAX - 1
        yield sign * MAX, MAX, sign, 1
        yield sign * (2 * BASE - 1), 2 * BASE - 1, sign * (2 * BASE - 1), 2 * BASE - 1
        yield sign * BASE, BASE - 1, sign * (BASE + 1), BASE
        yield sign * (MAX - 1), MAX - 3, sign * ((MAX - 1) // 2), (MAX - 3) // 2
    rng = Random(2319)
    for _ in range(50):
        yield rng.randint(-MAX, MAX), rng.randint(1, MAX), rng.randint(-MAX, MAX), rng.randint(1, MAX)


@pytest.mark.parametrize("best", ["min", "max"])
@pytest.mark.parametrize("tie", ["first", "last"])
def test_generated_comparator(best, tie):
    sql = compile_wide_rank(dict(AREA, best=best, tie=tie), binding(40))
    tree = sqlglot.parse_one(sql, read="trino")
    (aggregate,) = tree.find_all(exp.ArrayAgg)
    (compare,) = tree.find_all(exp.Lambda)
    assert [arg.name for arg in compare.expressions] == ["a", "b"]
    cast = aggregate.this
    assert cast.to == exp.DataType.build(
        "ROW(place_key VARCHAR, nh DECIMAL(38,0), nl DECIMAL(38,0), "
        "dh DECIMAL(38,0), dl DECIMAL(38,0), amount DECIMAL(38,0))",
        dialect="trino",
    )
    names = [x.name for x in cast.to.expressions]

    def split(k, n, d):
        fields = dict(place_key=k, total_n=n, total_d=d, amount=-MAX)
        parts = (_eval(x, fields) for x in cast.this.expressions)
        row = dict(zip(names, parts, strict=True))
        for name in ("nh", "nl", "dh", "dl"):
            limb = row[name]
            assert type(limb) is int and abs(limb) < BASE
        return row

    for n, d, m, e in _pairs():
        a, b = split("A", n, d), split("Z", m, e)
        left, right = Fraction(n, d), Fraction(m, e)
        wins = (left > right) if best == "max" else (left < right)
        if left == right:
            wins = tie == "first"
        want = -1 if wins else 1
        products = []
        assert _eval(compare.this, dict(a=a, b=a, products=products)) == 0
        assert _eval(compare.this, dict(a=a, b=b, products=products)) == want
        assert _eval(compare.this, dict(a=b, b=a, products=products)) == -want
        assert products == [n * e, m * d, m * d, n * e]
