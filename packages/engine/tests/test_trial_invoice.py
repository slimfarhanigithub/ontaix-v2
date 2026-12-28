"""Evaluate the two archived Q13 proposals against independently varied synthetic invoices.

Use integer cents in SQLite. Input references are decimal digits or null, so SQLite's
CAST and Trino's TRY_CAST agree here. No trial score or proposal is updated.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import sqlglot
from sqlglot import exp

from tests.drafting_reference import reference_data
from tests.test_trial_drafting import LocalChecker, _draft
from trial import questions, truth
from trial.score_drafting import score_draft

EVIDENCE = Path(__file__).resolve().parents[3] / "docs" / "trials" / "T-001"
type Invoice = tuple[int, str | None, int]


def _statement(engine: str, *, unqualified: bool = False) -> str:
    payload = json.loads((EVIDENCE / f"drafting-{engine}.json").read_text(encoding="utf-8"))
    (row,) = [row for row in payload["rows"] if row["id"] == "Q13"]
    assert row["origin"] == "rules.R12"
    (query,) = sqlglot.parse(row["sql"], read="trino")
    assert isinstance(query, exp.Select)
    for table in query.find_all(exp.Table):
        assert (table.catalog, table.db) in {("fin", "dbo"), ("erp", "purchasing"), ("", "dbo")}
        table.set("catalog", None)
        if unqualified:
            table.set("db", None)
    return query.sql(dialect="sqlite")


def _reference(invoices: list[Invoice], orders: dict[str, int]) -> set[int]:
    # R12 compares the exact textual reference and strictly more than two percent.
    return {
        invoice
        for invoice, ref, amount in invoices
        if ref is not None and ref in orders and amount > Decimal(orders[ref]) * Decimal("1.02")
    }


def _matching(db: sqlite3.Connection, sql: str, invoices: list[Invoice]) -> set[int]:
    """Recover which records contributed by running the same count on each singleton."""
    db.execute("DELETE FROM dbo.invoice")
    db.executemany("INSERT INTO dbo.invoice VALUES (?, ?, ?)", invoices)
    [(count,)] = db.execute(sql).fetchall()
    matched: set[int] = set()
    for entry in invoices:
        db.execute("DELETE FROM dbo.invoice")
        db.execute("INSERT INTO dbo.invoice VALUES (?, ?, ?)", entry)
        [(hit,)] = db.execute(sql).fetchall()
        assert hit in (0, 1)
        if hit:
            matched.add(entry[0])
    assert len(matched) == count
    return matched


def test_equal_invoice_counts_can_hide_a_different_set_of_records() -> None:
    native, nvidia = _statement("native"), _statement("nvidia")
    orders = {str(n): 10_000 for n in range(101, 105)} | {"105": 20_000, "106": 18_000}
    invoices: list[Invoice] = [
        (1, "101", 10_000),
        (2, "102", 10_200),
        (3, "103", 10_201),
        (4, "104", 10_199),
        (5, "105", 20_700),
        (6, "106", 15_000),
        (7, None, 10_000),
        (8, "777", 50_000),
    ]
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            ATTACH DATABASE ':memory:' AS dbo;
            ATTACH DATABASE ':memory:' AS purchasing;
            CREATE TABLE purchasing.po_header(po_id INTEGER PRIMARY KEY, net_val INTEGER);
            CREATE TABLE dbo.invoice(invoice_id INTEGER, purchase_order_number TEXT, amount_net INTEGER);
            CREATE TABLE dbo.invoice_line(invoice_id INTEGER, line_amount INTEGER);
        """)
        db.executemany("INSERT INTO purchasing.po_header VALUES (?, ?)", orders.items())
        db.executemany(
            "INSERT INTO dbo.invoice_line VALUES (?, ?)",
            [(i, n) for i, _, n in invoices if i != 5] + [(5, 10_350), (5, 10_350)],
        )
        expected = _reference(invoices, orders)
        assert expected == {3, 5}
        assert _matching(db, native, invoices) == expected
        assert not _matching(db, nvidia, invoices)

        # Only invoice lines change. The question still asks about order values.
        db.execute("UPDATE dbo.invoice_line SET line_amount = 10000 WHERE invoice_id IN (3, 6)")
        found = _matching(db, nvidia, invoices)
        assert found == {3, 6} and len(found) == len(expected) and found != expected
        assert _matching(db, native, invoices) == expected
        db.execute("INSERT INTO dbo.invoice_line VALUES (3, 10000)")
        assert _matching(db, nvidia, invoices) == {6}
        assert _matching(db, native, invoices) == expected

        # A change in the actual order should affect membership even if the total ties.
        orders["105"] = 21_000
        db.execute("UPDATE purchasing.po_header SET net_val = 21000 WHERE po_id = 105")
        expected = _reference(invoices, orders)
        assert expected == {3}
        assert _matching(db, native, invoices) == expected
        assert _matching(db, nvidia, invoices) == {6}

        # A text key with a leading zero has no exact match. A numeric cast collapses it.
        invoices.append((9, "0101", 10_300))
        assert _reference(invoices, orders) == expected
        assert _matching(db, native, invoices) == expected | {9}


def test_measured_membership_matches_the_two_archived_queries_and_the_generated_inputs() -> None:
    data = json.loads((EVIDENCE / "hybrid" / "invoice-checks.json").read_text(encoding="utf-8"))
    for name in ("native", "nvidia"):
        parsed = sqlglot.parse_one(data["queries"][name], read="trino")
        assert parsed.sql(dialect="sqlite") == _statement(name, unqualified=True)

    # Recompute the three selections from the generated references and amounts independently.
    assert data["rows"] == 10_000
    orders = {str(n): 10_000 for n in range(1, data["rows"] + 1)}
    invoices: list[Invoice] = []
    for n in range(1, data["rows"] + 1):
        ref = {4: f"0{n}", 5: None, 6: "unknown", 7: "99999", 8: f" {n} "}.get(n % 10, str(n))
        amount = {0: 10_199, 1: 10_200, 2: 10_201}.get(n % 10, 10_300)
        invoices.append((n, ref, amount))
    expected = _reference(invoices, orders)
    assert len(expected) == data["expected"]
    native = {
        n
        for n, ref, amount in invoices
        if ref and ref.strip().isdigit() and str(int(ref)) in orders and amount > 10_200
    }
    observed = {(row["variant"], row["engine"]): row for row in data["results"]}
    assert len(data["results"]) == len(observed) == 9
    for variant in ("match invoice", "same count other records", "all low"):
        vendor = set()
        for n, _, amount in invoices:
            low = variant == "all low" or (variant == "same count other records" and n % 10 in (4, 5, 6))
            line = 10_000 if low else amount
            if amount * 100 > line * 102:
                vendor.add(n)
        for engine, selected in (("native", native), ("nvidia", vendor), ("text comparison", expected)):
            row = observed[variant, engine]
            assert row["count"] == len(selected)
            assert row["correct"] == len(selected & expected)
            assert row["missed"] == len(expected - selected)
            assert row["extra"] == len(selected - expected)


def test_the_archived_invoice_line_draft_gets_no_credit_for_the_right_total_on_unrelated_invoices() -> None:
    orders = {"611": 15_000, "723": 20_000}
    invoices: list[Invoice] = [
        (11, "611", 15_500),
        (29, "723", 20_400),
        (37, "723", 20_401),
        (48, "0611", 19_999),
        (57, None, 18_000),
    ]
    doc = reference_data()
    model = doc["reference_model"]
    for concept, source, table, key, column in (
        ("Invoice", "fin", "dbo.invoice", "invoice_id", "amount_net"),
        ("Line", "fin", "dbo.invoice_line", "line_id", "line_amount"),
        ("Header", "erp", "purchasing.po_header", "po_id", "net_val"),
    ):
        model["concepts"].append(
            dict(
                concept=concept,
                source=source,
                table=table,
                key=[key],
                properties=[dict(property="Amount", column=column)],
            )
        )
    model["relationships"].extend(
        [
            dict(
                relationship="Billed",
                column="dbo.invoice.purchase_order_number",
                refers_to="purchasing.po_header.po_id",
            ),
            dict(
                relationship="Part of",
                column="dbo.invoice_line.invoice_id",
                refers_to="dbo.invoice.invoice_id",
            ),
        ]
    )
    release = truth.release_catalog(doc)
    expected = _reference(invoices, orders)
    assert expected == {11, 37}
    question = replace(
        next(q for q in questions.build(doc) if q.id == "Q13"), expected=Decimal(len(expected))
    )
    vendor = _statement("nvidia", unqualified=True)
    text_key = """SELECT count(*) FROM invoice i JOIN po_header p
                   ON i.purchase_order_number = CAST(p.po_id AS VARCHAR)
                   WHERE 100*i.amount_net > 102*p.net_val"""
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            ATTACH DATABASE ':memory:' AS dbo;
            CREATE TABLE po_header(po_id INTEGER PRIMARY KEY, net_val INTEGER);
            CREATE TABLE dbo.invoice(invoice_id INTEGER, purchase_order_number TEXT, amount_net INTEGER);
            CREATE TABLE dbo.invoice_line(
                line_id INTEGER PRIMARY KEY, invoice_id INTEGER, line_amount INTEGER
            );
        """)
        db.executemany("INSERT INTO po_header VALUES (?,?)", orders.items())
        db.executemany(
            "INSERT INTO dbo.invoice_line(invoice_id,line_amount) VALUES (?,?)",
            [(11, 15500), (29, 10000), (37, 20401), (48, 12000), (57, 18000)],
        )
        assert _matching(db, vendor, invoices) == {29, 48}
        assert _matching(db, text_key, invoices) == expected
        db.execute("DELETE FROM dbo.invoice")
        db.executemany("INSERT INTO dbo.invoice VALUES (?,?,?)", invoices)
        db.execute("PRAGMA query_only=ON")
        for sql, credit in ((text_key, True), (vendor, False)):
            checker = LocalChecker(db)
            row = score_draft(question, _draft(sql), release, checker)
            assert [call for call, _ in checker.calls] == ["plan", "read"]
            assert row["in_release_catalog"] and row["plan_validated"] and not row["run_error"]
            assert row["figure"] == str(len(expected))
            assert row["correct"] is credit


def _ids(keys: set[int]) -> str:
    return sha256("".join(f"{key}\n" for key in sorted(keys)).encode("ascii")).hexdigest()


def test_invoice_replay_agrees_with_independent_membership_including_the_tied_totals() -> None:
    report = json.loads((EVIDENCE / "hybrid" / "invoice-sources.json").read_text(encoding="utf-8"))
    low_lines = {"split": (), "disjoint": (8, 9, 10, 11), "mixed": (1, 3, 7, 12), "repriced": (1, 3, 7, 12)}
    assert [v["name"] for v in report["variants"]] == list(low_lines)
    assert (report["orders"], report["invoices"], report["lines"]) == (3072, 49152, 98304)
    invoices: list[Invoice] = []
    original: dict[str, int] = {}
    changed: dict[str, int] = {}
    offsets = (1, 5, 400, 7000, 0, -1, -250, 10, 10, 10, 10, 10, 10, 10, 0, -1000)
    for k in range(1, 3073):
        key = str(2**53 + 1 + 7 * k)
        original[key] = 50 * (100 + 193 * k % 1201)
        changed[key] = original[key] + (500, -100, 0)[k % 3]
        refs = {
            8: "0" + key,
            9: "+" + key,
            10: f" {key} ",
            11: None,
            12: "8888",
            13: "X" + key,
            14: "000" + key,
        }
        for slot, delta in enumerate(offsets, 1):
            invoices.append((16 * k + slot, refs.get(slot, key), original[key] + original[key] // 50 + delta))

    # Integer conversion is evaluated separately from the rule's exact textual comparison.
    numeric = [
        (i, str(int(ref)) if ref and ref.strip().lstrip("+").isdigit() else None, n) for i, ref, n in invoices
    ]
    previous = _reference(invoices, original)
    for variant in report["variants"]:
        name = variant["name"]
        orders = changed if name == "repriced" else original
        expected = _reference(invoices, orders)
        assert len(expected) == len(previous) == variant["reference_count"]
        assert (expected != previous) == (name == "repriced")
        assert _ids(expected) == variant["reference_ids_sha256"]
        line_comparison = set()
        for i, _, amount in invoices:
            total = 100 if (i - 1) % 16 + 1 in low_lines[name] else amount
            if Decimal(amount) > Decimal(total) * Decimal("1.02"):
                line_comparison.add(i)
        candidates = {
            "native": _reference(numeric, orders),
            "nvidia": line_comparison,
            "text comparison": expected,
        }
        assert variant["results"].keys() == candidates.keys()
        for provider, selected in candidates.items():
            row = variant["results"][provider]
            assert _ids(selected) == row["selected_ids_sha256"]
            assert (row["count"], row["matched"], row["extra"], row["missed"]) == (
                len(selected),
                len(selected & expected),
                len(selected - expected),
                len(expected - selected),
            )
            admitted = provider != "native"
            assert row["membership_release"] == ("typed" if admitted else "original")
            assert row["typed"] == {
                "catalog": admitted,
                "planned": True if admitted else None,
                "figure": str(len(selected)) if admitted else None,
                "correct": admitted and selected == expected,
            }
