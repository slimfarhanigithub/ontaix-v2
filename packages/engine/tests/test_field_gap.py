"""An explicitly named column can contradict a gap only within its released concept."""

from __future__ import annotations

import hashlib
import json

import pytest

from ontaix_engine import create_engine
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import Catalog, ConceptBinding, PropertyBinding, TableRef
from ontaix_engine.models.draft import DraftRefused
from ontaix_engine.release import names_visible_binding
from ontaix_engine.validation import validate_drafted_sql
from tests.test_native_engine import FakeModel
from tests.test_verified_drafting import WithoutSamples
from trial import press_comparison, press_release


def check_with_claim(catalog: Catalog, missing: list[str], conflict: bool) -> None:
    reason = {"answerable": False, "missing": missing}
    model = FakeModel([reason, reason])
    source = WithoutSamples(list(catalog.tables), {})
    engine = create_engine(model, source, max_attempts=1)
    question = "Count jobs for account K17."
    draft = engine.draft_query(question, catalog)
    assert isinstance(draft, DraftRefused)
    assert draft.failed == conflict
    if conflict:
        assert not draft.missing
        with pytest.raises(EngineUnavailableError):
            engine.check_answerable(question, catalog)
    else:
        expected = tuple(name.strip() for name in missing)
        assert draft.missing == expected
        answer = engine.check_answerable(question, catalog)
        assert not answer.answerable and answer.missing == expected
    assert len(model.prompts) == 2 and not source.planned


def test_replay_the_same_missing_account_label_before_and_after_release() -> None:
    rows = press_comparison.load()["observations"]
    original = [
        row
        for row in rows
        if row["arm"] in {"native", "native_bound"} and row.get("gap") == ["Job.account_code"]
    ]
    assert original
    for i, catalog in enumerate(press_release.catalogs()):
        check_with_claim(catalog, original[0]["gap"], i == 2)


@pytest.mark.parametrize(
    "reason",
    [
        [" Job.ACCOUNT_CODE "],
        ["job.Account_code"],
        ["Job.account_code", "Job.Campaign"],
        ["Job.completion_base"],
        ["Job.DOCKET_UNUSABLE"],
        ["Job.Account code"],
        ["Account code"],
    ],
)
def test_the_qualified_column_spelling_is_also_visible(reason: list[str]) -> None:
    check_with_claim(press_release.catalogs()[2], reason, True)


@pytest.mark.parametrize(
    "missing",
    [
        "account_code",
        "Account.Account_code",
        "Job.AccountCode",
        "Job.Account-Code",
        "Job.Account_Codes",
        "Job.account_code.cost",
        "Job.Invoice_code",
        "Job.account_code available later",
        "Job.account__code",
    ],
)
def test_do_not_guess_a_qualified_name_from_a_similar_label(missing: str) -> None:
    check_with_claim(press_release.catalogs()[2], [missing], False)


@pytest.mark.parametrize(
    "parent, label, column",
    [
        ("Customer", "Account code", "account_code"),
        ("Job", "Invoice code", "account_code"),
        ("Job", "Account code", "customer_ref"),
        ("Job", "Reference", "other_code"),
    ],
)
def test_parent_property_and_column_must_all_agree(parent: str, label: str, column: str) -> None:
    base = press_release.catalogs()[2]
    prop = PropertyBinding(concept=parent, property=label, column=column)
    catalog = base.model_copy(update={"properties": (*base.properties[:-1], prop)})
    assert not names_visible_binding(catalog, ["Job.account_code"])
    check_with_claim(catalog, ["Job.account_code"], False)


@pytest.mark.parametrize(
    "label,column,claim,conflict",
    [
        ("Maß Code", "maß_code", "Job.mass_code", False),
        ("Mass Code", "mass_code", "Job.maß_code", False),
        ("Access code", "access_code", "Job.acceſs_code", False),
        ("Office code", "office_code", "Job.oﬃce_code", False),
        ("Gross mass", "groß_mass", "Job.gross_mass", False),
        ("Gross mass", "groß_mass", "Job.groß_mass", False),
        ("Account code", " account_code ", "Job.account_code", False),
        ("Account code", "account_code ", "Job.account_code", False),
        ("Maß Code", "maß_code", " job.MAẞ_CODE ", True),
        ("Mass Code", "mass_code", "Job.MASS_CODE", True),
        ("Office code", "office_code", "Job.Office_code", True),
    ],
)
def test_a_physical_name_preserves_the_sql_identifier_distinction(
    label: str, column: str, claim: str, conflict: bool
) -> None:
    base = press_release.catalogs()[0]
    prop = PropertyBinding(concept="Job", property=label, column=column)
    catalog = base.model_copy(update={"properties": (*base.properties, prop)})
    check_with_claim(catalog, [claim], conflict)
    if label.lower().replace(" ", "_") == column.lower() or column != column.strip():
        suffix = claim.strip().split(".")[-1]
        sql = f'SELECT COUNT("{suffix}") FROM memory.ops.print_jobs'
        assert validate_drafted_sql(sql, catalog).ok == conflict


def test_independent_release_claims_on_both_paths() -> None:
    path = press_comparison.FILE.with_name("field-gaps.json")
    text = path.read_text(encoding="utf-8")
    assert (
        hashlib.sha256(text.encode()).hexdigest()
        == "212a34706b8cfb672e07df26d84e53bb3673804494a9e63a4fc09024f4337e8b"
    )
    records = json.loads(text)
    assert len(records) == 162
    assert len({r["concept"] for r in records}) == 18
    assert sum(r["conflict"] for r in records) == 54
    for row in records:
        concept = row["concept"]
        label, column = row["property"], row["column"]
        table = TableRef(source="memory", schema_name="scope", table="records")
        catalog = Catalog(
            concepts=(ConceptBinding(concept=concept, table=table, key=("record_id",)),),
            properties=(PropertyBinding(concept=concept, property=label, column=column),),
        )
        check_with_claim(catalog, [row["missing"]], row["conflict"])


def test_all_observed_native_print_refusals_still_hold_in_their_own_releases() -> None:
    rows = press_comparison.load()["observations"]
    original = [row for row in rows if row["arm"].startswith("native") and "gap" in row]
    assert len(original) == 40
    catalogs = press_release.catalogs()
    for row in original:
        catalog = catalogs[press_release.release_index(row["arm"])]
        check_with_claim(catalog, row["gap"], False)
    assert sum(row["id"].startswith("I") for row in original) == 16
    for i, current in enumerate(catalogs):
        for row in original:
            stale = i == 2 and row["id"].startswith("I")
            check_with_claim(current, row["gap"], stale)
