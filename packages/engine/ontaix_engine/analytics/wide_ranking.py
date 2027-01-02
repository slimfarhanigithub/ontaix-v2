"""Opt-in comparison of area rates with signed 38-digit integer totals."""

from __future__ import annotations

from ontaix_engine.analytics.contributors import _compile_choice
from ontaix_engine.analytics.group_ranking import _area_source, _Rate
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.analytics.wide_sums import draft_sum_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource

_BASE = "DECIMAL '10000000000000000000'"


def _high(term: str) -> str:
    # Division of two DECIMALs at scale zero rounds. Divide only an exact multiple.
    return f"(({term}-({term}%{_BASE}))/{_BASE})"


def _product(a: str, b: str, key: str) -> str:
    """Compare n*d as three signed digits, most significant first.

    With B=10**19, each half has magnitude < B. Products of halves
    fit DECIMAL(38,0). Split both cross terms before adding. The middle
    sum has magnitude < 3*B. For a positive denominator all terms have
    the numerator's sign or are zero, so the top fits in 38 digits and
    lexicographic comparison works for both signs without borrowing.
    """
    low = f"({a}.nl*{b}.dl)"
    x = f"({a}.nh*{b}.dl)"
    y = f"({a}.nl*{b}.dh)"
    mid = f"({x}%{_BASE}+{y}%{_BASE}+{_high(low)})"
    top = f"{a}.nh*{b}.dh+{_high(x)}+{_high(y)}+{_high(mid)}"
    return f"ROW({top},{mid}%{_BASE},{low}%{_BASE},{key}.place_key)"


def compile_wide_rank(spec: dict, release: Release) -> str:
    """Rank eligible areas only. All three area totals must fit DECIMAL(38,0)."""
    r = _checked(release)
    if type(spec) is not dict:
        raise ValueError("Expected one area rate")
    p = _Rate.model_validate(spec)
    source = _area_source(r.detail if isinstance(r, RelatedRelease) else r, p)
    win = ">" if p.best == "max" else "<"
    # One row per area. Reverse the final keys if the tie prefers
    # the opposite direction to the rate.
    ka, kb = ("b", "a") if (p.best == "max") == (p.tie == "first") else ("a", "b")
    left = _product("a", "b", ka)
    right = _product("b", "a", kb)
    return f"""{source}, winner AS (
 SELECT element_at(array_sort(array_agg(
    CAST(ROW(place_key,{_high("total_n")},total_n%{_BASE},
          {_high("total_d")},total_d%{_BASE},amount)
         AS ROW(place_key VARCHAR,nh DECIMAL(38,0),nl DECIMAL(38,0),
                dh DECIMAL(38,0),dl DECIMAL(38,0),amount DECIMAL(38,0)))),
    (a,b) -> CASE
        WHEN a.place_key=b.place_key THEN 0
        WHEN {left}{win}{right} THEN -1 ELSE 1 END),1) AS chosen
 FROM per_area WHERE total_d>0
)
SELECT COALESCE(SUM(chosen.amount),0) FROM winner"""


class _Ranks:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system, user)
        return _compile_choice(proposal, self.release, "area_rate", compile_wide_rank)


def draft_ratio_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """Offer the same operations. Change only the compiled area-rate comparison."""
    r = _checked(release)
    return draft_sum_report(question, r, _Ranks(model, r), source)
