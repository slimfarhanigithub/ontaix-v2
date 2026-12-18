"""US-140: the generator builds the data sources deterministically from a seed (test plan section 3)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from refdata import cli, config
from refdata.writer import sha256

SCHEMA = Path(__file__).resolve().parents[1] / "schema" / "truth.schema.json"


def _hashes(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): sha256(p) for p in sorted(root.rglob("*")) if p.is_file()}


# proves: US-140/C1
def test_us140_same_seed_gives_byte_identical_files_and_truth(generated, tmp_path):
    second = tmp_path / "again"
    cli.generate(config.DEFAULT_SEED, second)
    first_hashes, second_hashes = _hashes(generated), _hashes(second)
    assert first_hashes.keys() == second_hashes.keys()
    differing = [name for name in first_hashes if first_hashes[name] != second_hashes[name]]
    assert differing == []
    assert "truth.json" in first_hashes


# proves: US-140/C1
def test_us140_another_seed_gives_other_data(generated, tmp_path):
    other = tmp_path / "other"
    cli.generate(config.DEFAULT_SEED + 1, other)
    a = json.loads((generated / "manifest.json").read_text("utf-8"))
    b = json.loads((other / "manifest.json").read_text("utf-8"))
    assert a["data_sha256"] != b["data_sha256"]
    changed = {e["file"] for e, f in zip(a["tables"], b["tables"], strict=True) if e["sha256"] != f["sha256"]}
    assert "erp/purchasing.po_header.csv" in changed


# proves: US-140/C1 US-140/C2
def test_us140_truth_file_validates_against_its_published_schema(truth):
    schema = json.loads(SCHEMA.read_text("utf-8"))
    jsonschema.validate(truth, schema)


def test_us140_about_one_million_rows_in_the_company_sources(truth):
    total = next(d for d in truth["data_sources"] if d["name"] == "company_total")["rows"]
    assert 900_000 <= total <= 1_400_000


def test_us140_fin_files_are_ascii_for_bulk_insert(generated):
    for path in (generated / "fin").glob("*.csv"):
        path.read_bytes().decode("ascii")
