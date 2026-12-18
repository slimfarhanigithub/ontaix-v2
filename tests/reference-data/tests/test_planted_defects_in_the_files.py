"""US-140: the files the generator writes hold the planted defects the truth file states,
counted here with the csv module, independently of the DuckDB queries that wrote the truth file."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# proves: US-140/C1
def test_us140_the_generated_files_hold_every_planted_defect_of_the_truth_file(generated, truth):
    d = truth["defects"]

    orders = _rows(generated / "erp" / "purchasing.po_header.csv")
    missing = sum(1 for r in orders if r["promised_date"] == "")
    assert (missing, len(orders)) == (d["missing_promised_dates"]["missing"], d["missing_promised_dates"]["rows"])
    assert missing > 0

    by_vat = Counter(r["vat_no"] for r in _rows(generated / "erp" / "masterdata.vendor.csv"))
    groups = {vat: n for vat, n in by_vat.items() if n > 1}
    assert len(groups) == d["duplicate_suppliers"]["groups"] > 0
    assert sum(groups.values()) == d["duplicate_suppliers"]["rows_in_groups"]

    invoices = {r["invoice_id"] for r in _rows(generated / "fin" / "dbo.invoice.csv")}
    orphans = [r for r in _rows(generated / "fin" / "dbo.invoice_line.csv") if r["invoice_id"] not in invoices]
    assert len(orphans) == d["orphan_invoice_lines"]["orphan_lines"] > 0
    assert len({r["invoice_id"] for r in orphans}) == d["orphan_invoice_lines"]["missing_invoices"]

    receipts = Counter(r["we_nr"] for r in _rows(generated / "wms" / "wareneingang.csv"))
    duplicated = {int(k): n for k, n in receipts.items() if n > 1}
    assert sorted(duplicated) == d["non_unique_key"]["values"]
    assert sum(duplicated.values()) == d["non_unique_key"]["rows_with_duplicated_values"]
