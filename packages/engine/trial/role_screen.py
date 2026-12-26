"""Evaluate only the development criteria registered before inference."""

from typing import TypedDict

from trial.end_to_end import require
from trial.portable_fixtures import DOMAINS
from trial.postgres_load import _sha
from trial.role_five import native
from trial.role_inputs import registered
from trial.suggestion_catalog import compact


def offered():
    """Identify impossible attempts without inspecting any private model responses."""
    jobs, pins = registered()
    options = {}
    for job, pin in zip(jobs, pins["order"], strict=True):
        if job["arm"] != "native":
            continue
        body = native(job)
        require(_sha(compact(body)) == pin)
        forms = body["response_schema"]["oneOf"]
        names = {name for branch in forms for name in branch["required"]}
        require("skip" in names and 1 <= len(names) <= 2)
        names.remove("skip")
        name = next(iter(names), "skip")
        key = job["domain"], job["index"]
        require(options.setdefault(key, name) == name)
    require(set(options) == {(d, i) for d in DOMAINS for i in range(5)})
    return options


class DevelopmentScreen(TypedDict):
    criteria: dict[str, bool]
    eligible: bool
    wrong: int


def screen(primary, stress) -> DevelopmentScreen:
    """Apply the registered wording screen after the archive has passed replay."""
    cases = [c for c in primary["cases"] if c["arm"] == "native"]
    initial = [c for c in cases if not c["repeat"]]
    require(len(initial) == 15 and len(cases) == 18)
    successes = [c for c in initial if c["index"] != 4 and c["status"] == "correct"]
    missing = [c for c in initial if c["index"] == 4]
    require(len(missing) == 3)
    witnesses = [c for c in stress["cells"] if c["arm"] == "native"]
    admitted = {(c["domain"], c["index"]) for c in initial if c["index"] != 4 and c["kind"] == "sql"}
    require(len(admitted) == len(witnesses) and {(c["domain"], c["index"]) for c in witnesses} == admitted)
    wrong = sum(p["status"] == "wrong_number" for c in cases for p in c["populations"]) + sum(
        c["status"] == "wrong_number" for c in witnesses
    )
    criteria = dict(
        calculations=len(successes) >= 6,
        releases={c["domain"] for c in successes} == set(DOMAINS),
        exact_figures=wrong == 0,
        witnesses=all(c["status"] == "correct" for c in witnesses),
        no_attempts=all(c["attempted"] is False for c in missing),
        refusals=sum(c["status"] == "correct_gap" for c in missing) >= 2,
    )
    return DevelopmentScreen(criteria=criteria, eligible=all(criteria.values()), wrong=wrong)
