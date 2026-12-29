"""Trace T-001 questions to both draft adapters with synthetic recording studio data."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

import httpx
import pytest

from ontaix_engine.native.chat_model import OpenAICompatibleChatModel
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from tests.test_native_engine import FakeSource
from trial import metric_context, truth
from trial.questions import Question
from trial.score_drafting import score_question

METRICS = (
    ("M01", "Completion share", "Fraction of takes mastered.", "percent", "Practice takes"),
    ("M03", "Hire income", "Sum of booth fees.", "EUR", "Free sessions"),
    ("M04", "Studio use", "Number of bookings started.", "bookings", "Test bookings"),
    ("M08", "Recording duration", "Total recorded time.", "minutes", "Silent tracks"),
)


def _document() -> dict[str, Any]:
    metrics = [
        {
            "id": code,
            "name": name,
            "definition": definition,
            "unit": unit,
            "excludes": excludes,
            "sql": "SELECT secret_fee FROM hidden_ledger",
            "uses": ["hidden_fee_column"],
            "values": [{"value": "829314.91"}],
            "domain_product": "Hidden ledger",
        }
        for code, name, definition, unit, excludes in (
            *METRICS,
            ("M02", "Royalties", "Artist fees", "USD", "Demos"),
        )
    ]
    return {
        "generator": {"data_sha256": "de" * 32},
        "reference_model": {
            "concepts": [
                {
                    "source": "erp",
                    "table": "logistics.booth",
                    "concept": "Booth",
                    "key": ["booth_id"],
                    "properties": [{"property": "Fee", "column": "hourly_fee"}],
                },
                {
                    "source": "fin",
                    "table": "dbo.take",
                    "concept": "Take",
                    "key": ["take_id"],
                    "properties": [],
                },
            ],
            "relationships": [],
        },
        "states": {},
        "metrics": metrics,
        "gaps": [{"concept": "Tour", "why": "Hidden refusal reason"}],
    }


def test_draft_adapters_receive_the_same_business_definitions_without_answers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    doc = _document()
    planned = [
        Question(
            "fee_label", "What did booth hire earn?", "amount", Decimal("97123.45"), "hidden_sum", ("erp",)
        ),
        Question("gap_label", "How many concerts sold out?", "refuse", None, "hidden_gap", ("fin",)),
    ]
    enriched, _ = metric_context.prepare(doc, planned)
    catalog = truth.release_catalog(doc)
    native_requests, vendor_requests = [], []

    def capture(client: httpx.Client, request: httpx.Request, **kwargs: Any) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/chat/completions":
            native_requests.append(body)
            reply = json.dumps({"answerable": False, "missing": ["Track"]})
            return httpx.Response(200, json={"choices": [{"message": {"content": reply}}]}, request=request)
        assert request.url.path == "/api/chat/completions"
        vendor_requests.append(body)
        event = json.dumps({"type": "result", "answer": {"response": "No draft."}})
        return httpx.Response(200, text=f"data: {event}\n\ndata: [DONE]\n\n", request=request)

    monkeypatch.setattr(httpx.Client, "send", capture)
    source = FakeSource([], {})
    native = NativeEngine(OpenAICompatibleChatModel("http://native.invalid", "local"), source)
    vendor = NvidiaEngine("http://vendor.invalid", "http://ingest.invalid")
    for question in enriched:
        for engine in (native, vendor):
            score_question(engine, question, catalog, source)
    assert not source.planned

    blocks = []
    for original, question, chat, vendor_body in zip(
        planned, enriched, native_requests, vendor_requests, strict=True
    ):
        (prompt,) = [m["content"] for m in chat["messages"] if m["role"] == "user"]
        context, separator, text = prompt.partition("\n\nQuestion: ")
        assert separator and "erp.logistics.booth" in context and "fin.dbo.take" in context
        assert text == question.text
        assert vendor_body == {"question": text}
        assert text.startswith(original.text + "\n")
        blocks.append(text.removeprefix(original.text + "\n"))
    assert blocks[0] == blocks[1]
    assert json.loads(blocks[0].splitlines()[-1]) == [
        {"name": name, "definition": definition, "unit": unit, "excludes": excludes}
        for _, name, definition, unit, excludes in METRICS
    ]

    sent = json.dumps([native_requests, vendor_requests])
    for hidden in (
        *(q.id for q in planned),
        *(q.origin for q in planned),
        *(m["id"] for m in doc["metrics"]),
        str(planned[0].expected),
        doc["generator"]["data_sha256"],
        "829314.91",
        "secret_fee",
        "hidden_ledger",
        "hidden_fee_column",
        "Hidden ledger",
        "Hidden refusal reason",
        "Royalties",
        "Artist fees",
        "USD",
        "Demos",
    ):
        assert hidden not in sent
