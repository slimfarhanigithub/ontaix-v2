"""The truth file of the data a stack holds, and the check that a truth file belongs to it.

A truth file states the figures of one generated data set, named by its `data_sha256`. The loader
records that digest for each source it loads and keeps the truth file next to it, in the database
refdata_meta. A consumer reads the truth file from there, or verifies its own copy, so that it never
compares the loaded data with the figures of another generation.
"""

from __future__ import annotations

import json

from refdata import load

COMPANY_SOURCES = ("erp", "fin", "wms")


class TruthMismatch(Exception):
    """A truth file of other data than the data the stack holds."""


def loaded_digest() -> str:
    """The digest of the data loaded in erp, fin and wms; they must hold the same generation."""
    meta = load.pg("refdata_meta")
    try:
        found = dict(meta.run("SELECT source, data_sha256 FROM load_info"))
    finally:
        meta.close()
    digests = {found.get(source) for source in COMPANY_SOURCES}
    if None in digests:
        missing = [s for s in COMPANY_SOURCES if s not in found]
        raise TruthMismatch(f"the stack has not loaded {', '.join(missing)}")
    if len(digests) != 1:
        detail = ", ".join(f"{s} {found[s][:12]}" for s in COMPANY_SOURCES)
        raise TruthMismatch(f"the sources of the stack hold different generations: {detail}")
    return digests.pop()


def stored_truth() -> dict:
    """The truth file of the data the stack holds."""
    digest = loaded_digest()
    meta = load.pg("refdata_meta")
    try:
        found = meta.run("SELECT truth FROM truth_file WHERE data_sha256 = :d", d=digest)
    finally:
        meta.close()
    if not found:
        raise TruthMismatch(f"the stack keeps no truth file for its data {digest[:12]}; load it again")
    return json.loads(found[0][0])


def verify(truth: dict) -> None:
    """Raises TruthMismatch when the truth file does not belong to the data the stack holds."""
    digest = loaded_digest()
    own = truth.get("generator", {}).get("data_sha256", "")
    if own != digest:
        raise TruthMismatch(
            f"the truth file of data {own[:12]} does not belong to the data loaded in the stack ({digest[:12]}); "
            "read the truth file of the stack with `python -m refdata.cli truth --to PATH`"
        )
