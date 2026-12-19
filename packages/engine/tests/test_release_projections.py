"""Only explicit release fields may flow from a physical source into a draft."""

from decimal import Decimal
from itertools import combinations

import pytest

from ontaix_engine.models.catalog import Catalog, ConceptBinding, PropertyBinding, TableRef
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.validation import validate_drafted_sql
from tests.test_native_engine import FakeModel, FakeSource
from trial.questions import Question
from trial.score_drafting import score_draft

SCAN = TableRef(source="freight", schema_name="dispatch", table="scans")
STOCK = TableRef(source="inventory", schema_name="yard", table="stock")
EMPTY = ConceptBinding(concept="Stock", table=STOCK)
ROW_COUNT = Catalog(concepts=(EMPTY,), properties=())
RELEASE = Catalog(concepts=(ConceptBinding(concept="Scan", table=SCAN, key=("scan_id",)),), properties=())
BOTH = RELEASE.model_copy(update={"concepts": (*RELEASE.concepts, EMPTY)})


@pytest.mark.parametrize("catalog", [BOTH, ROW_COUNT])
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT count(*) FROM stock",
        "SELECT 1 FROM inventory.yard.stock LIMIT 1",
        "SELECT count(*) FROM stock t WHERE 1=1",
        "WITH amounts AS (SELECT count(*) AS n FROM stock) SELECT n FROM amounts",
    ],
)
def test_visible_concept_without_fields_still_allows_counting(sql: str, catalog: Catalog) -> None:
    check = validate_drafted_sql(sql, catalog)
    assert check.ok, check.errors
    assert check.tables == (STOCK.qualified,) and not check.columns


@pytest.mark.parametrize("catalog", [BOTH, ROW_COUNT])
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM stock",
        "SELECT s.* FROM stock s",
        "SELECT hidden FROM stock",
        "SELECT s.hidden FROM stock s",
        "SELECT count(hidden) FROM stock",
        "SELECT count(*) FROM stock WHERE hidden IS NOT NULL",
        "SELECT count(*) FROM stock s WHERE s.hidden IS NOT NULL",
        "SELECT count(*) FROM stock GROUP BY hidden",
        "SELECT 1 FROM stock ORDER BY hidden",
        "WITH t AS (SELECT hidden FROM stock) SELECT count(*) FROM t",
        "WITH t AS (SELECT * FROM stock) SELECT count(*) FROM t",
    ],
)
def test_no_fields_does_not_mean_all_fields(sql: str, catalog: Catalog) -> None:
    check = validate_drafted_sql(sql, catalog)
    assert not check.ok and check.errors


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM scans",
        "SELECT s.* FROM scans s",
        "SELECT scan_id, s.* FROM scans s",
        "WITH t AS (SELECT * FROM scans) SELECT scan_id FROM t",
        "SELECT count(*) FROM (SELECT * FROM scans) q",
        "SELECT scan_id FROM scans UNION ALL SELECT * FROM scans",
        "SELECT count(*) FROM scans WHERE EXISTS (SELECT * FROM scans)",
    ],
)
def test_release_cannot_prove_the_expansion_of_a_source_star(sql: str) -> None:
    check = validate_drafted_sql(sql, RELEASE)
    assert not check.ok and "explicit" in str(check.errors)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT scan_id FROM scans",
        "SELECT count(*) FROM scans",
        "SELECT scan_id * 2 FROM scans",
        "SELECT '*' AS marker FROM scans",
        "WITH t AS (SELECT scan_id FROM scans) SELECT * FROM t",
        "SELECT t.* FROM (SELECT scan_id FROM scans) t",
        "WITH t AS (SELECT scan_id FROM scans), u AS (SELECT * FROM t) SELECT u.* FROM u",
        "SELECT count(*) OVER () FROM scans",
    ],
)
def test_explicit_and_derived_outputs_remain_available(sql: str) -> None:
    check = validate_drafted_sql(sql, BOTH)
    assert check.ok, check.errors
    assert check.tables == (SCAN.qualified,)


def test_every_subset_of_a_release_has_exactly_its_visible_fields() -> None:
    fields = ("lot", "aisle", "location", "expiry", "units")
    for size in range(len(fields) + 1):
        for chosen in combinations(fields, size):
            release = ROW_COUNT.model_copy(
                update={
                    "properties": tuple(
                        PropertyBinding(concept="Stock", property=name.title(), column=name)
                        for name in chosen
                    )
                }
            )
            for name in fields:
                for sql in (
                    f"SELECT {name} FROM stock",
                    f"SELECT count(*) FROM stock t WHERE t.{name} IS NULL",
                ):
                    check = validate_drafted_sql(sql, release)
                    assert check.ok == (name in chosen), (chosen, sql, check)


def test_only_the_corrected_projection_reaches_the_native_planner() -> None:
    source = FakeSource([], {})
    good = "SELECT scan_id FROM freight.dispatch.scans"
    model = FakeModel(
        [{"answerable": True, "sql": sql} for sql in ("SELECT * FROM freight.dispatch.scans", good)]
    )
    result = NativeEngine(model, source).draft_query("Which scans?", BOTH)
    assert isinstance(result, DraftedQuery) and result.sql == good and result.attempts == 2
    assert source.planned == [good]


def test_trial_never_replays_a_provider_wildcard() -> None:
    draft = DraftedQuery(
        engine="nvidia",
        sql="SELECT * FROM freight.dispatch.scans",
        dialect="trino",
        tables=(),
        columns=(),
        confidence=None,
        executed_by_engine=True,
    )
    checker = FakeSource([], {})
    q = Question(
        id="total",
        text="How many scans?",
        kind="count",
        origin="scans",
        expected=Decimal(1),
        sources=("freight",),
    )
    result = score_draft(q, draft, RELEASE, checker)
    assert result["executed_by_engine"] and result["in_release_catalog"] is False
    assert not checker.planned and not result["correct"]


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT s.scan_id FROM scans AS s(scan_id)",
        "SELECT s.scan_id FROM scans AS s(scan_id, other)",
        "SELECT count(*) FROM scans AS s(scan_id, other) WHERE s.scan_id IS NULL",
        "SELECT count(*) FROM stock t WHERE EXISTS (SELECT 1 FROM scans s WHERE t.scan_id=s.scan_id)",
    ],
)
def test_positional_renaming_cannot_substitute_a_physical_field(sql: str) -> None:
    assert not validate_drafted_sql(sql, BOTH).ok


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT s.scan_id AS label FROM scans s",
        "WITH q(label) AS (SELECT scan_id FROM scans) SELECT q.* FROM q",
        "SELECT d.label FROM (SELECT scan_id FROM scans) d(label)",
        "SELECT count(*) AS total FROM stock t ORDER BY total",
    ],
)
def test_names_of_explicit_results_can_still_change(sql: str) -> None:
    result = validate_drafted_sql(sql, BOTH)
    assert result.ok, result.errors


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT COUNT(*) AS n FROM stock s HAVING count(hidden)>1",
        "SELECT count(*) AS n FROM stock s HAVING MAX(hidden) IS NOT NULL",
        "SELECT count(*) AS n FROM stock s HAVING count(*) FILTER (WHERE hidden IS NOT NULL)>0",
        "SELECT count(*) AS n FROM stock s HAVING max(n) > 0",
        "SELECT count(*) AS n FROM scans s HAVING count(hidden)>1",
        "SELECT count(*) AS n FROM scans s HAVING n>1",
        "SELECT scan_id AS hidden FROM scans GROUP BY scan_id, hidden HAVING hidden > 1",
        "SELECT scan_id AS hidden FROM scans GROUP BY hidden, scan_id",
        "SELECT scan_id AS hidden FROM scans GROUP BY scan_id HAVING hidden>1",
        "SELECT scan_id AS id FROM scans UNION ALL SELECT scan_id FROM scans ORDER BY hidden",
        "SELECT scan_id AS id FROM scans ORDER BY (hidden)",
        "SELECT count(*) AS id FROM scans HAVING count((id))>1",
        "SELECT row_number() OVER (ORDER BY (id)) AS id FROM scans",
    ],
)
def test_an_unresolved_expression_cannot_read_other_fields(sql: str) -> None:
    assert not validate_drafted_sql(sql, BOTH).ok


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT count(*) AS n FROM scans s HAVING count(scan_id)>1",
        "SELECT count(*) AS n FROM scans s HAVING count(*)>1",
        "SELECT scan_id AS label FROM scans GROUP BY scan_id HAVING scan_id > 1",
        "WITH q AS (SELECT scan_id AS x FROM scans) SELECT count(*) FROM q HAVING count(x) > 1",
        "SELECT scan_id AS id FROM scans GROUP BY scan_id ORDER BY id",
        "SELECT scan_id AS id FROM scans UNION ALL SELECT scan_id FROM scans ORDER BY id",
        "SELECT scan_id AS id FROM scans ORDER BY (id)",
        "SELECT scan_id AS id FROM scans ORDER BY ((id)) DESC",
    ],
)
def test_qualified_aggregate_inputs_and_explicit_aliases_are_valid(sql: str) -> None:
    result = validate_drafted_sql(sql, BOTH)
    assert result.ok, result.errors


def test_having_tracks_a_visible_input_even_if_its_name_is_also_an_output_alias() -> None:
    release = RELEASE.model_copy(
        update={"properties": (PropertyBinding(concept="Scan", property="Zone", column="zone"),)}
    )
    query = "SELECT scan_id AS zone FROM scans GROUP BY scan_id, zone HAVING zone>1"
    result = validate_drafted_sql(query, release)
    assert result.ok, result.errors
    assert result.columns == (SCAN.qualified + ".scan_id", SCAN.qualified + ".zone")
