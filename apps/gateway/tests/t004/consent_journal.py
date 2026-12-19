"""An isolated file for T-004. Each write and each read uses a new connection."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.auth.consent_decision import ConsentDecision


class ConsentJournal:
    def __init__(self, path: Path) -> None:
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS decisions "
                "(request_id TEXT PRIMARY KEY NOT NULL, decision TEXT NOT NULL)"
            )

    def append(self, decision: ConsentDecision) -> bool:
        fields = asdict(decision)
        fields["decided_at"] = decision.decided_at.isoformat()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT INTO decisions (request_id, decision) VALUES (?, ?)",
                (decision.request_id, json.dumps(fields)),
            )
        return True

    def records(self) -> list[dict]:
        with closing(sqlite3.connect(self.path)) as db:
            return [
                json.loads(row[0])
                for row in db.execute("SELECT decision FROM decisions ORDER BY rowid")
            ]
