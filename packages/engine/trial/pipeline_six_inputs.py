"""Locked inputs of the second multistage study: requests, populations, references and sources.

The questions, the missing-fact names, the two reference implementations and the witness
populations are delivered by independent authors after the candidate is frozen:

    questions.json, gaps.json            the study folder
    trial.pipeline_six_python            answer(domain, index, visible) -> int
    trial.pipeline_six_sqlite            answer(domain, index, visible) -> int
    trial.pipeline_six_witnesses         population(domain) -> (parents, details)
"""

from __future__ import annotations

import ast
import json
import re
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType

from trial import pipeline_inputs, pipeline_six_population, portable_fixtures
from trial.end_score import correct_gap
from trial.end_to_end import require
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_requests import schedule
from trial.portable_truth import BASE, COUNTER
from trial.postgres_load import _sha, _strict
from trial.suggestion_catalog import compact

ROOT = BASE / "docs/trials/T-001/pipeline-six"
PATH = "trial.span_evidence_choice_path"
PYTHON = "trial.pipeline_six_python"
SQLITE = "trial.pipeline_six_sqlite"
WITNESSES = "trial.pipeline_six_witnesses"
AUTHORED = (PYTHON, SQLITE, WITNESSES)
WITNESS_ROWS = 80
_STANDARD = frozenset(
    {
        "__future__",
        "bisect",
        "calendar",
        "collections",
        "contextlib",
        "dataclasses",
        "datetime",
        "decimal",
        "enum",
        "fractions",
        "functools",
        "heapq",
        "itertools",
        "math",
        "operator",
        "re",
        "statistics",
        "typing",
    }
)
_REACHING = frozenset({"load_extension", "enable_load_extension", "backup", "iterdump", "serialize"})
_FORBIDDEN = frozenset(
    {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals", "locals", "vars"}
    | {"getattr", "setattr", "delattr", "__builtins__", "__loader__", "__spec__", "__file__"}
)
_PACKAGES = ("trial", "ontaix_engine")


def load(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def authored(name: str) -> ModuleType:
    """One module delivered by an independent author. Its absence stops the study."""
    require(name in AUTHORED)
    spec = find_spec(name)
    if spec is None:
        raise ValueError("Missing authored module " + name)
    # Only a file beside this one counts, never a module of the same name found elsewhere.
    file = Path(str(spec.origin)).resolve()
    require(file == Path(__file__).resolve().with_name(name.split(".")[-1] + ".py"))
    independent(file.read_text(encoding="utf-8"), database=name == SQLITE)
    module = import_module(name)
    require(Path(str(module.__file__)).resolve() == file)
    return module


def independent(source: str, *, database: bool) -> None:
    """Check the text of an authored module before it is imported.

    It imports only the listed standard modules, so nothing of the engine and nothing that
    reaches a file, a process or the network. It calls no built-in that opens, runs or imports.
    The SQLite reference alone may import `sqlite3`, opens only the in-memory database and
    attaches no other.
    """
    allowed = _STANDARD | ({"sqlite3"} if database else set())
    named = opened = 0
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            require(all(alias.name.split(".")[0] in allowed for alias in node.names))
        elif isinstance(node, ast.ImportFrom):
            require(node.level == 0 and (node.module or "").split(".")[0] in allowed)
            require(all(alias.asname is None and alias.name != "*" for alias in node.names))
        elif isinstance(node, ast.Name):
            require(node.id not in _FORBIDDEN)
            named += node.id == "connect"
        elif isinstance(node, ast.Attribute):
            require(not (node.attr.startswith("__") and node.attr.endswith("__")))
            require(node.attr not in _REACHING)
            named += node.attr == "connect"
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and database:
            require(re.search(r"(?i)\b(?:attach|load_extension|vacuum)\b", node.value) is None)
        elif isinstance(node, ast.Call):
            target = node.func
            name = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", None)
            if name == "connect":
                where = [a.value for a in node.args if isinstance(a, ast.Constant)]
                require(where == [":memory:"] and len(node.args) == 1 and not node.keywords)
                opened += 1
    # Every mention of the connection function is one checked call of it.
    require(named == opened and (database or not opened))


def refusals() -> dict:
    data: dict[str, list[str]] = load("gaps.json")
    require(type(data) is dict and set(data) == {str(d) for d in DOMAINS})
    for names in data.values():
        require(type(names) is list and names)
        require(all(type(s) is str and s.strip() == s and any(c.isalpha() for c in s) for s in names))
        require(len(set(names)) == len(names) and all(correct_gap([s], [s]) for s in names))
    return data


def history() -> set[str]:
    """Every question of the earlier studies, the first multistage bank included."""
    earlier = pipeline_inputs.history()
    first = json.loads((pipeline_inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    require(isinstance(first, list) and len(first) == len(DOMAINS) * 5)
    earlier.update(c["question"] for c in first)
    return earlier


def register(candidate: str):
    require(re.fullmatch(r"[a-f0-9]{7,40}", candidate))
    refusals()
    known = history()
    raw = (ROOT / "questions.json").read_text(encoding="utf-8")
    jobs = schedule(json.loads(raw), known)
    context = dict(
        candidate=candidate,
        questions=_sha(raw),
        history=_sha(compact(sorted(known))),
        jobs=_sha(compact(jobs)),
    )
    return jobs, context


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
        return pipeline_six_population.population(d, seed)
    delivered = authored(WITNESSES).population(d)
    require(isinstance(delivered, tuple) and len(delivered) == 2)
    parents: list[tuple] = delivered[0]
    details: list[tuple] = delivered[1]
    require(isinstance(parents, list) and isinstance(details, list))
    require(all(isinstance(row, tuple) and len(row) == 4 for row in parents))
    require(all(isinstance(row, tuple) and len(row) == 9 for row in details))
    source = portable_fixtures.binding(d)
    r = source.detail if isinstance(source, RelatedRelease) else source
    require(0 < len(details) <= WITNESS_ROWS and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    index = 14500 + d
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


def closure(name: str = PATH) -> set[Path]:
    """Every source file inside the two engine packages that importing one module loads.

    Imports are read from the syntax tree of each file, those inside functions included, and
    followed until no new file appears. A package contributes its own initial file. Every
    module of the two packages must resolve to a file of this checkout.
    """
    folder = Path(__file__).resolve().parents[1]
    found: set[Path] = set()
    pending = [name]
    seen: set[str] = set()
    while pending:
        module = pending.pop()
        if module in seen:
            continue
        seen.add(module)
        parts = module.split(".")
        for depth in range(1, len(parts)):
            pending.append(".".join(parts[:depth]))
        file = _source(folder, module)
        if file is None:
            # Only a package folder of this checkout has no file of its own. An import that
            # resolves nowhere here, and so perhaps elsewhere, stops the study.
            require(folder.joinpath(*parts).is_dir())
            continue
        found.add(file)
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                origin = node.module or ""
                require(node.level == 0 and bool(origin))
                targets = [origin]
                if origin.split(".")[0] in _PACKAGES:
                    package = not folder.joinpath(*origin.split(".")).with_suffix(".py").is_file()
                    for alias in node.names:
                        member = origin + "." + alias.name
                        if package and _source(folder, member) is not None:
                            targets.append(member)
                        else:
                            # The name is an attribute, so its origin is a file that defines it.
                            require(_source(folder, origin) is not None)
            else:
                continue
            pending.extend(t for t in targets if t.split(".")[0] in _PACKAGES)
    require(_source(folder, name) in found)
    return found


def manifest():
    folder = Path(__file__).parent.resolve()
    # The registered inputs of the first multistage study are dependencies, not new grading inputs.
    files = {BASE / key for key in pipeline_inputs.manifest()["inputs"]}
    paths: list[str] = load("sources.json")
    require(type(paths) is list and paths == sorted(set(paths)) and paths)
    for name in paths:
        path = (BASE / name).resolve()
        require(path.is_relative_to(folder.parent) and path.suffix == ".py")
        files.add(path)
    files.update(pipeline_inputs.ROOT / name for name in ("inputs.json", "protocol.md"))
    for name in (
        "op_plan_audit",
        "pipeline_six",
        "pipeline_six_population",
        "pipeline_six_inputs",
        "pipeline_six_python",
        "pipeline_six_sqlite",
        "pipeline_six_witnesses",
        "pipeline_six_study",
        "pipeline_six_audit",
        "pipeline_six_replay",
    ):
        files.add(folder / (name + ".py"))
    # The candidate path: every file its import loads, and every file of its family by name.
    reached = closure()
    inventory = {(BASE / name).resolve() for name in paths}
    require(reached <= inventory and folder / "span_evidence_choice_path.py" in reached)
    files.update(reached)
    for prefix in ("compose_", "stage_", "span_", "synth_"):
        files.update(folder.glob(prefix + "*.py"))
    for name in (
        "sources.json",
        "registration.md",
        "protocol.md",
        "authoring.md",
        "requests.json",
        "questions.json",
        "gaps.json",
        "targets.json",
        "runtime.json",
    ):
        files.add(ROOT / name)
    pins = {}
    for p in sorted(files):
        raw = p.read_text(encoding="utf-8")
        if p == folder / "pipeline_six_study.py":
            raw, n = re.subn('(?m)^MANIFEST = "[a-f0-9]{64}"$', 'MANIFEST = "' + "0" * 64 + '"', raw)
            require(n == 1)
        pins[p.relative_to(BASE).as_posix()] = _sha(raw)
    return dict(candidate=load("requests.json")["candidate"], inputs=pins)


def _source(folder: Path, module: str) -> Path | None:
    """The file of a module of the two engine packages, or None for a name that is not a module."""
    base = folder.joinpath(*module.split("."))
    for file in (base.with_suffix(".py"), base / "__init__.py"):
        if file.is_file():
            return file.resolve()
    return None
