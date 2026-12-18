"""Loads the generated files into the engines of deploy/compose/reference-data.yaml.

The files sit in a volume that every engine mounts read-only at /refdata, so each engine reads them
itself (PostgreSQL COPY, SQL Server BULK INSERT, MySQL LOAD DATA). Each source gets a read-only
account for the product. A marker in the database refdata_meta records the seed and the digest of
what was loaded, so a second start loads nothing.

TPC-H is generated and loaded only when asked: REFDATA_WITH_TPCH=1, or `--source tpch`. Its licence
(TPC End User License Agreement, clause 3) allows its use only on machines the team controls, so a
run that sets nothing, such as one on a hosted CI runner, never generates it.
"""

from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path

import pg8000.native
import pymysql
import pytds

from refdata import scripts

logger = logging.getLogger(__name__)
# The SQL Server driver logs every statement at INFO, passwords included: keep it quiet.
logging.getLogger("pytds").setLevel(logging.WARNING)

READER = "ontaix_reader"
ENGINE_ROOT = "/refdata"

TPCH_DDL = [
    "CREATE TABLE region (r_regionkey INTEGER PRIMARY KEY, r_name CHAR(25) NOT NULL, r_comment VARCHAR(152))",
    "CREATE TABLE nation (n_nationkey INTEGER PRIMARY KEY, n_name CHAR(25) NOT NULL, n_regionkey INTEGER NOT NULL, "
    "n_comment VARCHAR(152))",
    "CREATE TABLE supplier (s_suppkey INTEGER PRIMARY KEY, s_name CHAR(25) NOT NULL, s_address VARCHAR(40) NOT NULL, "
    "s_nationkey INTEGER NOT NULL, s_phone CHAR(15) NOT NULL, s_acctbal DECIMAL(15,2) NOT NULL, "
    "s_comment VARCHAR(101) NOT NULL)",
    "CREATE TABLE customer (c_custkey INTEGER PRIMARY KEY, c_name VARCHAR(25) NOT NULL, "
    "c_address VARCHAR(40) NOT NULL, c_nationkey INTEGER NOT NULL, c_phone CHAR(15) NOT NULL, "
    "c_acctbal DECIMAL(15,2) NOT NULL, "
    "c_mktsegment CHAR(10) NOT NULL, c_comment VARCHAR(117) NOT NULL)",
    "CREATE TABLE part (p_partkey INTEGER PRIMARY KEY, p_name VARCHAR(55) NOT NULL, p_mfgr CHAR(25) NOT NULL, "
    "p_brand CHAR(10) NOT NULL, p_type VARCHAR(25) NOT NULL, p_size INTEGER NOT NULL, p_container CHAR(10) NOT NULL, "
    "p_retailprice DECIMAL(15,2) NOT NULL, p_comment VARCHAR(23) NOT NULL)",
    "CREATE TABLE partsupp (ps_partkey INTEGER NOT NULL, ps_suppkey INTEGER NOT NULL, ps_availqty INTEGER NOT NULL, "
    "ps_supplycost DECIMAL(15,2) NOT NULL, ps_comment VARCHAR(199) NOT NULL, PRIMARY KEY (ps_partkey, ps_suppkey))",
    "CREATE TABLE orders (o_orderkey BIGINT PRIMARY KEY, o_custkey INTEGER NOT NULL, o_orderstatus CHAR(1) NOT NULL, "
    "o_totalprice DECIMAL(15,2) NOT NULL, o_orderdate DATE NOT NULL, o_orderpriority CHAR(15) NOT NULL, "
    "o_clerk CHAR(15) NOT NULL, o_shippriority INTEGER NOT NULL, o_comment VARCHAR(79) NOT NULL)",
    "CREATE TABLE lineitem (l_orderkey BIGINT NOT NULL, l_partkey INTEGER NOT NULL, l_suppkey INTEGER NOT NULL, "
    "l_linenumber INTEGER NOT NULL, l_quantity DECIMAL(15,2) NOT NULL, l_extendedprice DECIMAL(15,2) NOT NULL, "
    "l_discount DECIMAL(15,2) NOT NULL, l_tax DECIMAL(15,2) NOT NULL, l_returnflag CHAR(1) NOT NULL, "
    "l_linestatus CHAR(1) NOT NULL, l_shipdate DATE NOT NULL, l_commitdate DATE NOT NULL, "
    "l_receiptdate DATE NOT NULL, l_shipinstruct CHAR(25) NOT NULL, l_shipmode CHAR(10) NOT NULL, "
    "l_comment VARCHAR(44) NOT NULL, PRIMARY KEY (l_orderkey, l_linenumber))",
]
TPCH_TABLES = ["region", "nation", "supplier", "customer", "part", "partsupp", "orders", "lineitem"]


def with_tpch() -> bool:
    """REFDATA_WITH_TPCH: 1 loads TPC-H with the other sources, 0 or unset leaves it out."""
    value = os.environ.get("REFDATA_WITH_TPCH", "0").strip()
    if value not in ("0", "1", ""):
        raise RuntimeError(f"REFDATA_WITH_TPCH must be 0 or 1, not {value!r}")
    return value == "1"


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise RuntimeError(f"environment variable {name} is not set")
    return value


def pg(database: str = "postgres") -> pg8000.native.Connection:
    return pg8000.native.Connection(
        user=env("REFDATA_PG_USER", "refdata_admin"),
        password=env("REFDATA_ADMIN_PASSWORD"),
        host=env("REFDATA_PG_HOST", "refdata-pg"),
        port=int(env("REFDATA_PG_PORT", "5432")),
        database=database,
    )


def mssql(database: str = "master"):
    return pytds.connect(
        server=env("REFDATA_MSSQL_HOST", "refdata-mssql"),
        port=int(env("REFDATA_MSSQL_PORT", "1433")),
        database=database,
        user="sa",
        password=env("REFDATA_MSSQL_SA_PASSWORD"),
        autocommit=True,
    )


def mysql(database: str | None = None):
    return pymysql.connect(
        host=env("REFDATA_MYSQL_HOST", "refdata-mysql"),
        port=int(env("REFDATA_MYSQL_PORT", "3306")),
        user="root",
        password=env("REFDATA_ADMIN_PASSWORD"),
        database=database,
        autocommit=True,
        charset="utf8mb4",
    )


def run(out: Path, source: str, force: bool, seed: int) -> None:
    from refdata import cli

    manifest_path = out / "manifest.json"
    manifest = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else None
    if manifest is None or manifest["seed"] != seed or manifest.get("code_sha256") != cli.code_digest():
        cli.generate(seed, out)
        manifest = json.loads(manifest_path.read_text("utf-8"))
    load_tpch = source == "tpch" or (source == "all" and with_tpch())
    if load_tpch and not (out / "tpch" / "lineitem.csv").exists():
        cli.tpch(out)
    if source == "all" and not load_tpch:
        logger.info("tpch not loaded: set REFDATA_WITH_TPCH=1 on a machine the team controls to load it")
    _ensure_meta()
    reader_password = env("REFDATA_READER_PASSWORD")
    digest = manifest["data_sha256"]
    # The truth file is kept before any source carries the marker of its data, so a marker always
    # has its truth file.
    _store_truth(digest, (out / "truth.json").read_text("utf-8"))
    loaders = {"erp": _load_erp, "fin": _load_fin, "wms": _load_wms, "tpch": _load_tpch}
    for name, loader in loaders.items():
        if source not in ("all", name) or (name == "tpch" and not load_tpch):
            continue
        marker = digest if name != "tpch" else "tpch-sf1"
        if not force and _marker(name) == (seed if name != "tpch" else 0, marker):
            logger.info("%s already loaded", name)
            _set_reader_password(name, reader_password)
            continue
        started = time.monotonic()
        loader(manifest, reader_password)
        _set_marker(name, seed if name != "tpch" else 0, marker)
        logger.info("%s loaded in %.1f s", name, time.monotonic() - started)


def _set_reader_password(source: str, password: str) -> None:
    """The read-only account follows the password of .env even when nothing is reloaded."""
    escaped = password.replace("'", "''")
    if source in ("erp", "tpch"):
        con = pg()
        con.run(f"ALTER ROLE {READER} WITH LOGIN PASSWORD '{escaped}'")
        con.close()
    elif source == "fin":
        with mssql() as con, con.cursor() as cur:
            cur.execute(f"ALTER LOGIN {READER} WITH PASSWORD = '{escaped}'")
    else:
        con = mysql()
        with con.cursor() as cur:
            cur.execute(f"ALTER USER '{READER}'@'%%' IDENTIFIED BY %s", (password,))
        con.close()


def _store_truth(digest: str, truth: str) -> None:
    meta = pg("refdata_meta")
    meta.run(
        """INSERT INTO truth_file (data_sha256, truth) VALUES (:d, :t)
                ON CONFLICT (data_sha256) DO UPDATE SET truth = EXCLUDED.truth, stored_at = now()""",
        d=digest,
        t=truth,
    )
    meta.close()


def _ensure_meta() -> None:
    con = pg()
    if not con.run("SELECT 1 FROM pg_database WHERE datname = 'refdata_meta'"):
        con.run("CREATE DATABASE refdata_meta")
    con.close()
    meta = pg("refdata_meta")
    meta.run("""CREATE TABLE IF NOT EXISTS load_info (source TEXT PRIMARY KEY, seed BIGINT NOT NULL,
                data_sha256 TEXT NOT NULL, loaded_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
    meta.run("""CREATE TABLE IF NOT EXISTS truth_file (data_sha256 TEXT PRIMARY KEY, truth TEXT NOT NULL,
                stored_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
    meta.run("REVOKE ALL ON DATABASE refdata_meta FROM PUBLIC")
    meta.close()


def _marker(source: str):
    meta = pg("refdata_meta")
    found = meta.run("SELECT seed, data_sha256 FROM load_info WHERE source = :s", s=source)
    meta.close()
    return tuple(found[0]) if found else None


def _set_marker(source: str, seed: int, digest: str) -> None:
    meta = pg("refdata_meta")
    meta.run(
        """INSERT INTO load_info (source, seed, data_sha256) VALUES (:s, :seed, :d)
                ON CONFLICT (source) DO UPDATE SET seed = EXCLUDED.seed, data_sha256 = EXCLUDED.data_sha256,
                loaded_at = now()""",
        s=source,
        seed=seed,
        d=digest,
    )
    meta.close()


def _recreate_pg_database(name: str) -> None:
    con = pg()
    con.run(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)")
    con.run(f"CREATE DATABASE {name} ENCODING 'UTF8' TEMPLATE template0")
    con.close()


def _pg_reader(con, database: str, schemas: list[str], password: str) -> None:
    if not con.run(f"SELECT 1 FROM pg_roles WHERE rolname = '{READER}'"):
        con.run(f"CREATE ROLE {READER} LOGIN")
    escaped = password.replace("'", "''")
    con.run(f"ALTER ROLE {READER} WITH LOGIN PASSWORD '{escaped}'")
    con.run(f"ALTER ROLE {READER} SET default_transaction_read_only = on")
    con.run(f"GRANT CONNECT ON DATABASE {database} TO {READER}")
    for s in schemas:
        con.run(f"GRANT USAGE ON SCHEMA {s} TO {READER}")
        con.run(f"GRANT SELECT ON ALL TABLES IN SCHEMA {s} TO {READER}")


def _load_erp(manifest: dict, password: str) -> None:
    _recreate_pg_database("erp")
    con = pg("erp")
    con.run("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    for s in ("masterdata", "purchasing", "logistics"):
        con.run(f"CREATE SCHEMA {s}")
    for statement in _statements(Path(ENGINE_ROOT) / "ddl" / "erp.sql"):
        con.run(statement)
    for e in manifest["tables"]:
        if e["source"] != "erp":
            continue
        con.run(
            f"COPY {e['schema']}.{e['table']} FROM '{ENGINE_ROOT}/{e['file']}' "
            f"WITH (FORMAT csv, HEADER true, NULL '', ENCODING 'UTF8')"
        )
    con.run("ANALYZE")
    _pg_reader(con, "erp", ["masterdata", "purchasing", "logistics"], password)
    con.run("GRANT pg_read_all_stats TO " + READER)
    # Query history: the two competing definitions of late delivery, run by the reporting user.
    con.run("CREATE EXTENSION IF NOT EXISTS pg_stat_statements")
    if not con.run(f"SELECT 1 FROM pg_roles WHERE rolname = '{scripts.HISTORY_USER}'"):
        con.run(f"CREATE ROLE {scripts.HISTORY_USER} NOLOGIN")
    for s in ("masterdata", "purchasing", "logistics"):
        con.run(f"GRANT USAGE ON SCHEMA {s} TO {scripts.HISTORY_USER}")
        con.run(f"GRANT SELECT ON ALL TABLES IN SCHEMA {s} TO {scripts.HISTORY_USER}")
    con.run("SELECT pg_stat_statements_reset()")
    con.run(f"SET ROLE {scripts.HISTORY_USER}")
    for query, calls in (
        (scripts.LATE_BY_PROMISED, scripts.CALLS_BY_PROMISED),
        (scripts.LATE_BY_CONFIRMED, scripts.CALLS_BY_CONFIRMED),
    ):
        for _ in range(calls):
            con.run(query)
    con.run("RESET ROLE")
    con.close()


def _load_tpch(manifest: dict, password: str) -> None:
    _recreate_pg_database("tpch")
    con = pg("tpch")
    con.run("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    for statement in TPCH_DDL:
        con.run(statement)
    for t in TPCH_TABLES:
        con.run(f"COPY {t} FROM '{ENGINE_ROOT}/tpch/{t}.csv' WITH (FORMAT csv, HEADER true, NULL '')")
    con.run("ANALYZE")
    _pg_reader(con, "tpch", ["public"], password)
    con.close()


def _load_fin(manifest: dict, password: str) -> None:
    with mssql() as con, con.cursor() as cur:
        cur.execute(
            "IF DB_ID('fin') IS NOT NULL BEGIN ALTER DATABASE fin SET SINGLE_USER WITH ROLLBACK IMMEDIATE; "
            "DROP DATABASE fin; END"
        )
        cur.execute("CREATE DATABASE fin COLLATE Latin1_General_100_CI_AS_SC_UTF8")
    with mssql("fin") as con, con.cursor() as cur:
        for statement in _statements(Path(ENGINE_ROOT) / "ddl" / "fin.sql"):
            cur.execute(statement)
        for e in manifest["tables"]:
            if e["source"] != "fin":
                continue
            cur.execute(
                f"BULK INSERT dbo.{e['table']} FROM '{ENGINE_ROOT}/{e['file']}' WITH (FORMAT = 'CSV', "
                "FIRSTROW = 2, FIELDQUOTE = '\"', KEEPNULLS, ROWTERMINATOR = '0x0a', "
                "TABLOCK)"
            )
        escaped = password.replace("'", "''")
        cur.execute(
            f"IF SUSER_ID('{READER}') IS NULL CREATE LOGIN {READER} WITH PASSWORD = '{escaped}' "
            f"ELSE ALTER LOGIN {READER} WITH PASSWORD = '{escaped}'"
        )
        cur.execute(f"CREATE USER {READER} FOR LOGIN {READER}")
        cur.execute(f"ALTER ROLE db_datareader ADD MEMBER {READER}")
        cur.execute(f"ALTER LOGIN {READER} WITH DEFAULT_DATABASE = fin")


def _load_wms(manifest: dict, password: str) -> None:
    con = mysql()
    with con.cursor() as cur:
        cur.execute("DROP DATABASE IF EXISTS wms")
        cur.execute("CREATE DATABASE wms CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        cur.execute("USE wms")
        for statement in _statements(Path(ENGINE_ROOT) / "ddl" / "wms.sql"):
            cur.execute(statement)
        for e in manifest["tables"]:
            if e["source"] != "wms":
                continue
            names = [c["name"] for c in e["columns"]]
            variables = ", ".join(f"@v{i}" for i in range(len(names)))
            assign = ", ".join(f"`{n}` = NULLIF(@v{i}, '')" for i, n in enumerate(names))
            cur.execute(
                f"LOAD DATA INFILE '{ENGINE_ROOT}/{e['file']}' INTO TABLE `{e['table']}` "
                "CHARACTER SET utf8mb4 FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '\"' ESCAPED BY '' "
                f"LINES TERMINATED BY '\\n' IGNORE 1 LINES ({variables}) SET {assign}"
            )
        cur.execute(f"CREATE USER IF NOT EXISTS '{READER}'@'%%' IDENTIFIED BY %s", (password,))
        cur.execute(f"ALTER USER '{READER}'@'%%' IDENTIFIED BY %s", (password,))
        cur.execute(f"GRANT SELECT, SHOW VIEW ON wms.* TO '{READER}'@'%'")
    con.close()


def _statements(path: Path) -> list[str]:
    text = path.read_text("utf-8")
    return [s.strip().rstrip(";") for s in text.split(";\n") if s.strip()]
