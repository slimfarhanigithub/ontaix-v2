"""Declares the files of the `contracts` data source as tables of the Hive catalog `contracts`.

Trino has no plain file connector: the Hive connector reads the files where they are (a read-only mount
of the volume refdata-files) and keeps only their table definitions, in a file metastore inside the
container. The definitions are lost when the container is recreated, so the trial declares them at the
start of each run. No data is written: the tables are external, and writes to them are refused.
"""

from __future__ import annotations

from trial import trino_client

STATEMENTS = [
    "CREATE SCHEMA IF NOT EXISTS contracts.files",
    """CREATE TABLE IF NOT EXISTS contracts.files.supplier_contracts (
         contract_id varchar, vendor_id bigint, valid_from date, valid_to date, signed_on date,
         penalty_rate_pct_per_week decimal(5,2), penalty_cap_pct decimal(5,2),
         negotiated_discount_pct decimal(5,2), currency_code varchar)
       WITH (format = 'PARQUET', external_location = 'local:///refdata/contracts')""",
    # The CSV format of the Hive connector reads every column as text; the view gives them their types.
    """CREATE TABLE IF NOT EXISTS contracts.files.price_lists_raw (
         vendor_id varchar, mat_no varchar, valid_month varchar, unit_price_eur varchar)
       WITH (format = 'CSV', skip_header_line_count = 1,
             external_location = 'local:///refdata/contracts/price_lists')""",
    """CREATE OR REPLACE VIEW contracts.files.price_lists SECURITY INVOKER AS
       SELECT CAST(vendor_id AS bigint) AS vendor_id, mat_no, CAST(valid_month AS date) AS valid_month,
              CAST(unit_price_eur AS decimal(11,2)) AS unit_price_eur
       FROM contracts.files.price_lists_raw""",
]


def declare() -> None:
    con = trino_client.connect()
    cur = con.cursor()
    for statement in STATEMENTS:
        cur.execute(statement)
        cur.fetchall()
    con.close()
