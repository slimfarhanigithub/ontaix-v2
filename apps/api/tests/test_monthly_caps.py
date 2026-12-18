"""The monthly caps of the language model and of OCR: counted per organization and per calendar
month, and at the cap each step is skipped without a call to the provider and says why.

Each case writes the month's usage as the product counts it (`llm_month_usage`, one row per
organization and month), at the cap, for this organization this month, for this organization
last month, or for another organization this month, then runs the real step through the API.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

import httpx
import pytest
from sqlalchemy import text

from app.clients import db_client
from app.clients.ocr_client import set_ocr_client
from app.services import document_extraction_runner_service
from app.utilities.clock import get_clock
from tests.conftest import TenantFixture, make_tenant
from tests.llm_fakes import FakeLlmClient, recorded
from tests.test_concept_expansion import SALES_ANSWER, expand
from tests.test_document_extraction import OUTLINE, SECTIONS, imported, start
from tests.test_document_extraction import no_waiting_jobs as no_waiting_jobs  # noqa: F401
from tests.test_import_formats import FakeOcr, _import_count
from tests.test_imports import pdf, upload
from tests.test_teach import set_settings
from tests.test_teach_extraction import FIRST, add_company, teach

pytestmark = pytest.mark.asyncio(loop_scope="session")

TOKEN_CAP = 2_000_000
PAGE_CAP = 10
# Whose usage is at the cap: this organization this month, this organization last month, or
# another organization this month. Only the first stops the step.
WHERE_AT_CAP = ("this month", "last month", "another organization")


def _this_month() -> date:
    now = get_clock().now()
    return date(now.year, now.month, 1)


def _last_month() -> date:
    month = _this_month()
    return date(month.year - 1, 12, 1) if month.month == 1 else date(month.year, month.month - 1, 1)


async def _usage_at_cap(tenant: TenantFixture, where: str, **counted: int) -> uuid.UUID:
    """Write the usage at the cap where stated; the organization whose row it is."""
    owner = (await make_tenant()).tenant_id if where == "another organization" else tenant.tenant_id
    month = _last_month() if where == "last month" else _this_month()
    columns = ", ".join(counted)
    values = ", ".join(f":{c}" for c in counted)
    async with db_client.get_platform_session_factory()() as s:
        await s.execute(
            text(
                f"INSERT INTO ontaix.llm_month_usage (tenant_id, month, {columns})"
                f" VALUES (:t, :m, {values})"
            ),
            {"t": owner, "m": month, **counted},
        )
        await s.commit()
    return owner


async def _counted(tenant_id: uuid.UUID, month: date) -> tuple[int, int] | None:
    async with db_client.get_platform_session_factory()() as s:
        row = (
            await s.execute(
                text(
                    "SELECT tokens, ocr_pages FROM ontaix.llm_month_usage"
                    " WHERE tenant_id = :t AND month = :m"
                ),
                {"t": tenant_id, "m": month},
            )
        ).first()
    return (int(row[0]), int(row[1])) if row else None


async def _caps(tenant: TenantFixture) -> None:
    await set_settings(tenant, llm_monthly_token_cap=TOKEN_CAP, ocr_monthly_page_cap=PAGE_CAP)


async def _counts_only_its_own_month(
    tenant: TenantFixture, where: str, owner: uuid.UUID, unit: int
) -> None:
    """A step that ran counted its use in this organization's row of this month, and left the
    row at the cap untouched."""
    counted = await _counted(tenant.tenant_id, _this_month())
    assert counted is not None and counted[unit] > 0
    at_cap = await _counted(owner, _last_month() if where == "last month" else _this_month())
    assert at_cap == ((TOKEN_CAP, 0) if unit == 0 else (0, PAGE_CAP))


# proves: FR-CAP-13 [part]
@pytest.mark.parametrize("where", WHERE_AT_CAP)
async def test_teaching_a_sentence_stops_at_the_monthly_cap_of_its_organization_only(
    client: httpx.AsyncClient, tenant: TenantFixture, fake_llm: FakeLlmClient, where: str
) -> None:
    company_id, _ = await add_company(tenant, "Insight")
    await _caps(tenant)
    owner = await _usage_at_cap(tenant, where, tokens=TOKEN_CAP)
    fake_llm.answer(recorded("insight_sells_services"))

    result = await teach(client, tenant, company_id, FIRST)

    if where == "this month":
        assert (result["llmOutcome"], result["degraded"], result["drafts"]) == (
            "budget_exhausted",
            True,
            [],
        )
        assert fake_llm.requests == []
        assert await _counted(tenant.tenant_id, _this_month()) == (TOKEN_CAP, 0)
    else:
        assert result["llmOutcome"] == "used" and result["drafts"]
        assert len(fake_llm.requests) == 1
        await _counts_only_its_own_month(tenant, where, owner, 0)


# proves: FR-CAP-13 [part]
@pytest.mark.parametrize("where", WHERE_AT_CAP)
async def test_expand_stops_at_the_monthly_cap_of_its_organization_only(
    client: httpx.AsyncClient, tenant: TenantFixture, fake_llm: FakeLlmClient, where: str
) -> None:
    await _caps(tenant)
    owner = await _usage_at_cap(tenant, where, tokens=TOKEN_CAP)
    fake_llm.answer(SALES_ANSWER)

    response = await expand(client, tenant, str(tenant.root_id))

    assert response.status_code == 200, response.text
    body = response.json()
    if where == "this month":
        assert (body["llmOutcome"], body["degraded"], body["drafts"]) == (
            "budget_exhausted",
            True,
            [],
        )
        assert fake_llm.requests == []
    else:
        assert body["llmOutcome"] != "budget_exhausted"
        assert len(fake_llm.requests) == 1
        await _counts_only_its_own_month(tenant, where, owner, 0)


# proves: FR-CAP-13 [part]
@pytest.mark.parametrize("where", WHERE_AT_CAP)
async def test_reading_a_whole_document_stops_at_the_monthly_cap_of_its_organization_only(
    client: httpx.AsyncClient, tenant: TenantFixture, fake_llm: FakeLlmClient, where: str
) -> None:
    await _caps(tenant)
    owner = await _usage_at_cap(tenant, where, tokens=TOKEN_CAP)
    import_id = await imported(client, tenant)
    started = await start(client, tenant, import_id)
    assert started.status_code == 202, started.text
    fake_llm.answer(OUTLINE, SECTIONS)

    await document_extraction_runner_service.run_once()

    job = (
        await client.get(f"/extractions/{started.json()['id']}", headers=tenant.builder.headers)
    ).json()
    if where == "this month":
        assert (job["state"], job["failureReason"]) == ("failed", "budget_exhausted")
        assert fake_llm.requests == []
    else:
        assert (job["state"], job["failureReason"]) == ("succeeded", None)
        assert len(fake_llm.requests) == 2
        await _counts_only_its_own_month(tenant, where, owner, 0)


# proves: FR-CAP-13 [part]
@pytest.mark.parametrize("where", WHERE_AT_CAP)
async def test_ocr_stops_at_the_monthly_page_cap_of_its_organization_only(
    client: httpx.AsyncClient, tenant: TenantFixture, where: str
) -> None:
    fake = FakeOcr({1: "A scanned page lists every machine."})
    set_ocr_client(fake)
    try:
        await _caps(tenant)
        owner = await _usage_at_cap(tenant, where, ocr_pages=PAGE_CAP)

        response = await upload(client, tenant.builder, "scan.pdf", pdf([""]))

        if where == "this month":
            assert response.status_code == 429, response.text
            assert response.json()["code"] == "ocr_monthly_cap_reached"
            assert fake.requests == []
        else:
            assert response.status_code == 200, response.text
            assert len(fake.requests) == 1
            await _counts_only_its_own_month(tenant, where, owner, 1)
    finally:
        set_ocr_client(None)


# proves: FR-CAP-13 [part]
async def test_ocr_at_its_monthly_cap_tells_the_person_so(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """A document over the monthly OCR cap is refused whole, its text pages too, and the answer
    is not the answer of OCR turned off: the person is told the month's OCR pages are used up."""
    set_ocr_client(None)
    off = await upload(client, tenant.builder, "scan.pdf", pdf([""]))
    fake = FakeOcr({2: "A scanned page lists every machine."})
    set_ocr_client(fake)
    try:
        await _caps(tenant)
        await _usage_at_cap(tenant, "this month", ocr_pages=PAGE_CAP)
        capped = await upload(
            client, tenant.builder, "mixed.pdf", pdf(["A warehouse holds finished stock.", ""])
        )
    finally:
        set_ocr_client(None)

    assert off.status_code == 503, off.text
    assert off.json()["code"] == "unavailable"
    assert capped.status_code == 429, capped.text
    assert fake.requests == []
    assert await _import_count(tenant) == 0
    told = capped.json()
    assert told["code"] == "ocr_monthly_cap_reached"
    assert "month" in told["detail"].lower(), told
    # Retry-After counts the seconds to the first instant of the next calendar month (UTC).
    now = get_clock().now().astimezone(UTC)
    first = datetime(now.year + (now.month == 12), now.month % 12 + 1, 1, tzinfo=UTC)
    left = (first - now).total_seconds()
    retry_after = int(capped.headers["Retry-After"])
    assert left - 60 < retry_after <= left + 1, (retry_after, left)
