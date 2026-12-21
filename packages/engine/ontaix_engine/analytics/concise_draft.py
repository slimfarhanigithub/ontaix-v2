"""An optional shorter guide with unchanged SQL gates and native safety instructions."""

from __future__ import annotations

from ontaix_engine.analytics.contributors import INSTRUCTIONS, _compile_choice, draft_contributor_report
from ontaix_engine.analytics.empty_percentages import exact_empty_percentage
from ontaix_engine.analytics.entity_ranking import INSTRUCTIONS as RANKS
from ontaix_engine.analytics.entity_ranking import compile_entity_ranking
from ontaix_engine.analytics.group_ranking import rank_guidance
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native import prompts
from ontaix_engine.native.chat_model import ChatModel, ChatModelError
from ontaix_engine.native.metadata_source import MetadataSource

_COMMON = """Separate eligibility, scoring and reported rows. Keep zero scores when eligible.
Net means sum signed cents. Use explicit columns. No self-joins, even via CTEs.
Carry flags or totals in partitions. Group before ranking, then filter and
regroup per key. Stage aggregates and windows separately.
Compare ratios with positive denominators by DECIMAL(38,0) cross products.
For nearest whole percent project one boolean per unit and use
ROUND(100.0*COUNT_IF(flag)/NULLIF(COUNT(*),0),0). Scale by 10000.0 for basis points.
For complex rates compute inside, then return one outer aggregate.

Only for exact matches, replace SQL with one window object. Return answerable
true, sql null, missing [], window with all fields. Otherwise omit window.
No extra filters. Empty gives zero. Choose one option per field. Measures are
quantity, cents or count. List exact status codes, [] for all. Flags are
set, clear or any for the verified boolean.

At the best area by ratio of totals, report a separate value. Score filters
apply to both totals, numerator_codes further filters the numerator only.
Keep zero-unit rows, require positive denominator. Alphabetical ties.
Use only value filters for the reported total at the winning area.
{"kind":"area_rate","best":"max|min","tie":"first|last","numerator":"measure",
"denominator":"quantity|count","score_codes":[],"numerator_codes":[],
"score_flag":"any","value":"measure","value_codes":[],"value_flag":"any"}

Sum minimum entity counts per group reaching n/d of positive entity totals.
Filter before summing. Integers 1<=n<=d<=1000000. Weeks start Monday.
{"kind":"contributors","by":"area|code|all","period":"day|week|month|quarter|year|all",
"measure":"measure","codes":[],"flag":"any","n":1,"d":2}"""
_RELATED = """Use the approved parent key. Preserve unmatched parents when requested.
Rank parents with qualifying rows per area by total score. Keep all winners
including ties. Count or sum signed parent cents once per parent across areas.
{"kind":"parent_winners","score":"measure","score_codes":[],"score_flag":"any",
"best":"max|min","value":"parent_cents|count"}"""
_SINGLE = """Sum reported totals from one winning window per group. Include every observed
end date and the preceding days for a total of 1 to 366 calendar days.
{"group":"area|entity","days":1,"score":"measure","score_codes":[],
"value":"measure","value_codes":[],"best":"max|min","tie":"earliest|latest"}"""


def guidance(r: Release, *, entity_ranks: bool = False) -> str:
    return (
        _COMMON
        + "\n"
        + (_RELATED if isinstance(_checked(r), RelatedRelease) else _SINGLE)
        + ("\n" + RANKS if entity_ranks else "")
    )


class _Concise:
    def __init__(
        self, model: ChatModel, r: Release, *, entity_ranks: bool = False, exact_fallbacks: bool = False
    ):
        self.exact_fallbacks = exact_fallbacks
        self.entity_ranks = entity_ranks
        self.model = model
        self.release = r

    def complete_json(self, system: str, user: str) -> dict:
        # Only the optional, application-authored guidance may change.
        # Never search the question, glossary, catalog or user data for a marker.
        expected = "\n".join((prompts.DRAFT_QUERY, rank_guidance(self.release), INSTRUCTIONS))
        if system != expected:
            raise ChatModelError("Unexpected draft instructions")
        guide = guidance(self.release, entity_ranks=self.entity_ranks)
        proposal = self.model.complete_json(prompts.DRAFT_QUERY + "\n" + guide, user)
        if (
            self.exact_fallbacks
            and type(proposal) is dict
            and proposal.get("answerable") is True
            and isinstance(proposal.get("sql"), str)
            and proposal.get("missing") == []
            and not set(proposal) - {"answerable", "missing", "sql", "confidence"}
        ):
            return dict(proposal, sql=exact_empty_percentage(proposal["sql"], self.release))
        if self.entity_ranks:
            return _compile_choice(proposal, self.release, "entity_rank", compile_entity_ranking)
        return proposal


def draft_concise_report(
    question: str,
    release: Release,
    model: ChatModel,
    source: MetadataSource,
    *,
    entity_ranks: bool = False,
    exact_fallbacks: bool = False,
) -> DraftedQuery | DraftRefused:
    """One scoped attempt. Keep the existing compiler, guard and caller obligations."""
    r = _checked(release)
    return draft_contributor_report(
        question, r, _Concise(model, r, entity_ranks=entity_ranks, exact_fallbacks=exact_fallbacks), source
    )
