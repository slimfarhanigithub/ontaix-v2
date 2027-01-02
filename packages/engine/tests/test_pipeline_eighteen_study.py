"""The inputs of the fourteenth comparison before its authors deliver: what is fixed and what is refused,
and every step from registration to the verdict on a bank, references and witnesses written here
in a temporary folder. Nothing here is a question, a reference or a witness of the study."""

import json
import re
from pathlib import Path

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial import pipeline_eighteen_bound, pipeline_eighteen_population, pipeline_seventeen_inputs
from trial import pipeline_eighteen_inputs as inputs
from trial import pipeline_eighteen_score as verdicts
from trial import pipeline_nine_names as names
from trial.pipeline_eighteen_fixtures import DOMAINS, binding
from trial.portable_truth import COUNTER

seven = pipeline_eighteen_bound.module("pipeline_seven")
grading = pipeline_eighteen_bound.module("pipeline_seven_score")
local = pipeline_eighteen_bound.module("pipeline_seven_local")
PIN = "a" * 64
GAPS = {"84": ["wind speed"], "85": ["breed"], "86": ["ladder height"]}
DETAIL = (1, 1, "2024-02-29", "P", 1, 100, None, "Odeum", True)


@pytest.fixture(scope="module")
def known():
    """Every question of the earlier studies, verified once for the tests of this file."""
    return frozenset(inputs.history())


@pytest.fixture
def verified(known, monkeypatch):
    """The verified history, served without verifying the earlier studies again."""
    monkeypatch.setattr(inputs, "history", lambda: set(known))


def test_the_history_holds_every_question_of_the_six_multistage_banks(known):
    thirteenth = json.loads((pipeline_seventeen_inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    assert len(thirteenth) == 15 and {q["question"] for q in thirteenth} <= known
    assert pipeline_seventeen_inputs.history() < known and len(known) == 472


def test_a_reference_or_a_witness_that_no_author_delivered_stops_the_study(tmp_path, monkeypatch):
    monkeypatch.setattr(inputs, "HOME", tmp_path)
    for name in inputs.AUTHORED:
        with pytest.raises(ValueError, match="Missing authored module " + name):
            inputs.authored(name)
    with pytest.raises(ValueError):
        inputs.authored("trial.pipeline_eight_python")


def test_the_modules_the_authors_delivered_are_the_registered_ones():
    pins = inputs.load("inputs.json")["inputs"]
    for module in inputs.AUTHORED:
        file = inputs.HOME / (module.split(".")[-1] + ".py")
        assert file.is_file()
        assert pins["packages/engine/trial/" + file.name] == inputs._sha(file.read_text(encoding="utf-8"))


def test_the_primary_populations_are_those_of_the_generator_of_this_study():
    for d in DOMAINS:
        assert inputs.population(d, 3) == pipeline_eighteen_population.population(d, 3)
    assert COUNTER not in range(8)


def test_every_module_of_the_study_is_a_file_of_this_checkout():
    folder = Path(inputs.__file__).parent
    for name in inputs.STUDY:
        assert (folder / (name + ".py")).is_file()
    assert inputs.PATH == "trial.span_draft_path" and (folder / "span_draft_path.py").is_file()


def test_the_candidate_is_named_by_a_commit_at_registration(verified):
    assert not hasattr(inputs, "CANDIDATE")
    for name in ("", "HEAD", "674BC0A", "674bc0", "674bc0a;x"):
        with pytest.raises(ValueError):
            inputs.register(name)


def _bank():
    """Fifteen questions that no earlier study asked."""
    return [
        dict(
            domain=d, index=i, question=f"For the temporary bank of business {d}, what is figure number {i}?"
        )
        for d in DOMAINS
        for i in range(5)
    ]


def _study(tmp_path, monkeypatch, bank=None):
    """A study folder and a folder of authors in a temporary place, with the files a registration pins."""
    root, home = tmp_path / "study", tmp_path / "authors"
    root.mkdir()
    home.mkdir()
    monkeypatch.setattr(inputs, "ROOT", root)
    monkeypatch.setattr(inputs, "HOME", home)
    (root / "questions.json").write_text(json.dumps(_bank() if bank is None else bank), encoding="utf-8")
    (root / "gaps.json").write_text(json.dumps(GAPS), encoding="utf-8")
    return root, home


def test_a_bank_written_here_is_registered_in_the_order_of_the_study(tmp_path, monkeypatch, verified):
    root, _ = _study(tmp_path, monkeypatch)
    jobs, context = inputs.register("abcdef1")
    assert len(jobs) == 90 and {j["arm"] for j in jobs} == set(seven.ARMS)
    assert [j["question"] for j in jobs[:75:5]] == [q["question"] for q in _bank()]
    assert sum(j["repeat"] for j in jobs) == 15 and all(j["index"] == 2 for j in jobs if j["repeat"])
    raw = (root / "questions.json").read_text(encoding="utf-8")
    assert context["candidate"] == "abcdef1" and context["questions"] == inputs._sha(raw)
    order = ["a" * 64] * 90
    (root / "requests.json").write_text(json.dumps(dict(context, order=order)), encoding="utf-8")
    assert inputs.registered() == (jobs, dict(jobs=context["jobs"], order=order))
    # The candidate is a commit; the launcher checks the checkout against it.
    (root / "requests.json").write_text(
        json.dumps(dict(context, candidate="HEAD", order=order)), encoding="utf-8"
    )
    with pytest.raises(ValueError):
        inputs.registered()
    (root / "requests.json").write_text(json.dumps(dict(context, order=order)), encoding="utf-8")
    (root / "questions.json").write_text(
        raw.replace("figure number 3", "figure number three"), encoding="utf-8"
    )
    with pytest.raises(ValueError):
        inputs.registered()


def test_a_bank_that_cannot_be_registered_says_which_question_and_why(tmp_path, monkeypatch, verified):
    thirteenth = json.loads((pipeline_seventeen_inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    asked = thirteenth[0]["question"]
    cases = {
        "question 84/0 is a question of an earlier study": lambda b: b[0].update(question=asked),
        "question 85/1 is a question of an earlier study": lambda b: b[6].update(
            question="  ".join(asked.upper().split())
        ),
        "question 84/1 repeats question 84/0": lambda b: b[1].update(question=b[0]["question"]),
        "question 86/4 is not a text": lambda b: b[14].update(question=" "),
        "question 85/0 is longer than 1500 characters": lambda b: b[5].update(question="How many? " * 200),
        "question 84/2 names a place or a value outside its release": lambda b: b[2].update(
            question="How many screenings were at the Granary auditorium?"
        ),
        "missing [(86, 4)], not expected [(86, 3)]": lambda b: b[14].update(index=3),
        "the bank must be a list of 15 questions": lambda b: b.pop(),
        "every question needs exactly the fields": lambda b: b[2].update(answer=4),
        "domain and index must be integers": lambda b: b[2].update(index="2"),
    }
    for number, (message, change) in enumerate(cases.items()):
        bank = _bank()
        change(bank)
        found = inputs.ineligible(bank, inputs.history())
        assert any(message in line for line in found), (message, found)
        folder = tmp_path / str(number)
        folder.mkdir()
        with monkeypatch.context() as patch:
            _study(folder, patch, bank)
            with pytest.raises(ValueError) as stop:
                inputs.register("abcdef1")
        assert message in str(stop.value)
        # A question is named by its place and never quoted.
        assert asked not in str(stop.value)


def _documents(root, home):
    engine = Path(inputs.__file__).resolve().parents[1]
    # The inventory leaves out the modules of the authors, which are pinned from their own folder.
    authored = {engine / "trial" / (module.split(".")[-1] + ".py") for module in inputs.AUTHORED}
    inventory = sorted(
        p.relative_to(inputs.BASE).as_posix()
        for folder in ("trial", "ontaix_engine")
        for p in (engine / folder).rglob("*.py")
        if p not in authored
    )
    (root / "sources.json").write_text(json.dumps(inventory), encoding="utf-8")
    for name in ("registration.md", "protocol.md", "authoring.md", "targets.json", "runtime.json"):
        (root / name).write_text("temporary " + name + "\n", encoding="utf-8")
    (root / "requests.json").write_text(json.dumps(dict(candidate="abcdef1")), encoding="utf-8")
    for module in inputs.AUTHORED:
        (home / (module.split(".")[-1] + ".py")).write_text("# temporary " + module + "\n", encoding="utf-8")


def test_the_manifest_pins_the_study_folder_the_authors_the_thirteenth_study_and_the_native_route(
    tmp_path, monkeypatch
):
    root, home = _study(tmp_path, monkeypatch)
    _documents(root, home)
    assert inputs.absent() == []
    manifest = inputs.manifest()
    pins = manifest["inputs"]
    assert manifest["candidate"] == "abcdef1"
    for name in inputs.DOCUMENTS:
        text = (root / name).read_text(encoding="utf-8")
        assert pins["docs/trials/T-001/pipeline-eighteen/" + name] == inputs._sha(text)
    for module in inputs.AUTHORED:
        file = module.split(".")[-1] + ".py"
        assert pins["packages/engine/trial/" + file] == inputs._sha((home / file).read_text(encoding="utf-8"))
    for name in (*inputs.STUDY, "span_draft_path", "span_draft_admission", "span_draft_name"):
        assert "packages/engine/trial/" + name + ".py" in pins
    thirteenth = json.loads((pipeline_seventeen_inputs.ROOT / "inputs.json").read_text(encoding="utf-8"))[
        "inputs"
    ]
    assert set(thirteenth) <= set(pins)
    assert "docs/trials/T-001/pipeline-seventeen/inputs.json" in pins
    assert all(len(value) == 64 for value in pins.values()) and not any(str(tmp_path) in key for key in pins)
    # The study module holds the digest of the registered manifest, and its pin does not depend on it.
    study = Path(inputs.__file__).with_name("pipeline_eighteen_study.py").read_text(encoding="utf-8")
    registered = inputs._sha((inputs.BASE / inputs.REGISTERED / "inputs.json").read_text(encoding="utf-8"))
    assert 'MANIFEST = "' + registered + '"' in study and registered != "0" * 64
    zeroed = study.replace('MANIFEST = "' + registered + '"', 'MANIFEST = "' + "0" * 64 + '"')
    assert pins["packages/engine/trial/pipeline_eighteen_study.py"] == inputs._sha(zeroed)
    assert inputs.manifest() == manifest
    (root / "gaps.json").write_text(json.dumps(dict(GAPS, **{"84": ["wind"]})), encoding="utf-8")
    assert inputs.manifest() != manifest


@pytest.mark.parametrize(
    "gone",
    ["registration.md", "questions.json", "sources.json", "runtime.json", "pipeline_eighteen_witnesses.py"],
)
def test_the_manifest_names_a_missing_file_and_pins_nothing(tmp_path, monkeypatch, gone):
    root, home = _study(tmp_path, monkeypatch)
    _documents(root, home)
    folder = home if gone.endswith(".py") else root
    (folder / gone).unlink()
    before = sorted(p.name for p in (*root.iterdir(), *home.iterdir()))
    assert [name.rsplit("/", 1)[-1] for name in inputs.absent()] == [gone]
    with pytest.raises(ValueError, match="Missing registered input: .*" + gone.replace(".", r"\.")):
        inputs.manifest()
    assert sorted(p.name for p in (*root.iterdir(), *home.iterdir())) == before
    assert inputs.absent((gone,)) == ([] if folder == root else inputs.absent())


def _witnesses(home, parents, details):
    text = f"def population(domain):\n    return ({parents!r}, {details!r})\n"
    (home / "pipeline_eighteen_witnesses.py").write_text(text, encoding="utf-8")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({2: "2024-02-30"}, "Witness of business 84, detail row 1: the day is not an ISO date"),
        ({2: "29/02/2024"}, "the day is not an ISO date"),
        ({2: 20240229}, "the day is not an ISO date"),
        ({5: 2**63}, "Witness of business 84, detail row 1: an integer is not a whole number of 64 bits"),
        ({4: 1.0}, "an integer is not a whole number of 64 bits"),
        ({1: True}, "an integer is not a whole number of 64 bits"),
    ],
)
def test_a_witness_row_with_a_day_or_an_integer_out_of_form_is_named(tmp_path, monkeypatch, change, message):
    _, home = _study(tmp_path, monkeypatch)
    row = tuple(change.get(n, value) for n, value in enumerate(DETAIL))
    _witnesses(home, [], [row])
    with pytest.raises(ValueError, match=message):
        inputs.population(84, COUNTER)


def test_a_parent_row_of_a_witness_is_checked_the_same_way(tmp_path, monkeypatch):
    _, home = _study(tmp_path, monkeypatch)
    _witnesses(home, [(7, "2024-13-01", 100, "Stellar")], [DETAIL])
    with pytest.raises(ValueError, match="Witness of business 85, parent row 7: the day is not an ISO date"):
        inputs.population(85, COUNTER)


def test_a_witness_condition_must_follow_the_definition_of_its_business(tmp_path, monkeypatch):
    _, home = _study(tmp_path, monkeypatch)
    outside = (2, 1, "2024-03-01", "P", 1, 100, "\n", "Granary", False)
    _witnesses(home, [], [DETAIL, outside])
    assert len(inputs.population(84, COUNTER)[0][0]) == 1
    # A note of a line feed is not blank: the screening is checked.
    _witnesses(home, [], [DETAIL, outside[:8] + (True,)])
    with pytest.raises(ValueError):
        inputs.population(84, COUNTER)


def test_an_authored_module_is_read_from_the_folder_of_the_authors_and_again_when_it_changes(
    tmp_path, monkeypatch
):
    _, home = _study(tmp_path, monkeypatch)
    file = home / "pipeline_eighteen_python.py"
    file.write_text("def answer(domain, index, visible):\n    return 1\n", encoding="utf-8")
    first = inputs.authored(inputs.PYTHON)
    assert first.answer(84, 0, ()) == 1 and inputs.authored(inputs.PYTHON) is first
    file.write_text("def answer(domain, index, visible):\n    return 20\n", encoding="utf-8")
    assert inputs.authored(inputs.PYTHON).answer(84, 0, ()) == 20
    for reaching in ("import os\n", "from trial import pipeline_eighteen_inputs\n", "open('x')\n"):
        file.write_text(reaching + "def answer(domain, index, visible):\n    return 3\n", encoding="utf-8")
        with pytest.raises(ValueError):
            inputs.authored(inputs.PYTHON)


# Stand-ins for the authors, written only for the tests of the harness: each answers one plain
# figure that a single statement can read, on any business.
STAND_IN_PYTHON = """
def answer(domain, index, visible):
    if domain not in (84, 85, 86) or index not in (0, 1, 2, 3):
        raise ValueError("unknown question")
    details = visible[-1]
    if index == 0:
        return len(details)
    if index == 1:
        return sum(row[4] for row in details)
    if index == 2:
        return len({row[2] for row in details})
    return sum(row[5] for row in details)
"""
STAND_IN_SQLITE = """
import sqlite3


def answer(domain, index, visible):
    if domain not in (84, 85, 86) or index not in (0, 1, 2, 3):
        raise ValueError("unknown question")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE d (i, k, day, code, units, cents, note, place, flag)")
    db.executemany("INSERT INTO d VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", visible[-1])
    sql = (
        "SELECT count(*) FROM d",
        "SELECT coalesce(sum(units), 0) FROM d",
        "SELECT count(DISTINCT day) FROM d",
        "SELECT coalesce(sum(cents), 0) FROM d",
    )[index]
    value = db.execute(sql).fetchone()[0]
    db.close()
    return int(value)
"""
STAND_IN_WITNESSES = """
def population(domain):
    place = {84: "Odeum", 85: "Kepler", 86: "Ruy"}[domain]
    code = {84: "P", 85: "Q", 86: "A"}[domain]
    flag = {84: True, 85: False, 86: True}[domain]
    details = [
        (1, 10, "2024-02-29", code, 3, 250, None, place, flag),
        (2, 10, "2024-03-01", code, -1, -40, None, place, flag),
        (3, 11, "2024-03-01", code, 7, 900, None, "Elsewhere", flag),
    ]
    if domain != 85:
        return [], details
    return [(10, "2024-02-28", 500, "Cosmology"), (11, "2024-02-28", 0, "Elsewhere")], details
"""


def test_every_step_before_the_questions_runs_on_stand_in_inputs(tmp_path, monkeypatch, verified):
    root, home = _study(tmp_path, monkeypatch)
    for name, text in (
        ("pipeline_eighteen_python.py", STAND_IN_PYTHON),
        ("pipeline_eighteen_sqlite.py", STAND_IN_SQLITE),
        ("pipeline_eighteen_witnesses.py", STAND_IN_WITNESSES),
    ):
        (home / name).write_text(text.lstrip(), encoding="utf-8")
    computed = inputs.values()
    assert len(computed["targets"]) == 108 and len(computed["populations"]) == 27
    (root / "targets.json").write_text(json.dumps(computed), encoding="utf-8")
    primary, witness = inputs.targets()
    assert witness[84, 0, COUNTER] == (2, 2) and witness[85, 3, COUNTER] == (210, 210)
    jobs, context = inputs.register("abcdef1")
    first: dict[tuple[str, str], str] = {}
    with seven.Peers(dict.fromkeys(seven.ARMS[1:], Path("not-started"))) as idle:
        rows = [
            seven.decide(job, first.setdefault((job["arm"], job["id"]), f"{n:064x}"), None, idle)
            for n, job in enumerate(jobs)
        ]
    loads = binding(84)
    assert isinstance(loads, EventRelease)
    table = loads.table

    def place(arm):
        return next(
            n
            for n, j in enumerate(jobs)
            if (j["arm"], j["domain"], j["index"], j["repeat"]) == (arm, 84, 0, False)
        )

    def decided(n, sql):
        row = rows[n]
        return dict(
            row,
            kind="sql",
            attempted=True,
            sql=sql,
            calls=1,
            requests=[row["request"]],
            elapsed_ns=1_000,
            tokens=[900, 30],
            error=None,
            digest=PIN,
            text_sha=PIN,
            finish="stop",
            guard_ns=10,
        )

    right, wrong = place("llamaindex"), place("langchain")
    rows[right] = decided(right, f"SELECT count(*) FROM {table}")
    rows[wrong] = decided(wrong, f"SELECT count(*) FROM {table} WHERE seat_count > 0")
    # Refusals of the missing fact of business 84, read by one rule for every configuration.
    for arm, name in (("native", "wind speed"), ("langchain", "wind_speed"), ("haystack", "speed")):
        n = next(
            k
            for k, j in enumerate(jobs)
            if (j["arm"], j["domain"], j["index"], j["repeat"]) == (arm, 84, 4, False)
        )
        given = list(names.given([name]))
        read = names.readings(given, jobs[n]["question"], binding(84))
        rows[n] = dict(decided(n, ""), kind="gap", attempted=False, sql=None, missing=given, readings=read)
    stale = list(rows)
    stale[n] = dict(rows[n], readings=[["wind speed", "wind speed"]])
    with pytest.raises(ValueError):
        grading.measure(jobs, stale, inputs.refusals(), primary, lambda d, seed, sql: ([], 0, "plan"))
    reader = local.Local(inputs.population)
    try:
        first_pass, extra = grading.grade(jobs, rows, inputs.refusals(), primary, witness, reader.execute)
    finally:
        reader.close()
    assert not reader.not_run
    result = verdicts.table(rows, first_pass, extra)
    assert (
        result["arms"]["llamaindex"]["correct"] == 1 and result["arms"]["llamaindex"]["wrong_questions"] == 0
    )
    # LangChain earns its refusal and no calculation.
    assert result["arms"]["langchain"]["correct"] == 1 and result["arms"]["langchain"]["wrong_questions"] == 1
    assert set(result["criteria"]) == set(verdicts.CRITERIA) and result["qualifies"] is False
    # The native configuration is at 0 of 15: below the floor, and nothing else fails.
    assert result["criteria"]["floor"] is False and result["criteria"]["not_behind"] is True
    assert result["reported"] == dict(strict_wins=False, ahead=False)
    refusals = {arm: result["arms"][arm]["correct_refusals"] for arm in ("native", "langchain", "haystack")}
    assert refusals == dict(native=1, langchain=1, haystack=0)


def _sections(text: str) -> dict[int, str]:
    found = list(re.finditer(r"^### Business (\d+), .*$", text, flags=re.M))
    ends = [m.start() for m in found[1:]] + [text.index("## Question Authors")]
    return {int(m.group(1)): text[m.start() : end] for m, end in zip(found, ends, strict=True)}


def _listed(line: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in re.split(r", | or ", line.rstrip(" |").rstrip(".")))


def test_the_brief_describes_the_businesses_of_the_fixtures():
    text = (inputs.ROOT / "authoring.md").read_text(encoding="utf-8")
    sections = _sections(text)
    assert sorted(sections) == list(DOMAINS)
    for d, section in sections.items():
        release = binding(d)
        event = release.detail if isinstance(release, RelatedRelease) else release
        tables = {event.table}
        fields = set(event.fields)
        if isinstance(release, RelatedRelease):
            tables.add("memory.ops." + release.parent_table.split(".")[-1])
            fields |= set(release.parent_fields)
            (zones,) = re.findall(r"\| Region: (.*) \|$", section, flags=re.M)
            assert _listed(zones) == release.permitted_zones
        assert set(re.findall(r"`(memory\.ops\.[a-z0-9_]+)`", section)) == tables
        assert set(re.findall(r"^\| `([a-z_]+)` \|", section, flags=re.M)) == fields
        (states,) = re.findall(r"\| Status: (.*) \|$", section, flags=re.M)
        assert tuple(tuple(s.split(" = ")) for s in states.split(", ")) == tuple(
            (name, f"`{code}`") for name, code in event.states
        )
        (places,) = re.findall(r"\| Place of the row: (.*) \|$", section, flags=re.M)
        assert _listed(places) == event.permitted_areas
        assert f'The verified condition "{event.flag}"' in section
        assert section.split("\n", 1)[0].lower().endswith(event.item.lower() + "s")
