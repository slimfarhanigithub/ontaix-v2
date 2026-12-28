"""Locked inputs of the hosted comparison: requests, populations, references and sources.

The questions, the missing-fact names, the two reference implementations and the witness
populations are delivered by independent authors after the candidate is frozen:

    questions.json, gaps.json            the study folder
    trial.pipeline_seven_python          answer(domain, index, visible) -> int
    trial.pipeline_seven_sqlite          answer(domain, index, visible) -> int
    trial.pipeline_seven_witnesses       population(domain) -> (parents, details)

`requests.json` holds the digest of the first request of every position. The later requests of
a position depend on the replies and are bound to it when they are sent.

A registration that cannot hold says why: a question that is not eligible is named with its
business, its index and the rule it breaks, a witness row with its table and its identifier,
and a file that is missing with its name, before anything is pinned.
"""

from __future__ import annotations

import json
import re
from datetime import date
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType

from trial import pipeline_seven_population, pipeline_six_inputs, portable_fixtures
from trial.end_score import correct_gap
from trial.end_to_end import require
from trial.pipeline_six_inputs import closure, independent
from trial.portable_admission import eligible
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_requests import schedule
from trial.portable_truth import BASE, COUNTER
from trial.postgres_load import _sha, _strict
from trial.suggestion_catalog import compact

ROOT = BASE / "docs/trials/T-001/pipeline-seven"
# The folder of the modules the authors deliver: the one of this file.
HOME = Path(__file__).resolve().parent
REGISTERED = "docs/trials/T-001/pipeline-seven/"
DOCUMENTS = (
    "sources.json",
    "registration.md",
    "protocol.md",
    "authoring.md",
    "requests.json",
    "questions.json",
    "gaps.json",
    "targets.json",
    "runtime.json",
)
PATH = "trial.span_draft_path"
PYTHON = "trial.pipeline_seven_python"
SQLITE = "trial.pipeline_seven_sqlite"
WITNESSES = "trial.pipeline_seven_witnesses"
AUTHORED = (PYTHON, SQLITE, WITNESSES)
WITNESS_ROWS = 80
_LOADED: dict[tuple[Path, str], ModuleType] = {}
STUDY = (
    "pipeline_seven",
    "pipeline_seven_admission",
    "pipeline_seven_model",
    "pipeline_seven_peers",
    "pipeline_seven_haystack",
    "pipeline_seven_pydantic",
    "pipeline_seven_score",
    "pipeline_seven_population",
    "pipeline_seven_inputs",
    "pipeline_seven_study",
    "pipeline_seven_audit",
    "pipeline_seven_replay",
)


def load(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def authored(name: str) -> ModuleType:
    """One module delivered by an independent author. Its absence stops the study."""
    require(name in AUTHORED)
    # Only the file of that name in the folder of the authors counts, never a module of the
    # same name found elsewhere: it is loaded from its path, and again when its text changes.
    file = HOME / (name.split(".")[-1] + ".py")
    if not file.is_file():
        raise ValueError("Missing authored module " + name)
    text = file.read_text(encoding="utf-8")
    key = (file, _sha(text))
    if key not in _LOADED:
        independent(text, database=name == SQLITE)
        spec = spec_from_file_location(name, file)
        if spec is None or spec.loader is None:
            raise ValueError("Unreadable authored module " + name)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        _LOADED[key] = module
    return _LOADED[key]


def refusals() -> dict:
    data: dict[str, list[str]] = load("gaps.json")
    require(type(data) is dict and set(data) == {str(d) for d in DOMAINS})
    for names in data.values():
        require(type(names) is list and names)
        require(all(type(s) is str and s.strip() == s and any(c.isalpha() for c in s) for s in names))
        require(len(set(names)) == len(names) and all(correct_gap([s], [s]) for s in names))
    return data


def history() -> set[str]:
    """Every question of the earlier studies, both multistage banks included."""
    earlier = pipeline_six_inputs.history()
    second = json.loads((pipeline_six_inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    require(isinstance(second, list) and len(second) == len(DOMAINS) * 5)
    earlier.update(c["question"] for c in second)
    return earlier


def register(candidate: str):
    require(re.fullmatch(r"[a-f0-9]{7,40}", candidate))
    refusals()
    known = history()
    raw = (ROOT / "questions.json").read_text(encoding="utf-8")
    bank = json.loads(raw)
    found = ineligible(bank, known)
    if found:
        raise ValueError("The bank cannot be registered: " + "; ".join(found))
    jobs = schedule(bank, known)
    context = dict(
        candidate=candidate,
        questions=_sha(raw),
        history=_sha(compact(sorted(known))),
        jobs=_sha(compact(jobs)),
    )
    return jobs, context


def ineligible(bank: object, known: set[str]) -> list[str]:
    """What stops a bank of questions from being registered, each with the business and the
    index of its question; empty for a bank that can be registered. A question is quoted
    nowhere: it is named by its place."""
    if type(bank) is not list or len(bank) != len(DOMAINS) * 5:
        return [f"the bank must be a list of {len(DOMAINS) * 5} questions"]
    keys = {"domain", "index", "question"}
    if not all(type(q) is dict and set(q) == keys for q in bank):
        return ["every question needs exactly the fields domain, index and question"]
    if not all(type(q["domain"]) is int and type(q["index"]) is int for q in bank):
        return ["domain and index must be integers"]
    places = sorted((q["domain"], q["index"]) for q in bank)
    wanted = [(d, i) for d in DOMAINS for i in range(5)]
    if places != wanted:
        gone = sorted(set(wanted) - set(places))
        extra = sorted({p for p in places if p not in wanted or places.count(p) > 1})
        return [
            f"the bank needs one question for each business and index: missing {gone}, not expected {extra}"
        ]
    found = []
    seen: dict[str, str] = {}
    earlier = {" ".join(text.casefold().split()) for text in known}
    for q in bank:
        place, text = f"question {q['domain']}/{q['index']}", q["question"]
        if type(text) is not str or not text.strip():
            found.append(place + " is not a text")
            continue
        if len(text) > 1500 or text.strip() != text or "\x00" in text:
            found.append(
                place + " is longer than 1500 characters, starts or ends with a space, or holds a NUL"
            )
        if not eligible(text, portable_fixtures.binding(q["domain"])):
            found.append(place + " names a place or a value outside its release")
        normal = " ".join(text.casefold().split())
        if normal in earlier:
            found.append(place + " is a question of an earlier study")
        if normal in seen:
            found.append(place + " repeats " + seen[normal])
        seen.setdefault(normal, place)
    return found


def registered():
    pins = load("requests.json")
    jobs, context = register(pins["candidate"])
    require(set(pins) == set(context) | {"order"})
    require(all(pins[k] == v for k, v in context.items()))
    require(len(pins["order"]) == 90 and all(re.fullmatch("[a-f0-9]{64}", h) for h in pins["order"]))
    return jobs, {k: pins[k] for k in ("jobs", "order")}


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    from ontaix_engine.analytics.related import RelatedRelease
    from trial.related_data import validate_rows
    from trial.related_fixture import commands, install, project, scoped
    from trial.typed_reference import is_flag
    from trial.typed_requests import TYPES

    require(type(d) is int and d in DOMAINS and type(seed) is int)
    if seed != COUNTER:
        return pipeline_seven_population.population(d, seed)
    delivered = authored(WITNESSES).population(d)
    require(isinstance(delivered, tuple) and len(delivered) == 2)
    parents: list[tuple] = delivered[0]
    details: list[tuple] = delivered[1]
    require(isinstance(parents, list) and isinstance(details, list))
    require(all(isinstance(row, tuple) and len(row) == 4 for row in parents))
    require(all(isinstance(row, tuple) and len(row) == 9 for row in details))
    for table, rows, whole, day in (("parent", parents, (0, 2), 1), ("detail", details, (0, 1, 4, 5), 2)):
        for row in rows:
            where = f"Witness of business {d}, {table} row {row[0]!r}: "
            if not all(type(row[i]) is int and -(2**63) <= row[i] < 2**63 for i in whole):
                raise ValueError(where + "an integer is not a whole number of 64 bits")
            if not _iso(row[day]):
                raise ValueError(where + "the day is not an ISO date such as 2024-02-29")
    source = portable_fixtures.binding(d)
    r = source.detail if isinstance(source, RelatedRelease) else source
    require(0 < len(details) <= WITNESS_ROWS and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    index = 14700 + d
    if isinstance(source, RelatedRelease):
        require(0 < len(parents) <= WITNESS_ROWS and len({row[0] for row in parents}) == len(parents))
        require(all(row[1] in {p[0] for p in parents} for row in details))
        require(any(row[3] not in source.permitted_zones for row in parents))
        visible = project(source, parents, details)
        validate_rows(source, *visible)
        return visible, commands(source, parents, details, index)
    require(not parents)
    view = sorted(row for row in details if row[7] in r.permitted_areas)
    parts = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), 2 * index)
    return (view,), [parts]


def _iso(day: object) -> bool:
    """Whether a value is a calendar day written as YYYY-MM-DD."""
    if type(day) is not str:
        return False
    try:
        return date.fromisoformat(day).isoformat() == day
    except ValueError:
        return False


def values():
    first_author, second_author = authored(PYTHON), authored(SQLITE)
    observations = []
    points = []
    for d in DOMAINS:
        for seed in (*SEEDS, COUNTER):
            visible, commands = population(d, seed)
            observations.append(
                dict(domain=d, seed=seed, source=_sha(_strict(visible)), install=_sha(compact(commands)))
            )
            for i in range(4):
                first = first_author.answer(d, i, visible)
                second = second_author.answer(d, i, visible)
                if type(first) is not int or type(second) is not int or first != second:
                    raise ValueError(f"Reference disagreement: {d} {seed} {i} {first} {second}")
                if seed == COUNTER and not first:
                    raise ValueError(f"Missing counterexample: {d} {i}")
                points.append(dict(domain=d, seed=seed, index=i, value=first))
    require(len(points) == 108 and len(observations) == 27)
    return dict(populations=observations, targets=points)


def targets():
    computed = values()
    require(compact(computed) == compact(json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))))
    items = {(p["domain"], p["index"], p["seed"]): (p["value"], p["value"]) for p in computed["targets"]}
    return (
        {k: v for k, v in items.items() if k[2] != COUNTER},
        {k: v for k, v in items.items() if k[2] == COUNTER},
    )


def absent(skip: tuple[str, ...] = ()) -> list[str]:
    """The files a registration pins that are not there: the documents of the study folder,
    apart from those named in `skip`, and the modules of the study and of its authors."""
    folder = Path(__file__).parent.resolve()
    wanted = [ROOT / name for name in DOCUMENTS if name not in skip]
    wanted += [folder / (name + ".py") for name in STUDY]
    wanted += [HOME / (module.split(".")[-1] + ".py") for module in AUTHORED]
    return [_key(p) for p in wanted if not p.is_file()]


def _key(path: Path) -> str:
    """The registered name of a file: its place in the repository, with the study folder under
    its fixed name."""
    if path.parent == ROOT:
        return REGISTERED + path.name
    if path.parent == HOME:
        return "packages/engine/trial/" + path.name
    return path.relative_to(BASE).as_posix()


def manifest():
    gone = absent()
    if gone:
        raise ValueError("Missing registered input: " + ", ".join(gone))
    folder = Path(__file__).parent.resolve()
    # The files the second multistage study registered are dependencies, not new grading inputs.
    # Their names are read from its registration; each is pinned here as this checkout holds it.
    earlier: dict[str, str] = json.loads(
        (pipeline_six_inputs.ROOT / "inputs.json").read_text(encoding="utf-8")
    )["inputs"]
    require(type(earlier) is dict and earlier and all(type(key) is str for key in earlier))
    files = {BASE / key for key in earlier}
    paths: list[str] = load("sources.json")
    require(type(paths) is list and paths == sorted(set(paths)) and paths)
    for name in paths:
        path = (BASE / name).resolve()
        require(path.is_relative_to(folder.parent) and path.suffix == ".py")
        files.add(path)
    files.update(pipeline_six_inputs.ROOT / name for name in ("inputs.json", "protocol.md"))
    for name in ("op_plan_audit", *STUDY):
        files.add(folder / (name + ".py"))
    files.update(HOME / (module.split(".")[-1] + ".py") for module in AUTHORED)
    # The native route: every file its import loads, and every file of its family by name.
    reached = closure(PATH)
    inventory = {(BASE / name).resolve() for name in paths}
    require(reached <= inventory and folder / "span_draft_path.py" in reached)
    files.update(reached)
    for prefix in ("compose_", "stage_", "span_", "synth_"):
        files.update(folder.glob(prefix + "*.py"))
    files.update(ROOT / name for name in DOCUMENTS)
    still = sorted(_key(p) for p in files if not p.is_file())
    if still:
        raise ValueError("Missing registered input: " + ", ".join(still))
    pins = {}
    for p in sorted(files):
        raw = p.read_text(encoding="utf-8")
        if p == folder / "pipeline_seven_study.py":
            raw, n = re.subn('(?m)^MANIFEST = "[a-f0-9]{64}"$', 'MANIFEST = "' + "0" * 64 + '"', raw)
            require(n == 1)
        pins[_key(p)] = _sha(raw)
    return dict(candidate=load("requests.json")["candidate"], inputs=pins)
