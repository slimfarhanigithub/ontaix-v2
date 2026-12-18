"""Collects the measures of a trial run and writes them to results/measures.json.

Each entry is what a test measured, with the test that measured it. The file also records the run: the
date, the commit, the Trino version and the image digests. It holds no password and no client row:
results are kept as counts and as the hash of the normalised rows.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from trial import settings

TPCH_LABEL = "not comparable to TPC results, internal use only"
IMAGES = [
    "trinodb/trino:484",
    "postgres:16.10-bookworm",
    "mcr.microsoft.com/mssql/server:2022-CU20-ubuntu-22.04",
    "mysql:8.4.6",
]


class Recorder:
    def __init__(self) -> None:
        self.sections: dict[str, list[dict[str, Any]]] = {}
        self.started = datetime.now(UTC)

    def add(self, section: str, entry: dict[str, Any]) -> None:
        self.sections.setdefault(section, []).append(entry)

    def write(
        self, path: Path | None = None, trino_version: str | None = None, extra: dict[str, Any] | None = None
    ) -> Path:
        """Writes the sections measured in this run; the sections of earlier runs stay, each with its run."""
        path = path or settings.RESULTS / "measures.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        document = json.loads(path.read_text("utf-8")) if path.exists() else {}
        document.update({"trial": "T-002", "tpch_label": TPCH_LABEL})
        run = {
            "started": self.started.isoformat(timespec="seconds"),
            "finished": datetime.now(UTC).isoformat(timespec="seconds"),
            "commit": _git("rev-parse", "HEAD"),
            "working_tree_changed": bool(_git("status", "--porcelain")),
            "trino_version": trino_version,
            "images": {image: _digest(image) for image in IMAGES},
            **(extra or {}),
        }
        sections = document.setdefault("sections", {})
        for name, entries in self.sections.items():
            sections[name] = {"run": run, "entries": entries}
        path.write_text(json.dumps(document, indent=2, default=str) + "\n", "utf-8")
        return path


def rows_hash(rows: list[tuple]) -> str:
    return hashlib.sha256(json.dumps(rows, default=str).encode()).hexdigest()[:16]


def _git(*args: str) -> str | None:
    try:
        return subprocess.run(
            ["git", *args], cwd=settings.REPO, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _digest(image: str) -> str | None:
    try:
        out = subprocess.run(
            ["docker", "image", "inspect", image, "--format", "{{index .RepoDigests 0}}"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        return out or None
    except (OSError, subprocess.CalledProcessError):
        return None
