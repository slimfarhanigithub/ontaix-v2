"""The span path with the lenient evidence reader behind it. For measurement only: nothing calls
this module, and `span_evidence_path` with the strict reader stays the opt-in path.

Every call is the call of `span_evidence_path` with one difference: the question is read by
`span_evidence_lenient.read`, which also accepts a clarification clause that holds unknown
ordinary words (see that module for the rule). Everything else is shared: the outcomes the span
path keeps, the bounded choice of the plans, the missing branch, and the admission of a chosen
plan on its own verified statement. No public call raises.
"""

from __future__ import annotations

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_evidence_lenient, span_evidence_path
from trial.candidate_adapter import Decision


def kind(question: str, release: Release) -> str | None:
    """'span' where the lenient reader offers a choice, otherwise the span path's kind."""
    return span_evidence_path._kind(span_evidence_lenient.read, question, release)


def request(question: str, release: Release) -> dict:
    """The one request of a question."""
    return span_evidence_path._request(span_evidence_lenient.read, question, release)


def decide(question: str, response: object, release: Release) -> Decision:
    return span_evidence_path._decide(span_evidence_lenient.read, question, response, release)


def program(question: str, response: object, release: Release) -> dict | None:
    """For review: the exact typed plan behind an admitted reply, or None."""
    return span_evidence_path._program(span_evidence_lenient.read, question, response, release)


def audit(question: str, release: Release) -> dict:
    """The span path's audit with how far the lenient reader got and whether it is offered."""
    return span_evidence_path._audit(span_evidence_lenient.read, question, release)
