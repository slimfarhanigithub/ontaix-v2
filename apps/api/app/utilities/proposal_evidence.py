"""The `ProposalEvidence` objects a proposal stores, built from what the server holds."""

from __future__ import annotations

from typing import Any

MAX_SENTENCE_CHARS = 4000


def sentence_evidence(
    sentence: str | None, origin_detail: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """A typed, spoken or document sentence; for a document, the file name and position of its
    `originDetail`. None when there is neither a sentence nor a document."""
    evidence: dict[str, Any] = {"kind": "sentence"}
    text = (sentence or "").strip()[:MAX_SENTENCE_CHARS]
    if text:
        evidence["sentence"] = text
    if origin_detail is not None:
        evidence["fileName"] = origin_detail["fileName"]
        if origin_detail.get("position") is not None:
            evidence["position"] = origin_detail["position"]
    return evidence if len(evidence) > 1 else None


def file_evidence(file_name: str) -> dict[str, Any]:
    """An ontology or hierarchy file, by its base name."""
    return {"kind": "file", "fileName": file_name}
