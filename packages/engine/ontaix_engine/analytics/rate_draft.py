"""One opt-in draft for an integer report with exact percentage arithmetic."""

from __future__ import annotations

from ontaix_engine.analytics.precise_draft import draft_integer
from ontaix_engine.analytics.rate_difference import exact_rate_difference
from ontaix_engine.analytics.scoped_draft import Release
from ontaix_engine.analytics.weighted_rates import exact_weighted_rate
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource


def compile_rates(sql: str, release: Release) -> str:
    """Leave other SQL unchanged. The caller must still check authorization and plan once."""
    weighted = exact_weighted_rate(sql, release)
    if weighted != sql:
        return weighted
    return exact_rate_difference(sql, release)


class _RateModel:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system, user)
        if (
            proposal.get("answerable") is True
            and "window" not in proposal
            and isinstance(proposal.get("sql"), str)
        ):
            return dict(proposal, sql=compile_rates(proposal["sql"], self.release))
        return proposal


def draft_rate_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """For rates requested as exact whole numbers. No extra inference or reads.

    Optimize recognized final ratios only. Retain the existing integer
    validator, scope, planner and abstentions. Verify result cells on the
    data plane. A well-formed proposal can still be mathematically wrong.
    """
    return draft_integer(question, release, _RateModel(model, release), source)
