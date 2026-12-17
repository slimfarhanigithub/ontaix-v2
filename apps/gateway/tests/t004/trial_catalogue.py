"""The in-process model catalogue of trial T-004, for the trial tests only.

It stands in for the Live release a wave 4 gateway reads through the API. It holds three generic
concepts and one metric written for the trial, belongs to one trial organization, and holds no
client data. Nothing outside `tests/` imports it.
"""

from __future__ import annotations

from app.models.catalogue.concept import Concept
from app.models.catalogue.concept_summary import ConceptSummary
from app.models.catalogue.metric_summary import MetricSummary

TRIAL_ORGANIZATION_ID = "0b6f4f43-5b8f-4c1e-9d55-7f2b0c6a1e01"
TRIAL_RELEASE = "trial-t004-release-1"

INVOICE_ID = "5f0c2a1e-8d3b-4a7e-9c61-2b4d6e8f0a11"
CUSTOMER_ID = "7a1d3c5e-9b2f-4e6a-8c0d-1f3b5d7e9a22"
SUPPLIER_ID = "9c3e5a7b-1d4f-4a8c-a2e6-3b5d7f9a1c33"
OVERDUE_METRIC_ID = "2e4a6c8d-3f5b-4c7e-9a1d-5b7d9f1a3c44"

_CONCEPTS = (
    Concept(
        id=INVOICE_ID,
        label="Invoice",
        definition="A request for payment sent to a customer for goods or services delivered.",
        properties=("number", "issue date", "due date", "amount", "status"),
        release=TRIAL_RELEASE,
    ),
    Concept(
        id=CUSTOMER_ID,
        label="Customer",
        definition="A party that buys goods or services and receives invoices.",
        properties=("name", "country", "credit limit"),
        release=TRIAL_RELEASE,
    ),
    Concept(
        id=SUPPLIER_ID,
        label="Supplier",
        definition="A party that sells goods or services and sends invoices to be paid.",
        properties=("name", "country", "payment terms"),
        release=TRIAL_RELEASE,
    ),
)

_METRICS = (
    MetricSummary(
        id=OVERDUE_METRIC_ID,
        label="Overdue invoices",
        concept_id=INVOICE_ID,
        release=TRIAL_RELEASE,
    ),
)


class TrialCatalogue:
    """Searches labels and definitions of the trial concepts, for the trial organization only."""

    async def search_concepts(
        self, organization_id: str, query: str, limit: int
    ) -> list[ConceptSummary]:
        if organization_id != TRIAL_ORGANIZATION_ID:
            return []
        needle = query.casefold()
        found = [
            ConceptSummary(
                id=concept.id,
                label=concept.label,
                definition=concept.definition,
                release=concept.release,
            )
            for concept in _CONCEPTS
            if needle in concept.label.casefold() or needle in concept.definition.casefold()
        ]
        return found[:limit]

    async def get_concept(self, organization_id: str, concept_id: str) -> Concept | None:
        if organization_id != TRIAL_ORGANIZATION_ID:
            return None
        return next((concept for concept in _CONCEPTS if concept.id == concept_id), None)

    async def list_metrics(
        self, organization_id: str, concept_id: str | None
    ) -> list[MetricSummary]:
        if organization_id != TRIAL_ORGANIZATION_ID:
            return []
        return [m for m in _METRICS if concept_id is None or m.concept_id == concept_id]
