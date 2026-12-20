"""Wave 0 lookup in the caller's policy-filtered, immutable release projection."""

import json
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass


def _validate_text(text: str) -> None:
    if not isinstance(text, str) or not text.strip() or "\0" in text:
        raise ValueError("Expected nonempty text without NUL")


def _key(text: str) -> str:
    _validate_text(text)
    return " ".join(text.casefold().split())


@dataclass(frozen=True)
class SearchScope:
    """Opaque identifiers supplied by policy. Preserve case and whitespace."""

    organization: str
    release: str
    fingerprint: str

    def __post_init__(self) -> None:
        for value in (self.organization, self.release, self.fingerprint):
            _validate_text(value)


@dataclass(frozen=True)
class Definition:
    scope: SearchScope
    definition_id: str
    aliases: tuple[str, ...]
    description: str = ""
    exposed: bool = False

    def __post_init__(self) -> None:
        _validate_text(self.definition_id)
        if isinstance(self.aliases, str):
            raise ValueError("Expected a collection of aliases")
        object.__setattr__(self, "aliases", tuple(_key(alias) for alias in self.aliases))

    @property
    def document(self) -> str:
        return " ".join((*self.aliases, self.description.casefold()))


@dataclass(frozen=True)
class SearchResult:
    """Identifiers only. Even an exact match confers no certification or read permission."""

    exact_id: str | None = None
    ambiguous: bool = False
    suggestions: tuple[str, ...] = ()


def _query(scope: SearchScope, phrase: str, limit: int) -> str:
    if not isinstance(scope, SearchScope):
        raise ValueError("Expected a policy scope")
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Expected a limit between 1 and 20")
    if not isinstance(phrase, str) or len(phrase) > 512:
        raise ValueError("Expected a phrase of at most 512 characters")
    return _key(phrase)


def search(
    scope: SearchScope, definitions: Iterable[Definition], phrase: str, *, limit: int = 5
) -> SearchResult:
    """Local lexical fallback. Require all terms and break frequency ties by identifier."""
    key = _query(scope, phrase, limit)
    visible = [d for d in definitions if d.scope == scope and d.exposed is True]
    exact = {d.definition_id for d in visible if key in d.aliases}
    if len(exact) > 1:
        return SearchResult(ambiguous=True)
    if exact:
        return SearchResult(exact_id=exact.pop())

    terms = set(re.findall(r"\w+", key))
    scores: dict[str, int] = {}
    for row in visible:
        counts = Counter(re.findall(r"\w+", row.document))
        if terms and terms <= counts.keys():
            scores[row.definition_id] = sum(counts[term] for term in terms)
    ranked = sorted(scores, key=lambda uid: (-scores[uid], uid))
    return SearchResult(suggestions=tuple(ranked[:limit]))


_VECTOR_SIGNAL = """
    UNION ALL
    (SELECT id, row_number() OVER (ORDER BY distance, id) AS r
     FROM (SELECT id, embedding <=> %(embedding)s::vector AS distance FROM eligible) AS v
     WHERE distance < 1
     ORDER BY r LIMIT 100)
"""


def postgres_search(
    scope: SearchScope, phrase: str, *, limit: int = 5, embedding: tuple[float, ...] | None = None
) -> tuple[str, dict[str, str | int]]:
    """Build a psycopg statement over a transaction-local release projection.

    Store Definition.aliases and to_tsvector('simple', Definition.document) once
    per scoped ID. Returns one (exact_id, ambiguous, suggestion_ids) row. Only
    the optional vector path requires pgvector. Both rank lists use depth 100.
    """
    params: dict[str, str | int] = {
        "phrase": _query(scope, phrase, limit),
        "organization": scope.organization,
        "release": scope.release,
        "fingerprint": scope.fingerprint,
        "limit": limit,
    }
    vector_column = vector_signal = ""
    if embedding is not None:
        if (
            not 1 <= len(embedding) <= 16_000
            or not any(embedding)
            or not all(type(x) in (int, float) and abs(x) <= 3.4e38 for x in embedding)
        ):
            raise ValueError("Expected a finite nonzero embedding")
        params["embedding"] = json.dumps(embedding, allow_nan=False)
        vector_column = ", embedding"
        vector_signal = _VECTOR_SIGNAL

    statement = f"""
    WITH eligible AS MATERIALIZED (
        SELECT definition_id COLLATE "C" AS id, aliases, document{vector_column}
        FROM pg_temp.semantic_definitions
        WHERE organization COLLATE "C" = %(organization)s
          AND release_id COLLATE "C" = %(release)s
          AND scope_fingerprint COLLATE "C" = %(fingerprint)s
          AND exposed IS TRUE
    ), exact AS (
        SELECT id FROM eligible WHERE %(phrase)s::text COLLATE "C" = ANY(aliases) LIMIT 2
    ), signals AS (
        (SELECT id, row_number() OVER (ORDER BY ts_rank_cd(document, q) DESC, id) AS r
         FROM eligible CROSS JOIN plainto_tsquery('simple', %(phrase)s) AS terms(q)
         WHERE document @@ q
         ORDER BY r LIMIT 100)
        {vector_signal}
    )
    SELECT CASE WHEN count(*) = 1 THEN min(id) END, count(*) > 1,
           CASE WHEN count(*) = 0 THEN ARRAY(
               SELECT id FROM signals GROUP BY id
               ORDER BY sum(1.0 / (60 + r)) DESC, id LIMIT %(limit)s
           ) ELSE ARRAY[]::text[] END
    FROM exact
    """
    return statement, params
