"""The native engine: drafting loop, refusals, discovery and the defects it reports.

The model and the data plane are replaced by small fakes that record what they are asked; the
engine's own logic (prompts in, checks, retries, candidates and defects out) runs for real.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import httpx
import pytest

from ontaix_engine.engine import Engine
from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.profile import ColumnProfile, JoinProfile, TableProfile
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope, RelationshipSpec
from ontaix_engine.native.chat_model import OpenAICompatibleChatModel
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_validation import CATALOG, DELIVERY, ORDER, VENDOR
from trial.questions import Question
from trial.score_drafting import score_question

GOOD_SQL = (
    "SELECT count(*) FROM erp.logistics.inbound_delivery d "
    "JOIN erp.purchasing.po_header o ON o.po_id = d.po_id WHERE d.received_date > o.promised_date"
)


class FakeModel:
    def __init__(self, answers: list[dict[str, Any]]) -> None:
        self.answers = answers
        self.prompts: list[str] = []

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        self.prompts.append(user)
        return self.answers.pop(0)


class FakeSource:
    def __init__(self, tables: list[CatalogTable], profiles: dict[TableRef, TableProfile]) -> None:
        self._tables = {t.ref: t for t in tables}
        self._profiles = profiles
        self.planned: list[str] = []
        self.plan_errors: list[str | None] = []
        self.joins: dict[tuple[TableRef, str, TableRef, str], JoinProfile] = {}

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        return [self._tables[r] for r in refs if r in self._tables]

    def profile(self, table: CatalogTable) -> TableProfile:
        return self._profiles[table.ref]

    def join_profile(self, a: TableRef, ac: str, b: TableRef, bc: str) -> JoinProfile:
        return self.joins[(a, ac, b, bc)]

    def query(self, sql: str) -> list[tuple]:
        pytest.fail("No draft should run")

    def plan(self, sql: str) -> str | None:
        self.planned.append(sql)
        return self.plan_errors.pop(0) if self.plan_errors else None


def _table(ref: TableRef, *columns: str) -> CatalogTable:
    return CatalogTable(ref=ref, columns=tuple(CatalogColumn(name=c, type="bigint") for c in columns))


def _profile(ref: TableRef, rows: int, **columns: tuple[int, int]) -> TableProfile:
    return TableProfile(
        table=ref,
        rows=rows,
        columns=tuple(
            ColumnProfile(column=CatalogColumn(name=n, type="bigint"), filled=f, distinct=d)
            for n, (f, d) in columns.items()
        ),
    )


def _source() -> FakeSource:
    tables = [
        _table(DELIVERY, "delivery_id", "po_id", "received_date", "plant_id"),
        _table(ORDER, "po_id", "vendor_id", "promised_date"),
        _table(VENDOR, "vendor_id", "vnd_nm", "vat_no"),
    ]
    profiles = {
        DELIVERY: _profile(
            DELIVERY,
            10,
            delivery_id=(10, 10),
            po_id=(10, 8),
            received_date=(10, 9),
            plant_id=(10, 2),
        ),
        ORDER: _profile(ORDER, 8, po_id=(8, 8), vendor_id=(8, 3), promised_date=(7, 5)),
        VENDOR: _profile(VENDOR, 100, vendor_id=(100, 100), vnd_nm=(100, 100), vat_no=(100, 99)),
    }
    return FakeSource(tables, profiles)


# proves: US-141/C3
# proves: NFR-PRT-02 [part]
def test_the_native_engine_implements_the_engine_interface() -> None:
    assert isinstance(NativeEngine(FakeModel([]), _source()), Engine)


# proves: US-141/C3
def test_a_valid_draft_is_planned_never_run_and_returned_with_its_elements() -> None:
    source = _source()
    model = FakeModel([{"answerable": True, "sql": GOOD_SQL, "confidence": 0.8}])
    draft = NativeEngine(model, source).draft_query("How many deliveries were late?", CATALOG)
    assert isinstance(draft, DraftedQuery)
    assert draft.executed_by_engine is False
    assert draft.tables == ("erp.logistics.inbound_delivery", "erp.purchasing.po_header")
    assert draft.confidence == 0.8
    assert source.planned == [GOOD_SQL]
    assert "erp.logistics.inbound_delivery.po_id = erp.purchasing.po_header.po_id" in model.prompts[0]


def test_errors_of_the_check_and_of_the_planner_go_back_to_the_model() -> None:
    source = _source()
    source.plan_errors = ["Cannot apply operator: date > varchar"]
    model = FakeModel(
        [
            {"answerable": True, "sql": "SELECT vat_no FROM erp.masterdata.vendor"},
            {"answerable": True, "sql": GOOD_SQL},
            {"answerable": True, "sql": GOOD_SQL},
        ]
    )
    draft = NativeEngine(model, source).draft_query("question", CATALOG)
    assert isinstance(draft, DraftedQuery)
    assert draft.attempts == 3
    assert "column outside the catalog" in model.prompts[1]
    assert "the planner refused it" in model.prompts[2]


def test_after_three_refused_drafts_the_engine_refuses() -> None:
    bad = {"answerable": True, "sql": "SELECT * FROM erp.purchasing.po_item"}
    draft = NativeEngine(FakeModel([bad, bad, bad]), _source()).draft_query("q", CATALOG)
    assert isinstance(draft, DraftRefused)
    assert draft.attempts == 3
    assert draft.failed is True


def test_a_missing_draft_does_not_count_as_an_answerability_decision() -> None:
    model = FakeModel([{"answerable": True, "sql": None}])
    draft = NativeEngine(model, _source()).draft_query("q", CATALOG)
    assert isinstance(draft, DraftRefused)
    assert draft.failed is True


def test_a_question_the_catalog_cannot_answer_is_refused_with_what_is_missing() -> None:
    model = FakeModel([{"answerable": False, "sql": None, "missing": ["Payment"]}])
    draft = NativeEngine(model, _source()).draft_query("How many invoices were paid late?", CATALOG)
    assert isinstance(draft, DraftRefused)
    assert draft.missing == ("Payment",)
    assert draft.failed is False


# proves: US-141/C3
def test_discovery_binds_and_reports_the_defects_of_the_data() -> None:
    source = _source()
    source.joins[(DELIVERY, "po_id", ORDER, "po_id")] = JoinProfile(
        rows=10, unmatched=2, missing_targets=1, from_type="varchar(10)", to_type="bigint"
    )
    model = FakeModel(
        [
            {
                "bindings": [
                    {
                        "concept": "Inbound delivery",
                        "table": "erp.logistics.inbound_delivery",
                        "key": ["delivery_id"],
                    },
                    {
                        "concept": "Purchase order",
                        "table": "ERP.purchasing.po_header",
                        "key": ["po_id"],
                    },
                    {"concept": "Supplier", "table": "erp.masterdata.vendor", "key": ["vendor_id"]},
                    {"concept": "Payment", "table": None},
                ]
            },
            {
                "bindings": [
                    {"property": "Received date", "column": "received_date"},
                    {"property": "Plant", "column": "no_such_column"},
                ]
            },
            {"bindings": [{"property": "Promised date", "column": "promised_date"}]},
            {"bindings": [{"property": "VAT number", "column": "vat_no"}]},
            {"from_column": "po_id", "to_column": "po_id"},
        ]
    )
    scope = DiscoveryScope(
        tables=(DELIVERY, ORDER, VENDOR),
        concepts=(
            ConceptSpec(name="Inbound delivery", properties=("Received date", "Plant")),
            ConceptSpec(name="Purchase order", properties=("Promised date",)),
            ConceptSpec(name="Supplier", properties=("VAT number",)),
            ConceptSpec(name="Payment"),
        ),
        relationships=(
            RelationshipSpec(name="has", from_concept="Inbound delivery", to_concept="Purchase order"),
        ),
    )
    result = NativeEngine(model, source).discover(scope, now=datetime(2026, 11, 25))

    assert {c.concept for c in result.concepts} == {
        "Inbound delivery",
        "Purchase order",
        "Supplier",
    }
    assert [(p.property, p.column) for p in result.properties] == [
        ("Received date", "received_date"),
        ("Promised date", "promised_date"),
        ("VAT number", "vat_no"),
    ]
    assert result.joins[0].confirmed_by_data is True
    found = {(d.kind, d.table.table, d.column): d.count for d in result.defects}
    assert found[("orphans", "inbound_delivery", "po_id")] == 2
    assert found[("mismatched_join_types", "inbound_delivery", "po_id")] == 10
    assert found[("missing_values", "po_header", "promised_date")] == 1
    assert found[("near_unique_repeats", "vendor", "vat_no")] == 1


@pytest.mark.parametrize(
    "fields",
    [
        {"missing": [None]},
        {"missing": "Payment"},
        {"missing": 5},
        {"missing": []},
        {"missing": ["Payment", "  "]},
        {"missing": ["Payment"], "sql": GOOD_SQL},
    ],
)
def test_malformed_refusal_does_not_confirm_a_gap(fields: dict[str, Any]) -> None:
    model = FakeModel([{"answerable": False, **fields}])
    source = _source()
    draft = NativeEngine(model, source).draft_query("Are payments late?", CATALOG)
    assert isinstance(draft, DraftRefused)
    assert draft.failed and not draft.missing
    assert not source.planned


@pytest.mark.parametrize(
    "payload",
    [[], {}, {"choices": []}, {"choices": [None]}, {"choices": [{"message": {"content": [1]}}]}],
)
def test_trial_continues_after_an_unusable_model_response(
    payload: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    content = json.dumps({"answerable": False, "missing": ["Payment"]})
    replies = iter([payload, {"choices": [{"message": {"content": content}}]}])

    def respond(client: httpx.Client, request: httpx.Request, **kwargs: Any) -> httpx.Response:
        return httpx.Response(200, json=next(replies), request=request)

    monkeypatch.setattr(httpx.Client, "send", respond)
    model = OpenAICompatibleChatModel("http://model", "local")
    engine = NativeEngine(model, _source(), max_attempts=1)
    checker = _source()
    first, second = [
        score_question(
            engine,
            Question(name, text, "refuse", None, "gaps.Payment", ("fin",)),
            CATALOG,
            checker,
        )
        for name, text in [("count", "How many payments?"), ("late", "How many late payments?")]
    ]
    assert not checker.planned
    assert first["run_error"] and not first["correct"] and not first["refused"]
    assert second["correct"] and second["missing"] == ["Payment"]
