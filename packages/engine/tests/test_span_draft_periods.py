"""The request "periods": a day some years or months after another, the years of a written range
as a source, and the rules that keep both to what the question says.

`["shift", d, n, unit, rule]` is the day n years or months after d; where the month reached lacks
the day of the month of d, "clamped" takes the last day of that month and "next" the first day of
the next. `{"years": [Y1, Y2]}` is one row per year of the range, also a year without any row. The
rule `shifted` admits a shifted day only where the question says where such a day goes and the plan
takes it there; the rule `years` refuses a pick among the years that occur among the rows where the
question has every year of a range take part. Nothing here calls a model.
"""

from __future__ import annotations

import pytest

from tests.span_draft_sets import RELEASES as SETS_RELEASES
from tests.test_span_draft_plan import TEXTILE
from tests.test_span_draft_set_g11 import SET_G11
from trial import span_draft_prompt
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import UNSAID, taking_part, uncovered
from trial.span_draft_path import CHOSEN, Path, covered
from trial.span_draft_plan import PlanError, compile_plan
from trial.span_staged_eval import detail as row
from trial.span_staged_eval import execute

SERVICE = SETS_RELEASES["service"]
QUESTION = {c.key: c.question for c in SET_G11}


def _treatment(n: int, day: str, metres: int) -> dict:
    return row(n, day, "B", "Amber", metres, 100, False)


def _shifted_count(day: str, n: int, unit: str, rule: str, on: str) -> int:
    """1 where the day n units after `day` is `on`, from a statement on one treatment."""
    plan = {
        "steps": [
            {
                "name": "s",
                "from": "rows",
                "do": [{"filter": ["eq", ["shift", "treatment_day", n, unit, rule], on]}],
            }
        ],
        "answer": ["from", "s", ["count"]],
        "empty": 0,
    }
    figure = execute(compile_plan(plan, catalog(TEXTILE)).sql, TEXTILE, [_treatment(1, day, 1)], None)
    assert isinstance(figure, int)
    return figure


@pytest.mark.parametrize(
    ("day", "n", "unit", "rule", "on"),
    [
        ("2024-02-29", 1, "years", "clamped", "2025-02-28"),
        ("2024-02-29", 1, "years", "next", "2025-03-01"),
        ("2024-02-29", 4, "years", "next", "2028-02-29"),
        ("2024-01-31", 1, "months", "clamped", "2024-02-29"),
        ("2024-01-31", 1, "months", "next", "2024-03-01"),
        ("2023-01-31", 1, "months", "clamped", "2023-02-28"),
        ("2024-08-31", 18, "months", "clamped", "2026-02-28"),
        ("2024-03-31", -1, "months", "clamped", "2024-02-29"),
        ("2025-02-28", -1, "years", "next", "2024-02-28"),
        ("2024-05-15", 0, "years", "next", "2024-05-15"),
        ("2024-12-15", 1, "months", "clamped", "2025-01-15"),
    ],
)
def test_a_shifted_day_keeps_its_day_of_the_month_or_follows_its_rule(
    day: str, n: int, unit: str, rule: str, on: str
) -> None:
    assert _shifted_count(day, n, unit, rule, on) == 1


def test_a_shifted_day_says_its_rule_and_takes_any_whole_number() -> None:
    plan = {
        "steps": [
            {
                "name": "s",
                "from": "rows",
                "do": [{"calc": {"later": ["shift", "treatment_day", "fabric_metres", "months", "next"]}}],
            }
        ],
        "answer": ["from", "s", ["count", ["gt", "later", "treatment_day"]]],
        "empty": 0,
    }
    compiled = compile_plan(plan, catalog(TEXTILE))
    assert "the first day of the next month" in compiled.text
    assert compiled.features.shifts == {"next"}
    rows = [_treatment(1, "2024-01-31", 1), _treatment(2, "2024-05-02", 0), _treatment(3, "2024-05-02", -2)]
    assert execute(compiled.sql, TEXTILE, rows, None) == 1
    plan["steps"][0]["do"][0]["calc"]["later"] = ["shift", "treatment_day", -1, "years", "clamped"]
    assert "the day 1 year before treatment_day" in compile_plan(plan, catalog(TEXTILE)).text


@pytest.mark.parametrize(
    "bad",
    [
        ["shift", "treatment_day", 1, "weeks", "next"],
        ["shift", "treatment_day", 1, "years", "overflow"],
        ["shift", "treatment_day", 1, "years"],
        ["shift", "fabric_metres", 1, "years", "next"],
        ["shift", "treatment_day", "treatment_day", "years", "next"],
    ],
)
def test_a_shift_without_a_day_a_whole_number_a_unit_and_a_rule_is_refused(bad: list) -> None:
    plan = {
        "steps": [{"name": "s", "from": "rows", "do": [{"calc": {"x": bad}}]}],
        "answer": ["from", "s", ["count"]],
        "empty": 0,
    }
    with pytest.raises(PlanError):
        compile_plan(plan, catalog(TEXTILE))


def _every_year(low: int, high: int, top: bool = True) -> dict:
    by_year = {"group": ["year"], "agg": {"total": ["sum", "fabric_metres"]}}
    ops: list = [{"join": {"step": "per_year", "on": ["year"]}}, {"calc": {"t": ["coalesce", "total", 0]}}]
    if top:
        ops.append({"top": {"order": [["t", "desc"], ["year", "asc"]], "n": 1, "skip": 0}})
    return {
        "steps": [
            {
                "name": "per_year",
                "from": "rows",
                "do": [{"calc": {"year": ["year", "treatment_day"]}}, by_year],
            },
            {"name": "years", "from": {"years": [low, high]}, "do": ops},
        ],
        "answer": ["from", "years", ["max", "year"]] if top else ["from", "years", ["count"]],
        "empty": 0,
    }


def test_the_years_of_a_range_take_part_also_without_any_row() -> None:
    compiled = compile_plan(_every_year(2019, 2026, top=False), catalog(TEXTILE))
    assert "the years from 2019 to 2026, both included, each once, also one without any row" in compiled.text
    assert execute(compiled.sql, TEXTILE, [_treatment(1, "2024-05-02", 3)], None) == 8
    # Every total is below 0, so a year without any row, at 0, comes first: the earliest of them.
    rows = [_treatment(1, "2024-05-02", -3), _treatment(2, "2019-05-02", -1)]
    picked = compile_plan(_every_year(2019, 2026), catalog(TEXTILE))
    assert execute(picked.sql, TEXTILE, rows, None) == 2020
    assert "pick:year" not in picked.features.ops


@pytest.mark.parametrize("span", [[2026, 2019], [1800, 1801], [2000, 2101], [2019], [2019.0, 2020], "2019"])
def test_a_range_of_years_is_two_written_years_at_most_100_apart(span: object) -> None:
    plan = {"steps": [{"name": "y", "from": {"years": span}, "do": []}], "answer": ["from", "y", ["count"]]}
    with pytest.raises(PlanError):
        compile_plan(plan, catalog(TEXTILE))


def _grouped_year_pick() -> dict:
    by_year = {"group": ["year"], "agg": {"total": ["sum", "fabric_metres"]}}
    top = {"top": {"order": [["total", "desc"], ["year", "asc"]], "n": 1, "skip": 0}}
    return {
        "steps": [
            {
                "name": "per_year",
                "from": "rows",
                "do": [{"calc": {"year": ["year", "treatment_day"]}}, by_year, top],
            }
        ],
        "answer": ["from", "per_year", ["max", "year"]],
        "empty": 0,
    }


def test_a_pick_among_the_years_with_rows_is_refused_where_every_year_takes_part() -> None:
    # A wrong plan of the ninth blind bank: the year with the largest total picked among the years
    # with a matching row, where the question says a year without one has a total of 0.
    compiled = compile_plan(_grouped_year_pick(), catalog(TEXTILE))
    assert "pick:year" in compiled.features.ops
    every = (
        "Which calendar year, from 2019 through 2026, has the largest total fabric metres? A year with no "
        "treatment has a total of 0; ties go to the earliest."
    )
    assert [w for w in uncovered(every, TEXTILE, compiled.features) if w.startswith("years:")]
    for each in ("Every one of the eight years from 2019 to 2026 takes part.", "Each of these years counts."):
        assert [w for w in uncovered(each, TEXTILE, compiled.features) if w.startswith("years:")], each
    silent = "Which year has the largest total fabric metres? Ties go to the earliest."
    assert not [w for w in uncovered(silent, TEXTILE, compiled.features) if w.startswith("years:")]
    # Under the earlier request the rule does not run.
    looks = Path(lambda body: None, CHOSEN, naming="looks")
    assert "years" not in looks.cover and "years" in Path(lambda body: None, CHOSEN, naming="periods").cover


def test_a_shifted_day_stands_only_where_the_question_says_where_a_missing_day_goes() -> None:
    def plan(rule: str) -> dict:
        later = ["shift", "start_day", 1, "years", rule]
        keep = {"filter": ["and", ["ge", "visit_day", "start_day"], ["lt", "visit_day", later]]}
        return {
            "steps": [{"name": "s", "from": "rows", "do": [keep]}],
            "answer": ["from", "s", ["sum", "invoice_cents"]],
            "empty": 0,
        }

    def found(question: str, rule: str) -> list[str]:
        features = compile_plan(plan(rule), catalog(SERVICE)).features
        return [w for w in uncovered(question, SERVICE, features) if w.startswith("shifted:")]

    stated = QUESTION["G11-3"]  # 29 February goes to 1 March
    assert found(stated, "next") == []
    # A wrong plan: the question takes 29 February to 1 March, the plan to 28 February.
    assert found(stated, "clamped") and UNSAID not in found(stated, "clamped")[0]
    clamped = stated.replace("is 1 March", "is 28 February")
    assert found(clamped, "clamped") == [] and found(clamped, "next")
    silent = (
        "What is the total invoice of the visits made before the first anniversary of their own contract?"
    )
    assert found(silent, "next") and UNSAID in found(silent, "next")[0]
    assert found(silent, "clamped") and UNSAID in found(silent, "clamped")[0]
    both = stated + " Otherwise a missing day is the last day of that month."
    assert found(both, "next")


def test_a_number_of_groups_with_a_higher_total_names_no_matching_record() -> None:
    region = "region"
    ranked = (
        "Rank the four sales regions by their total invoice, highest first. A region's rank is one plus the "
        "number of regions with a strictly higher total, so tied regions share a rank. Every region takes "
        "part, and a region with no visit takes part with a total of 0."
    )
    assert taking_part(ranked, SERVICE, region) == "every"
    assert taking_part("Among the regions with a visit, which has the most?", SERVICE, region) == "matched"
    assert (
        taking_part("Of the regions with at least one visit, which has the most?", SERVICE, region)
        == "matched"
    )


def test_the_request_periods_describes_shifts_and_years_only_where_the_question_speaks_of_them() -> None:
    def system(question: str, naming: str = "periods") -> str:
        return span_draft_prompt.draft(question, TEXTILE, "none", naming)["messages"][0]["content"]  # type: ignore[arg-type]

    plain = "How many Bleached treatments are there?"
    assert span_draft_prompt.draft(plain, TEXTILE, "none", "periods") == span_draft_prompt.draft(
        plain, TEXTILE, "none", "looks"
    )
    for shifted in (QUESTION["G11-3"], QUESTION["G11-12"], "What happened two years after the first day?"):
        assert '["shift", d, N, UNIT, RULE]' in system(shifted), shifted
        assert '["shift"' not in system(shifted, "looks")
    for ranged in (QUESTION["G11-6"], QUESTION["G11-7"], "For each year from 2020 to 2023, count the rows."):
        assert '{"years": [Y1, Y2]}' in system(ranged), ranged
        assert '{"years"' not in system(ranged, "looks")
    assert '["shift"' not in system(plain) and '{"years"' not in system(plain)
    # A question that speaks of months as well gets both texts.
    both = "How many months passed, and what happened six months after the first day?"
    assert '["months", d1, d2, RULE]' in system(both) and '["shift", d, N, UNIT, RULE]' in system(both)
    assert Path(lambda body: None).naming == "algebra"


def test_a_rank_among_the_groups_with_rows_is_refused_where_every_group_takes_part() -> None:
    # The question of a rank among every listed house now reads "every"; a rank among the houses
    # with a Bleached treatment only, the wrong reading, is refused, and a rank over every listed
    # house stands.
    question = QUESTION["G11-1"]
    totals = {
        "group": ["dye_house"],
        "agg": {"total": ["sum", "dye_cost_cents", ["eq", "process_code", "Bleached"]]},
    }
    ranked = {"window": {"r": {"fn": "rank", "order": [["total", "desc"]]}}}
    named = {"filter": ["eq", "dye_house", "Lichen"]}
    matched = {
        "steps": [
            {
                "name": "s",
                "from": "rows",
                "do": [{"filter": ["eq", "process_code", "Bleached"]}, totals, ranked, named],
            }
        ],
        "answer": ["from", "s", ["max", "r"]],
        "empty": 0,
    }
    every = {
        "steps": [
            {
                "name": "s",
                "from": "places",
                "do": [
                    {
                        "calc": {
                            "total": ["rows", ["sum", "dye_cost_cents", ["eq", "process_code", "Bleached"]]]
                        }
                    },
                    ranked,
                    named,
                ],
            }
        ],
        "answer": ["from", "s", ["max", "r"]],
        "empty": 0,
    }
    cover = Path(lambda body: None, CHOSEN, naming="periods").cover
    refused = covered(question, TEXTILE, compile_plan(matched, catalog(TEXTILE)), cover)
    assert any(w.startswith("groups:") for w in refused), refused
    assert covered(question, TEXTILE, compile_plan(every, catalog(TEXTILE)), cover) == ()
