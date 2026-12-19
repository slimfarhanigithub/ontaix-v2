"""Trial coverage must describe the exact bytes archived for that run."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from ontaix_engine.nvidia.export_model import parse_export
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from tests.test_nvidia_engine import EXPORT
from trial import common, nvidia_coverage, truth

REFERENCE = {
    "generator": {"data_sha256": "a" * 64},
    "reference_model": {
        "concepts": [
            {
                "concept": "Supplier",
                "source": "erp",
                "table": "masterdata.vendor",
                "properties": [{"property": "Name", "column": "vnd_nm"}],
            }
        ],
        "relationships": [
            {
                "relationship": "Supplier supplies order",
                "column": "purchasing.po_header.vendor_id",
                "refers_to": "masterdata.vendor.vendor_id",
            }
        ],
    },
}


@pytest.fixture
def local_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    logs = tmp_path / ".engine" / "logs"
    logs.mkdir(parents=True)
    monkeypatch.setattr(common, "REPO", tmp_path)
    monkeypatch.setattr(common, "LOGS", logs)
    monkeypatch.setattr(common, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(truth, "load", lambda: REFERENCE)
    return logs / "nvidia-export.yaml"


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_one_export_supplies_bytes_fingerprint_and_coverage(
    local_run: Path, monkeypatch: pytest.MonkeyPatch, newline: str
) -> None:
    initial = EXPORT.replace("A company", "A société").replace("\n", newline)
    requests = []

    def export(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        return httpx.Response(200, text=initial if len(requests) == 1 else "{}")

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(export))
    monkeypatch.setattr(common, "nvidia_engine", lambda: engine)
    nvidia_coverage.main()
    report = json.loads((common.RESULTS / "discovery-nvidia-coverage.json").read_text(encoding="utf-8"))
    assert report["concepts"]["found"] == report["properties"]["found"] == 1
    assert report["relationships"]["found"] == 1
    assert report["terms_total"] == 2 and report["foreign_keys_total"] == 1
    assert requests == ["/api/model/export"]
    assert local_run.read_bytes() == initial.encode("utf-8")
    assert hashlib.sha256(local_run.read_bytes()).hexdigest() == report["export_sha256"]
    assert report["truth_data_sha256"] == REFERENCE["generator"]["data_sha256"]


@pytest.mark.parametrize(
    "malformed",
    [
        "data_layer: [private-export-detail\nsecond: [",
        EXPORT.replace("name: vendor\n", "name: [private-export-detail]\n"),
        EXPORT.replace("name: purchasing", "name: [private-export-detail]"),
        EXPORT.replace("name: Vendor\n", "name: [private-export-detail]\n"),
        EXPORT.replace("name: Vendor\n", "name: {text: private-export-detail}\n"),
        EXPORT.replace("name: Vendor\n", "name: '  '\n"),
    ],
    ids=[
        "invalid-yaml",
        "invalid-table-name",
        "invalid-schema-name",
        "list-term",
        "mapping-term",
        "blank-term",
    ],
)
def test_unreadable_export_leaves_previous_files_intact(
    local_run: Path, monkeypatch: pytest.MonkeyPatch, malformed: str
) -> None:
    local_run.write_bytes(EXPORT.encode())
    previous = common.write_result("discovery-nvidia-coverage", {"previous": True})
    before = previous.read_bytes()
    transport = httpx.MockTransport(lambda _: httpx.Response(200, text=malformed))
    engine = NvidiaEngine("http://engine", "http://ingestion", transport=transport)
    monkeypatch.setattr(common, "nvidia_engine", lambda: engine)
    with pytest.raises(ValueError, match="unreadable") as failure:
        nvidia_coverage.main()
    assert "private-export-detail" not in str(failure.value)
    assert failure.value.__suppress_context__
    assert local_run.read_bytes() == EXPORT.encode()
    assert previous.read_bytes() == before


@pytest.mark.parametrize("fingerprint", ["", "broken", "A" * 64, None])
def test_bad_reference_fingerprint_stops_before_export(
    local_run: Path, monkeypatch: pytest.MonkeyPatch, fingerprint: object
) -> None:
    doc = {**REFERENCE, "generator": {"data_sha256": fingerprint}}
    monkeypatch.setattr(truth, "load", lambda: doc)
    monkeypatch.setattr(common, "nvidia_engine", lambda: pytest.fail("unexpected engine request"))
    with pytest.raises(ValueError, match="fingerprint"):
        nvidia_coverage.main()
    assert not local_run.exists() and not common.RESULTS.exists()


@pytest.mark.parametrize("content", ["", "{}", "error: No export available"])
def test_a_response_without_catalog_tables_cannot_replace_the_archive(
    local_run: Path, monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    local_run.write_bytes(EXPORT.encode())
    transport = httpx.MockTransport(lambda _: httpx.Response(200, text=content))
    engine = NvidiaEngine("http://engine", "http://ingestion", transport=transport)
    monkeypatch.setattr(common, "nvidia_engine", lambda: engine)
    with pytest.raises(ValueError, match="tables"):
        nvidia_coverage.main()
    assert local_run.read_bytes() == EXPORT.encode()
    assert not common.RESULTS.exists()


def test_export_coverage_only_unions_attributes_bound_to_the_same_parent() -> None:
    model = parse_export(EXPORT)
    term = model.terms[0]
    model.terms.append(replace(term, id="b", name="Historical", attributes=()))
    first = nvidia_coverage.coverage(model, REFERENCE)
    model.terms.reverse()
    assert nvidia_coverage.coverage(model, REFERENCE) == first
    assert first["properties"]["found"] == 1
    assert first["concepts"]["found"] == 1
    assert first["rows"]["concepts"][0]["terms"] == ["Historical", "Vendor"]


@pytest.mark.parametrize("represents", ["[t-po]", "[t-vendor,t-po]", "[t-vendor,absent]"])
def test_a_misplaced_or_ambiguous_term_cannot_supply_a_verified_relationship(represents: str) -> None:
    model = parse_export(EXPORT.replace("[t-vendor]", represents))
    results = nvidia_coverage.coverage(model, REFERENCE)
    assert results["relationships"]["found"] == 0
    assert results["properties"]["found"] == results["concepts"]["found"] == 0


def test_an_empty_inventory_has_no_denominator() -> None:
    result = nvidia_coverage.coverage(
        parse_export(EXPORT), {"reference_model": {"concepts": [], "relationships": []}}
    )
    for name in ("properties", "concepts", "relationships", "relationships_within_one_source"):
        assert result[name] == {"found": 0, "planted": 0, "share": None}
