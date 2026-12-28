"""Unit cases and a transaction-local PostgreSQL probe for the retrieval trial."""

from dataclasses import replace
from typing import Any, cast
from unittest import TestCase

from trial.semantic_search import Definition, SearchResult, SearchScope, postgres_search, search

SCOPE = SearchScope("org-a", "release-3", "finance")
REVENUE = Definition(SCOPE, "net", (" Net  Sales ", "sales"), "earned revenue", exposed=True)
EXCLUDED = (
    replace(REVENUE, definition_id="restricted", exposed=False),
    replace(REVENUE, definition_id="foreign", scope=replace(SCOPE, organization="org-b")),
    replace(REVENUE, definition_id="stale", scope=replace(SCOPE, release="release-2")),
    replace(REVENUE, definition_id="private", scope=replace(SCOPE, fingerprint="hr")),
)


class SemanticSearchTests(TestCase):
    def test_exact_alias_beats_all_suggestions(self):
        other = replace(REVENUE, definition_id="gross", aliases=("gross net sales",))
        result = search(SCOPE, [other, REVENUE, *EXCLUDED], "  NET\tSales ")
        self.assertEqual(result, SearchResult(exact_id="net"))

    def test_ambiguity_is_checked_before_limit(self):
        other = replace(REVENUE, definition_id="gross")
        result = search(SCOPE, [other, REVENUE], "sales", limit=1)
        self.assertEqual(result, SearchResult(ambiguous=True))

    def test_inaccessible_matches_are_indistinguishable_from_no_matches(self):
        for phrase in ("sales", "revenue"):
            self.assertEqual(search(SCOPE, EXCLUDED, phrase), SearchResult())

    def test_exposure_must_be_explicit(self):
        private = Definition(SCOPE, "secret", ("pay",), "salary")
        for definition in (private, replace(private, exposed="false")):
            self.assertEqual(search(SCOPE, [definition], "pay"), SearchResult())

    def test_definition_does_not_retain_mutable_aliases(self):
        aliases = ["gross"]
        row = replace(REVENUE, aliases=aliases)
        aliases.append("bogus")
        self.assertEqual(search(SCOPE, [row], "bogus"), SearchResult())
        self.assertEqual(search(SCOPE, [row], "gross"), SearchResult(exact_id="net"))

    def test_unrelated_or_empty_tokens_do_not_match(self):
        for phrase in ("revenue absent", "!@#", "sales | !refund"):
            self.assertEqual(search(SCOPE, [REVENUE], phrase), SearchResult())

    def test_approximate_match_cannot_select_an_id_even_when_unique(self):
        result = search(SCOPE, [REVENUE], "revenue")
        self.assertEqual(result, SearchResult(suggestions=("net",)))

    def test_ties_are_stable_across_input_orders_before_limiting(self):
        second = replace(REVENUE, definition_id="gross")
        for rows in ([second, REVENUE], [REVENUE, second]):
            result = search(SCOPE, rows, "revenue", limit=1)
            self.assertEqual(result, SearchResult(suggestions=("gross",)))

    def test_local_frequency_rank_precedes_id_tie_break(self):
        other = replace(REVENUE, definition_id="z", description="revenue revenue")
        result = search(SCOPE, [REVENUE, other], "revenue")
        self.assertEqual(result, SearchResult(suggestions=("z", "net")))

    def test_invalid_definition_ids_and_aliases_are_rejected(self):
        for fields in ({"definition_id": ""}, {"aliases": "sales"}, {"aliases": (" ",)}):
            with self.assertRaises(ValueError):
                replace(REVENUE, **fields)

    def test_opaque_ids_are_case_sensitive(self):
        for key in ("organization", "release", "fingerprint"):
            scope = replace(SCOPE, **{key: getattr(SCOPE, key).upper()})
            self.assertEqual(search(scope, [REVENUE], "sales"), SearchResult())

    def test_missing_policy_context_fails_closed(self):
        with self.assertRaises(ValueError):
            search(cast(Any, None), [replace(REVENUE, scope=None)], "sales")
        with self.assertRaises(ValueError):
            postgres_search(cast(Any, None), "sales")

    def test_empty_scope_is_rejected(self):
        for key in ("organization", "release", "fingerprint"):
            with self.assertRaises(ValueError):
                replace(SCOPE, **{key: " "})

    def test_unbounded_inputs_are_rejected_on_both_paths(self):
        invalid = (
            ("", 5),
            (" \n ", 5),
            ("a\x00", 2),
            ("a" * 513, 1),
            ("a", True),
            ("a", 0),
            ("a", 21),
        )
        for phrase, limit in invalid:
            with self.assertRaises(ValueError):
                search(SCOPE, [REVENUE], phrase, limit=limit)
            with self.assertRaises(ValueError):
                postgres_search(SCOPE, phrase, limit=limit)

    def test_hostile_input_is_bound_as_data(self):
        attack = "a'); drop table semantic_definitions; --"
        sql, params = postgres_search(replace(SCOPE, organization=attack), attack, limit=2)
        self.assertNotIn(attack, sql)
        self.assertEqual(params["organization"], attack)
        self.assertEqual(params["phrase"], attack)
        self.assertEqual(params["limit"], 2)

    def test_invalid_embeddings_cannot_reach_the_database(self):
        for vector in ((), (False, 1), (0.0, 0.0), (float("nan"),), (float("inf"),), ("1",)):
            with self.assertRaises(ValueError):
                postgres_search(SCOPE, "revenue", embedding=cast(Any, vector))

    def test_embedding_is_bound_and_optional(self):
        plain, params = postgres_search(SCOPE, "revenue")
        self.assertNotIn("embedding", params)
        self.assertNotIn("::vector", plain)
        hybrid, params = postgres_search(SCOPE, "revenue", embedding=(0.7, 0.3))
        self.assertNotIn("0.7", hybrid)
        self.assertIn("0.7", str(params["embedding"]))


def probe_postgres(cursor) -> None:
    """Run on a disposable database in a caller-owned transaction with pgvector available."""
    cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
    cursor.execute("""
        CREATE TEMP TABLE semantic_definitions (
            organization text NOT NULL, release_id text NOT NULL, scope_fingerprint text NOT NULL,
            definition_id text NOT NULL, exposed boolean NOT NULL, aliases text[] NOT NULL,
            document tsvector NOT NULL, embedding vector,
            PRIMARY KEY (organization, release_id, scope_fingerprint, definition_id)
        ) ON COMMIT DROP
    """)

    def insert(row: Definition, vector: str) -> None:
        cursor.execute(
            """
                INSERT INTO pg_temp.semantic_definitions
                VALUES (%s, %s, %s, %s, %s, %s, to_tsvector('simple', %s), %s::vector)
            """,
            (
                row.scope.organization,
                row.scope.release,
                row.scope.fingerprint,
                row.definition_id,
                row.exposed,
                list(row.aliases),
                row.document,
                vector,
            ),
        )

    checks = TestCase()

    def check(phrase: str, expected: SearchResult, **options) -> None:
        cursor.execute(*postgres_search(SCOPE, phrase, **options))
        row = (expected.exact_id, expected.ambiguous, list(expected.suggestions))
        checks.assertEqual(cursor.fetchall(), [row])

    # A dimensionality error reveals a vector comparison before the access filter.
    for row in EXCLUDED:
        insert(row, "[1,0,0]")
    check("sales", SearchResult(), embedding=(1, 0))
    check("revenue", SearchResult())

    insert(REVENUE, "[0.8,0.6]")
    check(" NET   Sales ", SearchResult(exact_id="net"), embedding=(1, 0))
    check("revenue", SearchResult(suggestions=("net",)))
    check("x'); drop table semantic_definitions; --", SearchResult())

    lexical = replace(REVENUE, definition_id="a", aliases=("sales",), description="revenue revenue revenue")
    insert(lexical, "[0,1]")
    insert(replace(REVENUE, definition_id="b", aliases=("fees",), description=""), "[1,0]")
    check("sales", SearchResult(ambiguous=True), limit=1, embedding=(1, 0))
    check("revenue", SearchResult(suggestions=("a",)), limit=1)
    # Two second places outrank either channel's first place in isolation.
    check("revenue", SearchResult(suggestions=("net",)), limit=1, embedding=(1, 0))
    check("revenue", SearchResult(suggestions=("net", "a", "b")), embedding=(1, 0))
    check("unrelated", SearchResult(suggestions=("b",)), limit=1, embedding=(1, 0))
