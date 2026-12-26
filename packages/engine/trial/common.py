"""Shared pieces of the trial scripts: the scope, the engines, the model address and result files."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from typing import Any

from ontaix_engine import create_engine
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.native.chat_model import OpenAICompatibleChatModel
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from trial import truth
from trial.trino_source import TrinoMetadataSource, quote_identifier, quote_literal

REPO = Path(__file__).resolve().parents[3]
RESULTS = REPO / "docs" / "trials" / "T-001"
LOGS = REPO / ".engine" / "logs"
PROXY = os.environ.get("T001_PROXY_URL", "http://localhost:18000")
BACKEND = os.environ.get("T001_BACKEND_URL", "http://localhost:13001")
INGESTION = os.environ.get("T001_INGESTION_URL", "http://localhost:13002")


def scope_tables(source: TrinoMetadataSource) -> tuple[TableRef, ...]:
    """Every table of the four sources in the schemas of the reference data."""
    refs: list[TableRef] = []
    for catalog, schemas in truth.SCHEMAS.items():
        listed = ", ".join(quote_literal(s) for s in schemas)
        rows = source.query(
            f"SELECT table_schema, table_name FROM {quote_identifier(catalog)}.information_schema.tables "
            f"WHERE table_schema IN ({listed}) ORDER BY 1, 2"
        )
        refs += [TableRef(source=catalog, schema_name=s, table=t) for s, t in rows if s in schemas]
    return tuple(refs)


def scope(source: TrinoMetadataSource, truth_doc: dict[str, Any]) -> DiscoveryScope:
    return DiscoveryScope(
        tables=scope_tables(source),
        concepts=truth.concept_specs(truth_doc),
        relationships=truth.relationship_specs(truth_doc),
    )


def native_engine(source: TrinoMetadataSource, *, single_aggregate: bool = False) -> NativeEngine:
    model = OpenAICompatibleChatModel(f"{PROXY}/native/v1", "gpt-6-sol")
    return create_engine(model, source, single_aggregate=single_aggregate)


def nvidia_engine() -> NvidiaEngine:
    return NvidiaEngine(BACKEND, INGESTION)


def set_run_label(label: str) -> None:
    """Tag the model calls and Trino queries that follow with the name of the run.

    With ``T001_KEEP_LABEL`` set, the label of a run already going on is kept: the native engine's
    calls are told apart by their route (``native``) and their Trino user (``native``).
    """
    if os.environ.get("T001_KEEP_LABEL"):
        return
    (LOGS / "run_label").write_text(label + "\n", encoding="utf-8")


def run_info(label: str) -> dict[str, Any]:
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=False
    ).stdout.strip()
    return {"run": label, "at": datetime.now(UTC).isoformat(timespec="seconds"), "commit": commit}


def _publish_primary(pending: Path, original: Path) -> None:
    """Publish a complete file only if no other run has already created it."""
    if os.name == "nt":
        pending.rename(original)
    else:
        # POSIX rename can replace a destination. A hard link cannot.
        original.hardlink_to(pending)


def write_provider_run(name: str, payload: dict[str, Any], *, partial: bool = False) -> Path:
    """Create the original once. Each complete repeat gets a separate local directory."""
    if partial:
        return write_result(name, payload, partial=True)
    if name not in {"discovery-native", "discovery-nvidia", "drafting-native", "drafting-nvidia"}:
        raise ValueError("Expected a complete discovery or drafting run.")
    text = json.dumps(payload, indent=2, default=str, allow_nan=False) + "\n"
    repeats = REPO / ".engine" / "runs"
    repeats.mkdir(parents=True, exist_ok=True)
    original = RESULTS / f"{name}.json"
    with TemporaryDirectory(dir=repeats) as staging:
        pending = Path(staging) / "pending"
        pending.write_text(text, encoding="utf-8")
        unavailable = False
        try:
            if not original.exists():
                RESULTS.mkdir(parents=True, exist_ok=True)
                _publish_primary(pending, original)
                return original
        except FileExistsError:
            pass
        except OSError:
            unavailable = True
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        directory = Path(mkdtemp(prefix=f"{stamp}-", dir=repeats))
        saved = pending.rename(directory / original.name)
        if unavailable:
            print(f"Primary archive unavailable. Saved the run at {saved}", file=sys.stderr)
        return saved


def write_result(name: str, payload: dict[str, Any], *, partial: bool = False) -> Path:
    directory = REPO / ".engine" / "partial" if partial else RESULTS
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.json"
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    return path
