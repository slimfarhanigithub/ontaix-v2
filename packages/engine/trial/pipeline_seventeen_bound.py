"""The modules of the earlier studies that name their businesses, run unchanged on those of the thirteenth.

A module of the third study reads its businesses from `trial.portable_fixtures`, and the criteria
of the fourth and of the sixth reach the modules of the earlier studies through
`trial.pipeline_eight_bound` and `trial.pipeline_ten_bound`, by import. Each
module named in `BOUND` is executed again from its own source file, which is not changed, as a
separate module. In that copy, and only there, an import of `trial.portable_fixtures` gives
`trial.pipeline_seventeen_fixtures`, an import of either loader gives this module, and
an import of another module of `BOUND` gives its copy. Every other import gives the module the
rest of the process uses. The modules of the earlier studies stay as they are, so all of them
can run in one process.

    portable_truth        the witness seed and the businesses of the scoring helpers
    portable_requests     the order of the positions and the packet of a framework
    portable_replay       the order in which admitted statements are read
    paired_screen         the criteria of the third study, on which those of the fourth are built
    pipeline_seven        the five configurations, their calls and their decisions
    pipeline_seven_score  the grading against the references
    pipeline_seven_audit  the replay of the read evidence
    pipeline_seven_local  the SQLite read path of the tests
    pipeline_eight_score  the five criteria of the fourth study, with `ahead`
    pipeline_ten_score    the owner's five criteria of the sixth study

One rule is set here, for all five configurations: the name of a missing fact
(`pipeline_nine_names`). In the copy of `pipeline_seven` a record keeps the names a configuration
gave, with underscores read as spaces, and the two readings of each name. In the copy of
`pipeline_seven_score` a refusal of a missing fact is credited by those readings, which the grading
computes again from the question and requires to be the ones the record holds. Every other rule of
the grading of a refusal is the one of the earlier studies.

In the copy of `pipeline_seven` the typed plan a native record holds is compiled again with the
compiler of the route the harness builds, the one that compiled it in the position, and must give
the record's statement exactly; under the request "algebra" that is the compiler of the plan
algebra, and under the earlier requests the compiler of the typed plans.
"""

from __future__ import annotations

import builtins
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType

from trial import pipeline_nine_names, pipeline_seventeen_fixtures
from trial.span_draft_catalog import Catalog
from trial.span_draft_path import CHOSEN
from trial.span_draft_path import Path as Route

BOUND = (
    "portable_truth",
    "portable_requests",
    "portable_replay",
    "paired_screen",
    "pipeline_seven",
    "pipeline_seven_score",
    "pipeline_seven_audit",
    "pipeline_seven_local",
    "pipeline_eight_score",
    "pipeline_ten_score",
)
_FIXTURES = "trial.portable_fixtures"
_LOADERS = ("trial.pipeline_eight_bound", "trial.pipeline_ten_bound")
_HOME = Path(__file__).resolve().parent
_COPIES: dict[str, ModuleType] = {}


def module(name: str) -> ModuleType:
    """The copy of one module of `BOUND`, executed once from the source file of the module."""
    if name not in BOUND:
        raise ValueError("Not a bound module: " + name)
    if name in _COPIES:
        return _COPIES[name]
    file = _HOME / (name + ".py")
    spec = spec_from_file_location(__name__ + "." + name, file)
    if spec is None or spec.loader is None:
        raise ValueError("Unreadable module " + name)
    copy = module_from_spec(spec)
    # Every import of the copy, at load and in a function later, goes through `_load`.
    copy.__dict__["__builtins__"] = dict(builtins.__dict__, __import__=_load)
    _COPIES[name] = copy
    sys.modules[spec.name] = copy
    try:
        spec.loader.exec_module(copy)
    except BaseException:
        del _COPIES[name]
        del sys.modules[spec.name]
        raise
    if name == "pipeline_seven":
        copy.__dict__["named"] = _named
        copy.__dict__["decide"] = _decide(copy.decide)
        copy.__dict__["compile_plan"] = _compiled
    if name == "pipeline_seven_score":
        copy.__dict__["measure"] = _measure(copy.measure)
    return copy


def _compiled(plan: object, cat: Catalog):
    """A typed plan compiled by the compiler of the native route of the harness."""
    return Route(lambda request: None, CHOSEN, repair=True).compiler(plan, cat)


def _named(job: dict, missing: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """The names of a refusal as a configuration gave them, the same for every configuration."""
    return pipeline_nine_names.given(missing)


def _decide(decide):
    """The record of a position, with the two readings of every name of a refusal."""

    def decided(job: dict, pin: str, saved: dict | None, peers) -> dict:
        row = decide(job, pin, saved, peers)
        release = pipeline_seventeen_fixtures.binding(job["domain"])
        return dict(row, readings=pipeline_nine_names.readings(row["missing"], job["question"], release))

    return decided


def _measure(measure):
    """The grading of the earlier studies, with a refusal of a missing fact credited by the readings
    of its names."""

    def measured(jobs: list[dict], records: list[dict], gaps: dict, answers: dict, execute) -> list[dict]:
        cases = measure(jobs, records, gaps, answers, execute)
        for job, record, case in zip(jobs, records, cases, strict=True):
            release = pipeline_seventeen_fixtures.binding(job["domain"])
            read = pipeline_nine_names.readings(record["missing"], job["question"], release)
            if record.get("readings") != read:
                raise ValueError("The readings of a refusal are not those of its names")
            if case["status"] in ("correct_gap", "wrong_gap"):
                accepted = gaps[str(case["domain"])]
                case["status"] = (
                    "correct_gap" if pipeline_nine_names.credited(read, accepted) else "wrong_gap"
                )
        return cases

    return measured


def _target(name: str) -> ModuleType | None:
    """What an absolute import of `name` gives inside a copy, where it differs from the process."""
    if name == _FIXTURES:
        return pipeline_seventeen_fixtures
    if name in _LOADERS:
        return sys.modules[__name__]
    short = name.removeprefix("trial.")
    if short != name and short in BOUND:
        return module(short)
    return None


def _load(name, globals=None, locals=None, fromlist=(), level=0):
    if level:
        raise ImportError("A bound module uses absolute imports only")
    found = _target(name)
    if found is not None:
        if not fromlist:
            raise ImportError("A bound module is imported with from: " + name)
        return found
    loaded = builtins.__import__(name, globals, locals, fromlist, level)
    if name != "trial" or not fromlist:
        return loaded
    names = [n for n in fromlist if n != "*"]
    if not any(_target("trial." + n) for n in names):
        return loaded
    # `from trial import a, b`: the names of the bound modules give their copies.
    space = ModuleType("trial")
    for n in names:
        setattr(space, n, _target("trial." + n) or getattr(loaded, n))
    return space
