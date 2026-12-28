"""The modules of the earlier studies run on the businesses of the fifth, which leaves them untouched."""

import importlib
import sys
from pathlib import Path

import pytest

from trial import (
    paired_screen,
    pipeline_eight_bound,
    pipeline_eight_fixtures,
    pipeline_eight_score,
    pipeline_nine_bound,
    pipeline_nine_fixtures,
    pipeline_seven,
    pipeline_seven_audit,
    pipeline_seven_score,
    portable_fixtures,
    portable_replay,
    portable_requests,
    span_draft_name,
)

QUESTION = "What was the average crew size of the Washed laundry loads?"


def _job(arm, domain=57):
    return dict(arm=arm, domain=domain, index=4, repeat=False, question=QUESTION, id="57-4", skip=None)


def test_every_copy_reads_the_businesses_of_the_fifth_study():
    for name in pipeline_nine_bound.BOUND:
        copy = pipeline_nine_bound.module(name)
        assert copy is pipeline_nine_bound.module(name)
        assert Path(copy.__file__ or "").name == name + ".py"
        assert sys.modules[copy.__name__] is copy and copy is not importlib.import_module("trial." + name)
    seven = pipeline_nine_bound.module("pipeline_seven")
    assert seven.binding is pipeline_nine_fixtures.binding
    assert seven.portable_requests is pipeline_nine_bound.module("portable_requests")
    for name in ("portable_requests", "paired_screen", "portable_replay", "pipeline_seven_audit"):
        assert pipeline_nine_bound.module(name).DOMAINS == (57, 58, 59)
    score = pipeline_nine_bound.module("pipeline_seven_score")
    assert score.binding is pipeline_nine_fixtures.binding
    assert pipeline_nine_bound.module("pipeline_seven_audit").score is score
    criteria = pipeline_nine_bound.module("pipeline_eight_score")
    # The criteria of the fourth study read the grading of this one.
    assert criteria.pipeline_eight_bound is pipeline_nine_bound
    assert criteria._SCORE is score and criteria._SCREEN is pipeline_nine_bound.module("paired_screen")
    assert seven.admission is pipeline_seven.admission and seven.hosted is pipeline_seven.hosted


def test_the_modules_of_the_earlier_studies_keep_their_businesses():
    for name in pipeline_nine_bound.BOUND:
        pipeline_nine_bound.module(name)
    assert pipeline_seven.binding is portable_fixtures.binding
    assert pipeline_seven.portable_requests is portable_requests
    assert pipeline_seven_score.binding is portable_fixtures.binding
    for module in (portable_requests, paired_screen, portable_replay, pipeline_seven_audit):
        assert module.DOMAINS == (51, 52, 53)
    assert pipeline_eight_bound.module("pipeline_seven").binding is pipeline_eight_fixtures.binding
    assert pipeline_eight_bound.module("paired_screen").DOMAINS == (54, 55, 56)
    assert pipeline_eight_score._SCREEN is pipeline_eight_bound.module("paired_screen")
    # The copies of the fourth study keep the naming rule of the earlier studies for every arm.
    assert (
        pipeline_eight_bound.module("pipeline_seven").named.__module__
        == "trial.pipeline_eight_bound.pipeline_seven"
    )


def test_a_native_name_is_kept_as_the_route_gives_it():
    seven = pipeline_nine_bound.module("pipeline_seven")
    assert seven.named(_job("native"), ["crew sizes of a load"]) == ("crew sizes of a load",)
    assert seven.named(_job("native"), ("crew size",)) == ("crew size",)


@pytest.mark.parametrize("arm", ["langchain", "llamaindex", "haystack", "pydantic_ai"])
def test_a_framework_name_is_read_by_the_rule_of_the_earlier_studies(arm):
    seven = pipeline_nine_bound.module("pipeline_seven")
    release = pipeline_nine_fixtures.binding(57)
    for name in ("average_crew_size", "crew size", "operator count"):
        plain = " ".join(name.replace("_", " ").split())
        expected = span_draft_name.phrase(plain, QUESTION, release) or name
        assert seven.named(_job(arm), [name]) == (expected,)
    assert seven.named(_job(arm), ["average_crew_size"]) != ("average_crew_size",)


def test_a_lazy_import_inside_a_copy_reaches_the_copy():
    seven = pipeline_nine_bound.module("pipeline_seven")
    with pytest.raises(ValueError):
        seven.confirm_all([], [])
    assert "verify_records" not in seven.__dict__


def test_only_named_modules_are_bound():
    for name in (
        "pipeline_seven_inputs",
        "portable_fixtures",
        "pipeline_eight_bound",
        "pipeline_eight_inputs",
    ):
        with pytest.raises(ValueError):
            pipeline_nine_bound.module(name)
