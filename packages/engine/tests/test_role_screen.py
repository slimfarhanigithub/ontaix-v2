"""Decision rules are independent of any particular model output."""

import pytest

from trial.portable_fixtures import DOMAINS
from trial.role_screen import screen


@pytest.fixture
def boundary():
    originals = []
    repeats = []
    cells = []
    for d in DOMAINS:
        for i in range(5):
            ok = i < 2
            absent = i == 4
            named = absent and d != DOMAINS[-1]
            kind = "sql" if ok else "gap" if named else "blocked"
            status = "correct" if ok else "correct_gap" if named else "blocked"
            c = dict(
                domain=d,
                index=i,
                arm="native",
                repeat=False,
                attempted=ok,
                kind=kind,
                status=status,
                populations=[] if absent else [dict(status=status) for _ in range(8)],
            )
            originals.append(c)
            if ok:
                cells.append(dict(domain=d, index=i, arm="native", status="correct"))
            if i == 2:
                repeats.append(dict(c, repeat=True, populations=[dict(status=status) for _ in range(8)]))
    return dict(cases=originals + repeats), dict(cells=cells)


def test_all_six_requirements_are_enforced(boundary):
    primary, extra = boundary
    assert screen(primary, extra)["eligible"]
    cases = primary["cases"]
    for row, key, value, criterion in (
        (cases[0], "status", "plan", "calculations"),
        (cases[4], "status", "wrong_gap", "refusals"),
        (cases[14], "attempted", True, "no_attempts"),
        (cases[-1]["populations"][7], "status", "wrong_number", "exact_figures"),
        (extra["cells"][0], "status", "plan", "witnesses"),
    ):
        old = row[key]
        row[key] = value
        result = screen(primary, extra)
        assert not result["eligible"] and not result["criteria"][criterion]
        row[key] = old
    for i in (0, 1, 7, 8):
        cases[i]["status"] = "correct" if i >= 7 else "blocked"
        cases[i]["kind"] = "sql" if i >= 7 else "blocked"
        cases[i]["attempted"] = i >= 7
        for p in cases[i]["populations"]:
            p["status"] = cases[i]["status"]
    for i in (0, 1):
        extra["cells"][i].update(domain=cases[7 + i]["domain"], index=cases[7 + i]["index"])
    two = screen(primary, extra)
    assert two["criteria"]["calculations"] and not two["criteria"]["releases"] and not two["eligible"]


def test_wrong_witness_or_incomplete_witness_table_never_passes(boundary):
    primary, extra = boundary
    extra["cells"][0]["status"] = "wrong_number"
    check = screen(primary, extra)
    assert not check["eligible"] and check["wrong"] == 1
    extra["cells"].pop()
    with pytest.raises(ValueError):
        screen(primary, extra)
