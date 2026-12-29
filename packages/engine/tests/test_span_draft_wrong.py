"""Plans known to be wrong, right plans the comparison refused, and what the comparison and its
second look do with them.

`span_draft_wrong_plans.json` holds 103 plans on the developer releases, frozen with its digest.
Each is a right plan of a developer set (exact against the set's reference on its twelve
populations) with one deliberate error of a named kind: a bound written the other way, a status
swapped, a distinct count made a count of rows, an amount of the parent record summed over its
detail rows, a tie rule or a pick reversed, a group over the places or regions that occur in
place of the whole list, a day moved by one, end days counted the other way, a condition or a
sign dropped, a rounding changed. Each gives another figure than the reference on at least one
population. The comparisons of these plans are saved replies; nothing here calls a model.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from functools import cache
from pathlib import Path as FilePath

from tests.span_draft_sets import judge, sets
from tests.test_span_evidence_breadth import RELEASES
from trial.span_draft_catalog import catalog
from trial.span_draft_model import Saved
from trial.span_draft_path import CHOSEN, ONE_CALL, Checks, Path, covered
from trial.span_draft_plan import compile_plan

ASSET = FilePath(__file__).with_name("span_draft_wrong_plans.json")
DIGEST = "97e6c182a33a713becb1d29ac92aaa637033930e3770dc513269d4bfd1170171"
KINDS = {
    "bound": 12,
    "day window": 12,
    "dropped condition": 12,
    "ends": 12,
    "status": 12,
    "pick direction": 9,
    "tie rule": 8,
    "rounding": 6,
    "distinct": 5,
    "parent per detail": 5,
    "sign": 5,
    "skipped empty group": 5,
}
SAVED = Saved()
# The comparison of one call under "facts", and the chosen checks under "remains": the comparison
# with the rendering that says which rows of a step are read, and the second look.
BEFORE = Path(SAVED, Checks(cover=ONE_CALL.cover, same=True), naming="facts")
AFTER = Path(SAVED, CHOSEN, naming="remains")


@cache
def wrong_plans() -> list[dict]:
    return json.loads(ASSET.read_text(encoding="utf-8"))


@cache
def cases() -> dict:
    return {case.key: case for found in sets().values() for case in found}


def test_the_wrong_plans_are_as_frozen() -> None:
    assert hashlib.sha256(ASSET.read_bytes()).hexdigest() == DIGEST
    assert Counter(plan["kind"] for plan in wrong_plans()) == KINDS
    assert len({plan["key"] for plan in wrong_plans()}) == len(wrong_plans()) == 103


def test_every_wrong_plan_gives_another_figure_than_the_reference_and_its_right_plan_does_not() -> None:
    for plan in wrong_plans():
        case = cases()[plan["key"]]
        cat = catalog(RELEASES[case.release])
        assert judge(compile_plan(plan["right"], cat).sql, case) == "exact", plan["key"]
        assert judge(compile_plan(plan["wrong"], cat).sql, case) == "wrong", plan["key"]


def test_the_comparison_and_its_second_look_admit_what_was_measured() -> None:
    reach, admitted_before, admitted_after, again = 0, [], [], 0
    for plan in wrong_plans():
        case = cases()[plan["key"]]
        r = RELEASES[case.release]
        compiled = compile_plan(plan["wrong"], catalog(r))
        if covered(case.question, r, compiled, ONE_CALL.cover):
            continue
        reach += 1
        if not BEFORE.refusals(case.question, r, compiled):
            admitted_before.append(plan["key"])
        after = AFTER.refusals(case.question, r, compiled)
        if not after:
            admitted_after.append(plan["key"])
        again += any(reason.startswith("same again: ") for reason in after)
    # 33 of the 103 are refused by the rules the platform computes itself. Of the 70 others the
    # comparison admits two under either request, each a single call; the second look was taken
    # on every one of the 68 it refused, and admitted none.
    assert reach == 70
    assert admitted_before == ["F2c-12", "O-36"]
    assert admitted_after == ["O-36", "T-13"]
    assert again == 68


# Of the 725 right plans of the developer sets that the rules the platform computes itself pass
# (every saved draft and repair turn whose statement is exact against its reference), the
# comparison refused these 23 under one request or the other; it admitted the 702 others under
# both. `span_draft_right_refused.json` holds them, frozen with its digest.
RIGHT_ASSET = FilePath(__file__).with_name("span_draft_right_refused.json")
RIGHT_DIGEST = "1289c72df8620731b9003a5894764f35a21ca9b839295eae94472d7229640c10"
REFUSED_BEFORE = {
    "F2a-7", "F2a-9", "F2c-1", "H53b-2", "O-26", "O-31", "O2-17", "P2-3", "Q-20", "Q-30", "S2-15",
    "T-17", "T-19", "T-23", "U-13", "V-1", "Y52-14",
}  # fmt: skip
REFUSED_AFTER = {"F2a-7", "O-26", "O-31", "O2-17", "Q-20", "Q-30", "T-17", "T-19", "T-23", "V-1"}


def test_the_right_plans_the_comparison_refused_before_and_after() -> None:
    assert hashlib.sha256(RIGHT_ASSET.read_bytes()).hexdigest() == RIGHT_DIGEST
    refused_before, refused_after = set(), set()
    for plan in json.loads(RIGHT_ASSET.read_text(encoding="utf-8")):
        case = cases()[plan["key"]]
        r = RELEASES[case.release]
        compiled = compile_plan(plan["plan"], catalog(r))
        assert judge(compiled.sql, case) == "exact", plan["key"]
        assert not covered(case.question, r, compiled, ONE_CALL.cover), plan["key"]
        if BEFORE.refusals(case.question, r, compiled):
            refused_before.add(plan["key"])
        if AFTER.refusals(case.question, r, compiled):
            refused_after.add(plan["key"])
    # 17 refused under "facts"; 18 by the first comparison under "remains", of which the second
    # look admitted 8.
    assert refused_before == REFUSED_BEFORE
    assert refused_after == REFUSED_AFTER


def test_under_looks_the_route_admits_fewer_wrong_plans_than_under_spans() -> None:
    # On the saved replies: under "spans" the route admits O-36 and T-13. Under "looks" the rule
    # `backward` refuses O-36, O-21 and F2c-12, whose days run from the later check to the earlier
    # one; the second look of O-21 that answered the same is never reached. T-13 stays admitted.
    admitted: dict[str, list[str]] = {"spans": [], "looks": []}
    backward = []
    for naming, keys in admitted.items():
        path = Path(SAVED, CHOSEN, naming=naming)  # type: ignore[arg-type]
        for plan in wrong_plans():
            case = cases()[plan["key"]]
            r = RELEASES[case.release]
            found = path.refusals(case.question, r, compile_plan(plan["wrong"], catalog(r)))
            if not found:
                keys.append(plan["key"])
            if naming == "looks" and any(w.startswith("backward:") for w in found):
                backward.append(plan["key"])
    assert admitted == {"spans": ["O-36", "T-13"], "looks": ["T-13"]}
    assert sorted(backward) == ["F2c-12", "O-21", "O-36"]
    # No right plan of the frozen refused set has such days.
    for plan in json.loads(RIGHT_ASSET.read_text(encoding="utf-8")):
        r = RELEASES[cases()[plan["key"]].release]
        assert not compile_plan(plan["plan"], catalog(r)).features.backward, plan["key"]
