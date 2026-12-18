"""US-140: TPC-H is generated and loaded only when asked.

Its licence (TPC End User License Agreement, clause 3) allows its use only on machines the team
controls, so the loader, its image and the Compose load leave it out unless REFDATA_WITH_TPCH=1, and
a run that sets nothing, as on a hosted CI runner, never generates it. The other sources, their load
markers and the truth file are the same with or without it.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import REPO, pg_admin

from refdata import load


@pytest.mark.parametrize(("value", "expected"), [(None, False), ("", False), ("0", False), ("1", True)])
def test_us140_tpch_is_loaded_only_when_asked(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("REFDATA_WITH_TPCH", raising=False)
    else:
        monkeypatch.setenv("REFDATA_WITH_TPCH", value)
    assert load.with_tpch() is expected


@pytest.mark.parametrize("value", ["yes", "true", "2", "on"])
def test_us140_an_unclear_tpch_setting_is_refused(monkeypatch, value):
    monkeypatch.setenv("REFDATA_WITH_TPCH", value)
    with pytest.raises(RuntimeError, match="REFDATA_WITH_TPCH must be 0 or 1"):
        load.with_tpch()


def test_us140_the_compose_load_and_the_image_leave_tpch_out_by_default():
    compose = (REPO / "deploy" / "compose" / "reference-data.yaml").read_text("utf-8")
    assert "WITH_TPCH: ${REFDATA_WITH_TPCH:-0}" in compose
    assert "REFDATA_WITH_TPCH: ${REFDATA_WITH_TPCH:-0}" in compose
    dockerfile = (Path(load.__file__).resolve().parents[1] / "Dockerfile").read_text("utf-8")
    assert re.search(r"^ARG WITH_TPCH=0$", dockerfile, re.MULTILINE)
    assert re.search(r'if \[ "\$WITH_TPCH" = "1" \]; then .*INSTALL tpch', dockerfile)
    example = (REPO / "deploy" / "compose" / ".env.example").read_text("utf-8")
    assert re.search(r"^REFDATA_WITH_TPCH=0$", example, re.MULTILINE)


@pytest.mark.stack
def test_us140_the_tpch_marker_and_the_tpch_database_agree(loaded):
    """Without its marker the stack holds no tpch database; with it, the database of scale factor 1."""
    con = pg_admin("postgres")
    try:
        exists = bool(con.run("SELECT 1 FROM pg_database WHERE datname = 'tpch'"))
    finally:
        con.close()
    if "tpch" in loaded:
        assert loaded["tpch"] == (0, "tpch-sf1")
        assert exists
    else:
        assert not exists, "the stack holds a tpch database without its load marker"
