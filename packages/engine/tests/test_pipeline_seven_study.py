"""The inputs of the hosted comparison before its authors deliver: what is fixed and what is refused."""

from pathlib import Path

import pytest

from trial import pipeline_seven_inputs as inputs
from trial import pipeline_seven_population, pipeline_seven_rehearsal, pipeline_six_inputs
from trial.portable_truth import COUNTER


def test_the_history_holds_every_question_of_both_multistage_banks():
    known = inputs.history()
    second = {job["question"] for job in pipeline_six_inputs.registered()[0]}
    assert len(second) == 15 and second <= known
    assert pipeline_six_inputs.history() < known


def test_a_reference_or_a_witness_that_no_author_delivered_stops_the_study():
    folder = Path(inputs.__file__).parent
    for name in inputs.AUTHORED:
        if not (folder / (name.split(".")[-1] + ".py")).exists():
            with pytest.raises(ValueError, match="Missing authored module"):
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


def test_a_candidate_is_named_by_a_commit():
    for name in ("", "HEAD", "674BC0A", "674bc0", "674bc0a;x"):
        with pytest.raises(ValueError):
            inputs.register(name)


def test_the_rehearsal_runs_on_the_spent_bank_and_no_other():
    jobs = pipeline_seven_rehearsal.jobs()
    assert jobs == pipeline_six_inputs.registered()[0] and len(jobs) == 90
