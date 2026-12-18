"""Fixtures of the reference-data tests (US-140).

`generated` builds the files and the truth file from the default seed once per session, in a
temporary folder. The `stack` tests read the engines started by
`docker compose -f deploy/compose/reference-data.yaml run --rm --build refdata-load`; their
passwords come from the environment or from deploy/compose/.env, and are never printed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pg8000.native
import pymysql
import pytds
import pytest

from refdata import cli, config

REPO = Path(__file__).resolve().parents[3]
ENV_FILE = REPO / "deploy" / "compose" / ".env"


def _env_file() -> dict[str, str]:
    values: dict[str, str] = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text("utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, _, value = line.partition("=")
                values[key.strip()] = value.strip()
    return values


def setting(name: str, default: str | None = None) -> str:
    value = os.environ.get(name) or _env_file().get(name) or default
    if value is None:
        pytest.fail(f"{name} is not set in the environment or in deploy/compose/.env")
    return value


@pytest.fixture(scope="session")
def generated(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("refdata-a")
    cli.generate(config.DEFAULT_SEED, out)
    return out


@pytest.fixture(scope="session")
def truth(generated) -> dict:
    return json.loads((generated / "truth.json").read_text("utf-8"))


@pytest.fixture(scope="session")
def manifest(generated) -> dict:
    return json.loads((generated / "manifest.json").read_text("utf-8"))


def pg_admin(database: str) -> pg8000.native.Connection:
    return pg8000.native.Connection(
        user="refdata_admin",
        password=setting("REFDATA_ADMIN_PASSWORD"),
        host="localhost",
        port=int(setting("REFDATA_PG_HOST_PORT", "15432")),
        database=database,
    )


def pg_reader(database: str) -> pg8000.native.Connection:
    return pg8000.native.Connection(
        user="ontaix_reader",
        password=setting("REFDATA_READER_PASSWORD"),
        host="localhost",
        port=int(setting("REFDATA_PG_HOST_PORT", "15432")),
        database=database,
    )


def mssql_reader():
    return pytds.connect(
        server="localhost",
        port=int(setting("REFDATA_MSSQL_HOST_PORT", "11433")),
        database="fin",
        user="ontaix_reader",
        password=setting("REFDATA_READER_PASSWORD"),
        autocommit=True,
    )


def mysql_reader():
    return pymysql.connect(
        host="127.0.0.1",
        port=int(setting("REFDATA_MYSQL_HOST_PORT", "13306")),
        user="ontaix_reader",
        password=setting("REFDATA_READER_PASSWORD"),
        database="wms",
        autocommit=True,
    )


@pytest.fixture(scope="session")
def loaded(truth):
    """The stack is up and holds the data of the default seed (its load marker equals the truth file)."""
    try:
        meta = pg_admin("refdata_meta")
    except Exception as exc:  # the engines are not running
        pytest.fail(f"the reference-data stack is not reachable: {type(exc).__name__}")
    markers = {r[0]: (r[1], r[2]) for r in meta.run("SELECT source, seed, data_sha256 FROM load_info")}
    meta.close()
    expected = (truth["generator"]["seed"], truth["generator"]["data_sha256"])
    for source in ("erp", "fin", "wms"):
        assert markers.get(source) == expected, f"{source} holds other data than the truth file"
    # The command line and refdata.stack reach the engines from the host with these settings.
    os.environ["REFDATA_ADMIN_PASSWORD"] = setting("REFDATA_ADMIN_PASSWORD")
    os.environ["REFDATA_PG_HOST"] = "localhost"
    os.environ["REFDATA_PG_PORT"] = setting("REFDATA_PG_HOST_PORT", "15432")
    return markers


@pytest.fixture(scope="session")
def tpch_loaded(loaded):
    """TPC-H is loaded only on request (REFDATA_WITH_TPCH=1, machines the team controls): without its
    load marker the tests marked `tpch` are skipped, and a marker other than scale factor 1 fails them."""
    if "tpch" not in loaded:
        pytest.skip("TPC-H is not loaded in this stack: load with REFDATA_WITH_TPCH=1 on a machine the team controls")
    assert loaded["tpch"] == (0, "tpch-sf1"), "tpch holds other data than TPC-H at scale factor 1"
    return True


def pytest_collection_modifyitems(items):
    """A test marked `tpch` always goes through `tpch_loaded`, so it never runs against a stack without TPC-H."""
    for item in items:
        if item.get_closest_marker("tpch") and "tpch_loaded" not in item.fixturenames:
            item.fixturenames.insert(0, "tpch_loaded")


@pytest.fixture()
def erp(loaded):
    con = pg_reader("erp")
    yield con
    con.close()


@pytest.fixture()
def fin(loaded):
    con = mssql_reader()
    yield con
    con.close()


@pytest.fixture()
def wms(loaded):
    con = mysql_reader()
    yield con
    con.close()
