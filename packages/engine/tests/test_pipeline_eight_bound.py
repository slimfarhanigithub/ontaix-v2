"""The modules of the third study run on the businesses of the fourth, and the third study is untouched."""

import importlib
import sys
from pathlib import Path

import pytest

from trial import (
    paired_screen,
    pipeline_eight_bound,
    pipeline_eight_fixtures,
    pipeline_seven,
    pipeline_seven_audit,
    pipeline_seven_replay,
    pipeline_seven_score,
    portable_fixtures,
    portable_replay,
    portable_requests,
)


def test_every_copy_reads_the_businesses_of_the_fourth_study():
    for name in pipeline_eight_bound.BOUND:
        copy = pipeline_eight_bound.module(name)
        assert copy is pipeline_eight_bound.module(name)
        assert Path(copy.__file__ or "").name == name + ".py"
        assert sys.modules[copy.__name__] is copy and copy is not importlib.import_module("trial." + name)
    seven = pipeline_eight_bound.module("pipeline_seven")
    assert seven.binding is pipeline_eight_fixtures.binding
    assert seven.portable_requests is pipeline_eight_bound.module("portable_requests")
    for name in ("portable_requests", "paired_screen", "portable_replay", "pipeline_seven_audit"):
        assert pipeline_eight_bound.module(name).DOMAINS == (54, 55, 56)
    assert pipeline_eight_bound.module("pipeline_seven_score").binding is pipeline_eight_fixtures.binding
    score = pipeline_eight_bound.module("pipeline_seven_score")
    assert pipeline_eight_bound.module("pipeline_seven_audit").score is score
    assert score.order is pipeline_eight_bound.module("portable_replay").order
    assert score.evaluate is pipeline_eight_bound.module("paired_screen").evaluate
    # Shared code that names no business is the module the rest of the process uses.
    assert seven.admission is pipeline_seven.admission and seven.hosted is pipeline_seven.hosted


def test_the_modules_of_the_third_study_keep_their_businesses():
    for name in pipeline_eight_bound.BOUND:
        pipeline_eight_bound.module(name)
    assert pipeline_seven.binding is portable_fixtures.binding
    assert pipeline_seven.portable_requests is portable_requests
    assert pipeline_seven_score.binding is portable_fixtures.binding
    for module in (portable_requests, paired_screen, portable_replay, pipeline_seven_audit):
        assert module.DOMAINS == (51, 52, 53)
    assert pipeline_seven_audit.score is pipeline_seven_score


def test_a_lazy_import_inside_a_copy_reaches_the_copy():
    seven = pipeline_eight_bound.module("pipeline_seven")
    # `confirm_all` imports the grading when it is called; the copy grades the fourth study.
    with pytest.raises(ValueError):
        seven.confirm_all([], [])
    assert "verify_records" not in seven.__dict__


def test_only_named_modules_are_bound():
    with pytest.raises(ValueError):
        pipeline_eight_bound.module("pipeline_seven_inputs")
    with pytest.raises(ValueError):
        pipeline_eight_bound.module("portable_fixtures")


def test_the_archive_of_the_third_study_still_verifies_beside_the_copies():
    for name in pipeline_eight_bound.BOUND:
        pipeline_eight_bound.module(name)
    primary, stress = pipeline_seven_replay.audit()
    verdict = paired_screen.evaluate(primary, stress)
    assert {arm: v["correct"] for arm, v in verdict["arms"].items()} == dict(
        native=14, langchain=12, llamaindex=14, haystack=14, pydantic_ai=14
    )
    assert verdict["qualifies"] is False and verdict["criteria"]["strict_wins"] is False
    assert primary["events"] + stress["events"] == 2359
