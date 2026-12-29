"""The closed synthesis program language. Pure parsing: no release, model or data."""

import pytest

from trial.synth_examples import ADMITTED
from trial.synth_program import MAX_TEXT, Program, parse, render


@pytest.mark.parametrize("text", [x[2] for x in ADMITTED])
def test_example_programs_are_canonical(text):
    assert render(parse(text)) == text


def test_rendering_is_a_fixed_point():
    text = (
        "keep not (p1 or p2); rank first overall p3 and n1(cents); group entity+day; "
        "qualify n2(distinct(area,p4)) and rows(day>=first(p1))!=budget; report max(sum(units,not p2))"
    )
    once = render(parse(text))
    assert render(parse(once)) == once


def test_spacing_is_free_and_keys_are_ordered():
    assert parse("report rows( p1 or p2 )") == parse("report rows(p1 or p2)")
    assert parse("group day+entity ;report max(rows)").group == ("entity", "day")


def test_tree_of_a_staged_program():
    p = parse(
        "keep p1; rank last p2; keep n1(units); group area; qualify none(p3) and n2(rows); report groups"
    )
    assert p == Program(
        before=(("p", 1),),
        rank=("last", False, ("p", 2)),
        after=(("n", 1, "units"),),
        group=("area",),
        qualify=(("none", ("p", 3)), ("bound", 2, ("rows", None))),
        report=("groups",),
    )


def test_results_and_parent_terms():
    assert parse("report sum(cents)-budget").report == ("value", ("sum", "cents", None), "budget")
    assert parse("report budget").report == ("budget",)
    assert parse("group entity; qualify not p1 and n1(budget); report groups").qualify == (
        ("parent", 1, True),
        ("bound", 1, "budget"),
    )
    day = parse("keep day<last(); report rows").before[0]
    assert day == ("day", "lt", "last", None)


@pytest.mark.parametrize(
    "text",
    [
        "",
        " report rows",
        "report rows ",
        "report rows\n",
        "Report rows",
        "report rows>2",
        'report "rows"',
        "select count(*) from t",
        "report average(cents)",
        "report rows(p0)",
        "report rows; keep p1",
        "report rows; report rows",
        "qualify any(p1); report groups",
        "group day+day; report max(rows)",
        "keep p1 and p2 or p3; report rows",
        "group entity; qualify any(p1); qualify any(p2); report groups",
        "rank first; rank last; report rows",
        "group entity; rank first; report groups",
        "keep p1; keep p2; keep p3; keep p4; report rows",
        "keep not not p1; report rows",
        "group entity; qualify not any(p1); report groups",
        "report rows(p1",
        "report rows(p1))",
        "keep (((((p1))))); report rows",
        "keep " + " and ".join(["p1"] * 9) + "; report rows",
        "keep p1; " * 30 + "report rows",
        "keep p1;; report rows",
        "report sum(day)",
        "report distinct(cents)",
    ],
)
def test_anything_outside_the_language_raises(text):
    with pytest.raises(ValueError):
        parse(text)


def test_non_text_raises():
    for value in (None, 1, ["report rows"], {"plan": "report rows"}):
        with pytest.raises(ValueError):
            parse(value)
    assert len("keep p1; " * 30 + "report rows") > MAX_TEXT
