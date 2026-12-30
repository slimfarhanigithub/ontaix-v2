"""One opt-in draft for the largest within-entity spread of unrounded area rates."""

from __future__ import annotations

import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.integer_products import draft_product_report
from ontaix_engine.analytics.precise_draft import _safe
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource


def _simple_from(s: exp.Select) -> bool:
    """Remove redundant qualifications only in a single-source SELECT."""
    f = s.args.get("from_")
    if type(f) is not exp.From or type(f.this) not in (exp.Table, exp.Subquery):
        return False
    source = f.this
    if source.alias_column_names or s.args.get("joins") or s.args.get("laterals"):
        return False
    name = source.alias_or_name
    # Visit only the expressions in this SELECT. Stop before nested scopes.
    for node in s.walk(prune=lambda x: isinstance(x, (exp.Select, exp.Subquery, exp.With)) and x is not s):
        if type(node) is exp.Column and node.table:
            if node.db or node.catalog or node.table != name:
                return False
            node.set("table", None)
    source.set("alias", None)
    return True


def _signature(sql: str, r: EventRelease) -> tuple[int, bool, str] | None:
    # This optional transformation targets unrounded rates. Do not select
    # the exact-rate mode for reports that request intermediate rounding.
    if not sql.isascii():
        return None
    # Peer transports already remove a single final statement terminator.
    # Preserve the original on any mismatch, including additional statements.
    sql = sql.rstrip().removesuffix(";")
    (tree,) = sqlglot.parse(sql, read="trino")
    if type(tree) is not exp.Select or len(tree.ctes) not in (2, 3) or len(tree.expressions) != 1:
        return None

    # Reject syntax normalized away by the parser, including empty
    # arguments and alternative function names.
    def tokens(text):
        return [(t.token_type, t.text.lower()) for t in sqlglot.tokenize(text, read="trino")]

    if tokens(sql) != tokens(tree.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)):
        return None
    if any(
        n.comments
        or (
            isinstance(n, exp.Identifier)
            and (n.quoted or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,62}", n.name))
        )
        for n in tree.walk()
    ):
        return None
    if any(not _simple_from(s) for s in tree.find_all(exp.Select)):
        return None
    output = tree.expressions[0].alias
    outer = tree.expressions[0].unalias()
    tree.set("expressions", [outer.copy()])
    cr, cg, *extra = tree.ctes
    if type(cr.this) is not exp.Select or type(cg.this) is not exp.Select:
        return None
    if len(cr.this.expressions) != 3 or len(cg.this.expressions) < 2:
        return None
    # Compare the complete syntax tree, including every grouping, filter,
    # ordering and projection. Only simple identifiers can be substituted.
    key, site, units, cents = [r.fields[i] for i in (1, 7, 4, 5)]
    rate = cr.this.expressions[2].alias
    gap = cg.this.expressions[1].alias
    lhs = cr.alias
    rhs = cg.alias
    if (
        not all((rate, gap, lhs, rhs))
        or len({key.lower(), site.lower(), rate.lower(), gap.lower()}) != 4
        or lhs.lower() == rhs.lower()
    ):
        return None
    if not extra:
        outer_sql = f"""SELECT COALESCE(SUM(ROUND({gap} * {{scale}},0)),0)
FROM (SELECT {gap} FROM {rhs} ORDER BY {gap} DESC LIMIT 1)"""
        rest = f"""{rhs} AS (SELECT {key}, MAX({rate}) - MIN({rate}) AS {gap} FROM {lhs}
 GROUP BY {key} HAVING COUNT(*) >= 2)"""
    else:
        last = extra[0]
        if (
            type(last.this) is not exp.Select
            or len(last.this.expressions) != 2
            or len(cg.this.expressions) != 4
        ):
            return None
        count, first = [a.alias for a in cg.this.expressions[2:]]
        rank = last.this.expressions[1].alias
        if (
            not all((rank, first, count, last.alias))
            or len({k.lower() for k in (gap, key, first, count, rank)}) != 5
        ):
            return None
        if last.alias.lower() in (lhs.lower(), rhs.lower()):
            return None
        outer_sql = f"""SELECT COALESCE(SUM(CAST(FLOOR({gap} * {{scale}} + 0.5) AS BIGINT)),0)
FROM {last.alias} WHERE {rank} = 1"""
        rest = f"""{rhs} AS (SELECT {key}, MAX({rate}) OVER (PARTITION BY {key})
 - MIN({rate}) OVER (PARTITION BY {key}) AS {gap},
 COUNT(*) OVER (PARTITION BY {key}) AS {count},
 ROW_NUMBER() OVER (PARTITION BY {key} ORDER BY {site}) AS {first} FROM {lhs}),
{last.alias} AS (SELECT {gap}, ROW_NUMBER() OVER (ORDER BY {gap} DESC, {key}) AS {rank}
 FROM {rhs} WHERE {count} >= 2 AND {first} = 1)"""
    for formula in (
        f"CAST(SUM({cents}) AS DOUBLE) / SUM({units})",
        f"CAST(SUM({cents}) AS DECIMAL(38,12)) / CAST(SUM({units}) AS DECIMAL(38,12))",
    ):
        base = f"""WITH {lhs} AS (SELECT {key}, {site}, {formula} AS {rate} FROM {r.table}
 WHERE {units} > 0 GROUP BY {key}, {site}), {rest} """
        for scale in (1, 100, 10000):
            expected = sqlglot.parse_one(base + outer_sql.format(scale=scale), read="trino")
            if expected == tree:
                return scale, bool(extra), output
    return None


def _build(r: EventRelease, scale: int, as_bigint: bool, output: str) -> str:
    """The release and complete expression shape are checked before emission."""
    key, site, units, cents = [r.fields[i] for i in (1, 7, 4, 5)]
    n = len(r.permitted_areas)
    # Each entity has at most one rate per area. Enumerating all forward
    # offsets covers every unordered pair. A missing neighbour contributes
    # a zero self-distance, as does a singleton group.
    offsets = range(1, n)
    leads = ",\n        ".join(
        f"COALESCE(LEAD({field},{k}) OVER (PARTITION BY who ORDER BY place), {field}) AS {field}{k}"
        for k in offsets
        for field in ("q", "r", "d")
    )
    # Represent each scaled rate as q+r/d with 0 <= r < d. Both products
    # and their difference fit DECIMAL(38,0) for BIGINT denominators.
    pairs = ",\n        ".join(f"q-q{k} AS z{k}, r*d{k}-r{k}*d AS t{k}, d*d{k} AS m{k}" for k in offsets)
    # Avoid doubling the remainder. For a half, move only when the
    # fractional difference points away from zero or the whole part is zero.
    terms = [
        f"""ABS(z{k}+CASE WHEN ABS(t{k})>m{k}-ABS(t{k})
      OR (ABS(t{k})=m{k}-ABS(t{k}) AND ((t{k}>0 AND z{k}>=0) OR (t{k}<0 AND z{k}<=0)))
      THEN IF(t{k}<0,-1,1) ELSE 0 END)"""
        for k in offsets
    ]
    # Maximize each offset independently, then compare the integral maxima.
    # This avoids relying on an implicit numeric overload of GREATEST.
    maxima = ",\n        ".join(f"COALESCE(MAX({term}),0) AS v{k}" for k, term in enumerate(terms, 1))
    choices = []
    for k in range(1, len(terms)):
        best = " AND ".join(f"v{k}>=v{j}" for j in range(k + 1, len(terms) + 1))
        choices.append(f"WHEN {best} THEN v{k}")
    value = "CASE " + " ".join(choices) + f" ELSE v{len(terms)} END" if choices else "v1"
    # Retain an explicit final BIGINT cast and its overflow boundary.
    reported = "CAST(largest AS BIGINT)" if as_bigint else "largest"
    alias = f" AS {output}" if output else ""
    return f"""WITH grouped_rates AS (
 SELECT {key} AS who, {site} AS place,
        CAST(SUM({cents}) AS DECIMAL(38,0)) * {scale} AS numerator,
        CAST(SUM({units}) AS DECIMAL(38,0)) AS d
 FROM {r.table} WHERE {units} > 0
 GROUP BY {key}, {site}
), remainders AS (
 SELECT who, place, numerator, d, numerator % d AS rem FROM grouped_rates
), fractions AS (
 SELECT who, place, numerator, d, IF(rem < 0, rem + d, rem) AS r FROM remainders
), parts AS (
 SELECT who, place, d, r, (numerator-r)/d AS q FROM fractions
), neighbours AS (
 SELECT COUNT(*) OVER (PARTITION BY who) AS locations, q, r, d, {leads} FROM parts
), distances AS (
 SELECT locations, {pairs} FROM neighbours
), maxima AS (
 SELECT MAX(locations) AS seen_count, {maxima} FROM distances
)
SELECT SUM({reported}){alias} FROM (
 SELECT IF(seen_count > {n}, NULL, {value}) AS largest FROM maxima
)"""


def exact_rate_spread(sql: str, release: Release) -> str:
    """Select only for unrounded rates with half-up rounding of the final spread."""
    if len(sql) > 12000 or "max" not in sql.lower() or "min" not in sql.lower():
        return sql
    try:
        approved = _checked(release)
        r = approved.detail if isinstance(approved, RelatedRelease) else approved
        n = len(r.permitted_areas)
        if not 2 <= n <= 6 or len(set(r.permitted_areas)) != n or not _safe(sql, approved):
            return sql
        signature = _signature(sql, r)
        if signature is None:
            return sql
        fixed = _build(r, *signature)
        if len(fixed) <= 12000 and _safe(fixed, approved):
            return fixed
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql


class _Spreads:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system, user)
        if (
            type(proposal) is dict
            and proposal.get("answerable") is True
            and isinstance(proposal.get("sql"), str)
            and proposal.get("missing") == []
            and not set(proposal) - {"answerable", "missing", "sql", "confidence"}
        ):
            return dict(proposal, sql=exact_rate_spread(proposal["sql"], self.release))
        return proposal


def draft_spread_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """Request exact rates explicitly. The caller retains authorization and execution."""
    r = _checked(release)
    return draft_product_report(question, r, _Spreads(model, r), source)
