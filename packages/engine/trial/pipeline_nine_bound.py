"""The modules of the earlier studies that name their businesses, run unchanged on those of the fifth.

A module of the third study reads its businesses from `trial.portable_fixtures`, and the criteria
of the fourth reach the modules of the third through `trial.pipeline_eight_bound`, by import. Each
module named in `BOUND` is executed again from its own source file, which is not changed, as a
separate module. In that copy, and only there, an import of `trial.portable_fixtures` gives
`trial.pipeline_nine_fixtures`, an import of `trial.pipeline_eight_bound` gives this module, and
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

One rule of the copy of `pipeline_seven` is set here: the name of a missing fact. The native route
names a missing fact itself, with its own name handling, so the name a native position gives is
kept as the route gives it. The name a framework gives is read by the rule of the earlier
studies, the function `named` of `pipeline_seven`, unchanged.
"""

from __future__ import annotations

import builtins
import sys
from collections.abc import Callable
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType

from trial import pipeline_nine_fixtures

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
)
_FIXTURES = "trial.portable_fixtures"
_LOADER = "trial.pipeline_eight_bound"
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
        copy.__dict__["named"] = _names(copy.named)
    return copy


def _names(framework: Callable[[dict, tuple[str, ...] | list[str]], tuple[str, ...]]):
    """The names of a refusal as the grading reads them: a native name as the route gave it, a
    framework name by the rule of the earlier studies."""

    def named(job: dict, missing: tuple[str, ...] | list[str]) -> tuple[str, ...]:
        if job["arm"] == "native":
            return tuple(missing)
        return framework(job, missing)

    return named


def _target(name: str) -> ModuleType | None:
    """What an absolute import of `name` gives inside a copy, where it differs from the process."""
    if name == _FIXTURES:
        return pipeline_nine_fixtures
    if name == _LOADER:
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
