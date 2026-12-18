"""The product name the API writes in exports and in the texts it sends to a person."""

from __future__ import annotations

import re
from pathlib import Path

from app.auth import SUPPORT_ACTOR_NAME
from app.product import PRODUCT_NAME

APP = Path(__file__).resolve().parents[1] / "app"
# The names the product carried before it was called Ontaix.
FORMER_NAMES = re.compile(r"ontology[ _-]?builder", re.IGNORECASE)
TEXT_SUFFIXES = {".py", ".json", ".md", ".mako", ".sql", ".txt", ".html"}


# proves: US-001/C4 [part]
def test_the_product_is_named_ontaix_and_no_file_of_the_api_writes_another_name() -> None:
    files = [p for p in APP.rglob("*") if p.is_file() and p.suffix in TEXT_SUFFIXES]
    named = [
        p.relative_to(APP).as_posix()
        for p in files
        if FORMER_NAMES.search(p.read_text(encoding="utf-8"))
    ]

    assert PRODUCT_NAME == "Ontaix"
    assert files, "the scan found no file of the API"
    assert named == []
    assert SUPPORT_ACTOR_NAME == "Ontaix support"
