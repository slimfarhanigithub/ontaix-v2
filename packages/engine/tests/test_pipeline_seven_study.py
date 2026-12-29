"""The inputs of the hosted comparison before its authors deliver: what is fixed and what is
refused, and the registration of a small bank written here in a temporary folder."""

import json
from pathlib import Path

import pytest

from trial import pipeline_seven_inputs as inputs
from trial import pipeline_seven_population, pipeline_seven_rehearsal, pipeline_six_inputs
from trial.portable_truth import COUNTER


@pytest.fixture(scope="module")
def known():
    """Every question of the earlier studies, verified once for the tests of this file."""
    return frozenset(inputs.history())


@pytest.fixture
def verified(known, monkeypatch):
    """The verified history, served without verifying the earlier studies again."""
    monkeypatch.setattr(inputs, "history", lambda: set(known))


def test_the_history_holds_every_question_of_both_multistage_banks(known):
    second = {job["question"] for job in pipeline_six_inputs.registered()[0]}
    assert len(second) == 15 and second <= known
    assert pipeline_six_inputs.history() < known


def test_a_reference_or_a_witness_that_no_author_delivered_stops_the_study(tmp_path, monkeypatch):
    monkeypatch.setattr(inputs, "HOME", tmp_path)
    for name in inputs.AUTHORED:
        with pytest.raises(ValueError, match="Missing authored module " + name):
            inputs.authored(name)
    with pytest.raises(ValueError):
        inputs.authored("trial.pipeline_six_python")


def test_the_primary_populations_are_those_of_the_generator_of_this_study():
    for d in (51, 52, 53):
        assert inputs.population(d, 3) == pipeline_seven_population.population(d, 3)
        assert inputs.population(d, 3)[0] != pipeline_six_inputs.population(d, 3)[0]
    assert COUNTER not in range(8)


def test_every_module_of_the_study_is_a_file_of_this_checkout():
    folder = Path(inputs.__file__).parent
    for name in inputs.STUDY:
        assert (folder / (name + ".py")).is_file()
    assert inputs.PATH == "trial.span_draft_path" and (folder / "span_draft_path.py").is_file()


def test_a_candidate_is_named_by_a_commit(verified):
    for name in ("", "HEAD", "674BC0A", "674bc0", "674bc0a;x"):
        with pytest.raises(ValueError):
            inputs.register(name)


def test_the_rehearsal_runs_on_the_spent_bank_and_no_other():
    jobs = pipeline_seven_rehearsal.jobs()
    assert jobs == pipeline_six_inputs.registered()[0] and len(jobs) == 90


GAPS = {"51": ["dye bath temperature"], "52": ["machine"], "53": ["duration"]}
DETAIL = (1, 1, "2024-02-29", "S", 1, 100, None, "Amber", False)


def _bank():
    """Fifteen questions that no earlier study asked."""
    return [
        dict(
            domain=d, index=i, question=f"For the temporary bank of business {d}, what is figure number {i}?"
        )
        for d in (51, 52, 53)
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
    assert len(jobs) == 90 and {j["arm"] for j in jobs} == set(pipeline_seven_rehearsal.seven.ARMS)
    assert [j["question"] for j in jobs[:75:5]] == [q["question"] for q in _bank()]
    assert sum(j["repeat"] for j in jobs) == 15 and all(j["index"] == 2 for j in jobs if j["repeat"])
    raw = (root / "questions.json").read_text(encoding="utf-8")
    assert context["candidate"] == "abcdef1" and context["questions"] == inputs._sha(raw)
    assert inputs.register("abcdef1") == (jobs, context)
    # The registration is read back only when the saved requests are the ones it gives.
    order = ["a" * 64] * 90
    (root / "requests.json").write_text(json.dumps(dict(context, order=order)), encoding="utf-8")
    assert inputs.registered() == (jobs, dict(jobs=context["jobs"], order=order))
    (root / "questions.json").write_text(
        raw.replace("figure number 3", "figure number three"), encoding="utf-8"
    )
    with pytest.raises(ValueError):
        inputs.registered()


def test_a_bank_that_cannot_be_registered_says_which_question_and_why(tmp_path, monkeypatch, verified):
    asked = pipeline_six_inputs.registered()[0][0]["question"]
    cases = {
        "question 51/0 is a question of an earlier study": lambda b: b[0].update(question=asked),
        "question 52/1 is a question of an earlier study": lambda b: b[6].update(
            question="  ".join(asked.upper().split())
        ),
        "question 51/1 repeats question 51/0": lambda b: b[1].update(question=b[0]["question"]),
        "question 53/4 is not a text": lambda b: b[14].update(question=" "),
        "question 52/0 is longer than 1500 characters": lambda b: b[5].update(question="How many? " * 200),
        "missing [(53, 4)], not expected [(53, 3)]": lambda b: b[14].update(index=3),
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


def test_the_spent_bank_was_eligible_before_it_was_asked_and_is_not_now(known):
    spent = json.loads((pipeline_six_inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    assert inputs.ineligible(spent, pipeline_six_inputs.history()) == []
    found = inputs.ineligible(spent, set(known))
    assert len(found) == 15 and all("earlier study" in line for line in found)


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


def test_the_manifest_pins_the_study_folder_the_authors_and_the_native_route(tmp_path, monkeypatch):
    root, home = _study(tmp_path, monkeypatch)
    _documents(root, home)
    assert inputs.absent() == []
    manifest = inputs.manifest()
    pins = manifest["inputs"]
    assert manifest["candidate"] == "abcdef1"
    for name in inputs.DOCUMENTS:
        text = (root / name).read_text(encoding="utf-8")
        assert pins["docs/trials/T-001/pipeline-seven/" + name] == inputs._sha(text)
    for module in inputs.AUTHORED:
        file = module.split(".")[-1] + ".py"
        assert pins["packages/engine/trial/" + file] == inputs._sha((home / file).read_text(encoding="utf-8"))
    for name in (*inputs.STUDY, "span_draft_path", "span_draft_admission", "span_draft_name"):
        assert "packages/engine/trial/" + name + ".py" in pins
    assert all(len(value) == 64 for value in pins.values()) and not any(str(tmp_path) in key for key in pins)
    # The pin of the study module does not depend on the manifest digest written into it.
    study = Path(inputs.__file__).with_name("pipeline_seven_study.py").read_text(encoding="utf-8")
    zeroed = study.replace('MANIFEST = "' + "0" * 64 + '"', 'MANIFEST = "' + "0" * 64 + '"')
    assert pins["packages/engine/trial/pipeline_seven_study.py"] == inputs._sha(zeroed)
    assert inputs.manifest() == manifest
    (root / "gaps.json").write_text(json.dumps(dict(GAPS, **{"51": ["dye"]})), encoding="utf-8")
    assert inputs.manifest() != manifest


@pytest.mark.parametrize(
    "gone",
    ["registration.md", "questions.json", "sources.json", "runtime.json", "pipeline_seven_witnesses.py"],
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
    # What a registration step is about to write is not asked of it.
    assert inputs.absent((gone,)) == ([] if folder == root else inputs.absent())


def _witnesses(home, parents, details):
    text = f"def population(domain):\n    return ({parents!r}, {details!r})\n"
    (home / "pipeline_seven_witnesses.py").write_text(text, encoding="utf-8")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({2: "2024-02-30"}, "Witness of business 51, detail row 1: the day is not an ISO date"),
        ({2: "29/02/2024"}, "the day is not an ISO date"),
        ({2: "2024-2-29"}, "the day is not an ISO date"),
        ({2: 20240229}, "the day is not an ISO date"),
        ({5: 2**63}, "Witness of business 51, detail row 1: an integer is not a whole number of 64 bits"),
        ({4: -(2**63) - 1}, "an integer is not a whole number of 64 bits"),
        ({4: 1.0}, "an integer is not a whole number of 64 bits"),
        ({1: True}, "an integer is not a whole number of 64 bits"),
    ],
)
def test_a_witness_row_with_a_day_or_an_integer_out_of_form_is_named(tmp_path, monkeypatch, change, message):
    _, home = _study(tmp_path, monkeypatch)
    row = tuple(change.get(n, value) for n, value in enumerate(DETAIL))
    _witnesses(home, [], [row])
    with pytest.raises(ValueError, match=message):
        inputs.population(51, COUNTER)


def test_a_parent_row_of_a_witness_is_checked_the_same_way(tmp_path, monkeypatch):
    _, home = _study(tmp_path, monkeypatch)
    _witnesses(home, [(7, "2024-13-01", 100, "Basin")], [DETAIL])
    with pytest.raises(ValueError, match="Witness of business 52, parent row 7: the day is not an ISO date"):
        inputs.population(52, COUNTER)
    _witnesses(home, [(7, "2024-12-01", 2**64, "Basin")], [DETAIL])
    with pytest.raises(ValueError, match="parent row 7: an integer is not a whole number of 64 bits"):
        inputs.population(52, COUNTER)


def test_the_extreme_values_of_64_bits_and_a_leap_day_pass_the_form_checks(tmp_path, monkeypatch):
    _, home = _study(tmp_path, monkeypatch)
    row = (2**63 - 1, -(2**63), "2024-02-29", "S", 0, -1, None, "Amber", False)
    _witnesses(home, [], [row])
    # The row passes the form checks and is refused later, by a rule of the release, without a name.
    with pytest.raises(ValueError) as stop:
        inputs.population(51, COUNTER)
    assert "Witness of business" not in str(stop.value)


def test_an_authored_module_is_read_from_the_folder_of_the_authors_and_again_when_it_changes(
    tmp_path, monkeypatch
):
    _, home = _study(tmp_path, monkeypatch)
    file = home / "pipeline_seven_python.py"
    file.write_text("def answer(domain, index, visible):\n    return 1\n", encoding="utf-8")
    first = inputs.authored(inputs.PYTHON)
    assert first.answer(51, 0, ()) == 1 and inputs.authored(inputs.PYTHON) is first
    file.write_text("def answer(domain, index, visible):\n    return 2\n", encoding="utf-8")
    assert inputs.authored(inputs.PYTHON).answer(51, 0, ()) == 2
    for reaching in ("import os\n", "from trial import pipeline_seven\n", "open('x')\n"):
        file.write_text(reaching + "def answer(domain, index, visible):\n    return 3\n", encoding="utf-8")
        with pytest.raises(ValueError):
            inputs.authored(inputs.PYTHON)
