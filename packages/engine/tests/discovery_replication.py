"""Synthetic property conflicts with independently specified bindings and fixed parent tables.

Each column after the true one is another field in the same table. Some are the true
bindings of neighbouring properties, so a discovery run can reuse a column by mistake.
The experiment varies proposals, not the schema or the requested properties. Its frequencies
are controlled inputs for comparing decisions, not measurements of either discovery engine.
"""

from collections.abc import Iterator
from itertools import product
from random import Random
from typing import NamedTuple

from ontaix_engine.models.candidates import ConceptCandidate, DiscoveryResult, PropertyCandidate
from ontaix_engine.models.catalog import TableRef


class _Field(NamedTuple):
    label: str
    column: str
    alternative: str
    second_alternative: str


def _schema(
    schema: str, table: str, key: str, concept: str, *fields: _Field
) -> tuple[ConceptCandidate, tuple[_Field, ...]]:
    ref = TableRef(source="warehouse", schema_name=schema, table=table)
    return ConceptCandidate(concept=concept, table=ref, key=(key,)), fields


_SCHEMAS = (
    _schema(
        "rental",
        "vehicle_hires",
        "hire_id",
        "Vehicle hire",
        _Field("Pickup branch", "pickup_branch", "return_branch", "booking_branch"),
        _Field("Return branch", "return_branch", "pickup_branch", "planned_return_branch"),
        _Field("Pickup time", "collected_at", "pickup_due_at", "booked_at"),
        _Field("Return time", "returned_at", "return_due_at", "collected_at"),
        _Field("Initial mileage", "odo_out", "odo_in", "miles_included"),
        _Field("Final mileage", "odo_in", "odo_out", "miles_driven"),
        _Field("Daily rate", "daily_rate", "daily_rate_list", "hourly_rate"),
        _Field("Deposit", "deposit_amount", "deposit_refund", "total_amount"),
    ),
    _schema(
        "energy",
        "meter_reads",
        "read_id",
        "Meter reading",
        _Field("Meter number", "MeterNo", "MeterModelNo", "SiteNo"),
        _Field("Site number", "SiteNo", "BillingSiteNo", "MeterNo"),
        _Field("Reading time", "ReadTimeUtc", "UploadTimeUtc", "PrevReadTimeUtc"),
        _Field("Upload time", "UploadTimeUtc", "ReadTimeUtc", "UploadStartUtc"),
        _Field("Energy imported", "ImportKWh", "ExportKWh", "PrevImportKWh"),
        _Field("Energy exported", "ExportKWh", "ImportKWh", "NetKWh"),
        _Field("Peak demand", "MaxKW", "PrevMaxKW", "AvgKW"),
        _Field("Quality flag", "QualityFlag", "PrevQualityFlag", "EstimateFlag"),
    ),
    _schema(
        "library",
        "circulation",
        "txn_no",
        "Book loan",
        _Field("Copy number", "copy_no", "shelf_no", "edition_no"),
        _Field("Borrower", "patron_id", "proxy_patron_id", "staff_id"),
        _Field("Loan date", "issued_on", "renewed_on", "reserved_on"),
        _Field("Due date", "due_date", "original_due_date", "issued_on"),
        _Field("Renewal count", "renewals", "renewal_limit", "prior_renewals"),
        _Field("Return date", "checked_in_on", "due_date", "renewed_on"),
        _Field("Fine charged", "fine_charged", "fine_paid", "fine_waived"),
        _Field("Fine paid", "fine_paid", "fine_charged", "fine_due"),
    ),
    _schema(
        "press",
        "print_runs",
        "run_no",
        "Print run",
        _Field("Press code", "press_code", "press_model_code", "line_code"),
        _Field("Paper grade", "stock_grade", "paper_grade_requested", "stock_code"),
        _Field("Start time", "start_time", "setup_start_time", "stop_time"),
        _Field("End time", "stop_time", "expected_end_time", "start_time"),
        _Field("Planned copies", "target_qty", "printed_qty", "ordered_qty"),
        _Field("Printed copies", "printed_qty", "target_qty", "packed_qty"),
        _Field("Rejected copies", "scrap_qty", "rework_qty", "printed_qty"),
        _Field("Ink used", "ink_ml", "ink_remaining_ml", "ink_estimate_ml"),
    ),
)


def _pairs(
    parent: ConceptCandidate, field: _Field, rng: Random
) -> list[tuple[PropertyCandidate | None, PropertyCandidate | None]]:
    def proposal(column: str) -> PropertyCandidate:
        return PropertyCandidate(
            concept=parent.concept, property=field.label, table=parent.table, column=column
        )

    # Cross identical choices for each side. Weight the true binding to include mostly correct runs.
    choices = (proposal(field.column),) * 5 + (
        proposal(field.alternative),
        proposal(field.second_alternative),
        None,
    )
    pairs = list(product(choices, choices))
    rng.shuffle(pairs)
    return pairs


def cases() -> Iterator[tuple[str, DiscoveryResult, DiscoveryResult, dict[tuple[str, str], str]]]:
    """Visit every pair for every field, shuffling independently to vary the surrounding proposals."""
    for parent, fields in _SCHEMAS:
        expected = {(parent.concept, field.label): field.column for field in fields}
        rng = Random(parent.table.qualified)
        schedules = [_pairs(parent, field, rng) for field in fields]
        for index, row in enumerate(zip(*schedules, strict=True)):
            vendor, native = zip(*row, strict=True)
            yield (
                f"{parent.table.qualified}/{index:02d}",
                DiscoveryResult(
                    engine="nvidia-auto-ontology",
                    concepts=(parent,),
                    properties=tuple(p for p in vendor if p is not None),
                ),
                DiscoveryResult(
                    engine="native",
                    concepts=(parent,),
                    properties=tuple(p for p in native if p is not None),
                ),
                expected.copy(),
            )
