"""The modules of the earlier studies run on the businesses of the fifteenth, which leaves them untouched."""

import importlib
import sys
from pathlib import Path

import pytest

from trial import (
    paired_screen,
    pipeline_eight_bound,
    pipeline_eight_fixtures,
    pipeline_eight_score,
    pipeline_eighteen_bound,
    pipeline_eighteen_fixtures,
    pipeline_eleven_bound,
    pipeline_eleven_fixtures,
    pipeline_fifteen_bound,
    pipeline_fifteen_fixtures,
    pipeline_fourteen_bound,
    pipeline_fourteen_fixtures,
    pipeline_nine_bound,
    pipeline_nine_fixtures,
    pipeline_nineteen_bound,
    pipeline_nineteen_fixtures,
    pipeline_seven,
    pipeline_seven_audit,
    pipeline_seven_score,
    pipeline_seventeen_bound,
    pipeline_seventeen_fixtures,
    pipeline_sixteen_bound,
    pipeline_sixteen_fixtures,
    pipeline_ten_bound,
    pipeline_ten_fixtures,
    pipeline_thirteen_bound,
    pipeline_thirteen_fixtures,
    pipeline_twelve_bound,
    pipeline_twelve_fixtures,
    portable_fixtures,
    portable_replay,
    portable_requests,
)
from trial import pipeline_nine_names as names

QUESTION = "What was the average engine size of the Let stall lettings?"


def _job(arm, domain=87):
    return dict(arm=arm, domain=domain, index=4, repeat=False, question=QUESTION, id="87-4", skip=None)


def test_every_copy_reads_the_businesses_of_the_fifteenth_study():
    for name in pipeline_nineteen_bound.BOUND:
        copy = pipeline_nineteen_bound.module(name)
        assert copy is pipeline_nineteen_bound.module(name)
        assert Path(copy.__file__ or "").name == name + ".py"
        assert sys.modules[copy.__name__] is copy and copy is not importlib.import_module("trial." + name)
    seven = pipeline_nineteen_bound.module("pipeline_seven")
    assert seven.binding is pipeline_nineteen_fixtures.binding
    assert seven.portable_requests is pipeline_nineteen_bound.module("portable_requests")
    for name in ("portable_requests", "paired_screen", "portable_replay", "pipeline_seven_audit"):
        assert pipeline_nineteen_bound.module(name).DOMAINS == (87, 88, 89)
    score = pipeline_nineteen_bound.module("pipeline_seven_score")
    assert score.binding is pipeline_nineteen_fixtures.binding
    assert pipeline_nineteen_bound.module("pipeline_seven_audit").score is score
    criteria = pipeline_nineteen_bound.module("pipeline_eight_score")
    # The criteria of the fourteenth study read the grading of this one.
    assert criteria.pipeline_eight_bound is pipeline_nineteen_bound
    assert criteria._SCORE is score and criteria._SCREEN is pipeline_nineteen_bound.module("paired_screen")
    assert seven.admission is pipeline_seven.admission and seven.hosted is pipeline_seven.hosted


def test_the_modules_of_the_earlier_studies_keep_their_businesses():
    for name in pipeline_nineteen_bound.BOUND:
        pipeline_nineteen_bound.module(name)
    assert pipeline_seven.binding is portable_fixtures.binding
    assert pipeline_seven.portable_requests is portable_requests
    assert pipeline_seven_score.binding is portable_fixtures.binding
    for module in (portable_requests, paired_screen, portable_replay, pipeline_seven_audit):
        assert module.DOMAINS == (51, 52, 53)
    assert pipeline_eight_bound.module("pipeline_seven").binding is pipeline_eight_fixtures.binding
    assert pipeline_eight_bound.module("paired_screen").DOMAINS == (54, 55, 56)
    assert pipeline_nine_bound.module("pipeline_seven").binding is pipeline_nine_fixtures.binding
    assert pipeline_nine_bound.module("paired_screen").DOMAINS == (57, 58, 59)
    assert pipeline_ten_bound.module("pipeline_seven").binding is pipeline_ten_fixtures.binding
    assert pipeline_ten_bound.module("paired_screen").DOMAINS == (60, 61, 62)
    assert pipeline_eleven_bound.module("pipeline_seven").binding is pipeline_eleven_fixtures.binding
    assert pipeline_eleven_bound.module("paired_screen").DOMAINS == (63, 64, 65)
    assert pipeline_twelve_bound.module("pipeline_seven").binding is pipeline_twelve_fixtures.binding
    assert pipeline_twelve_bound.module("paired_screen").DOMAINS == (66, 67, 68)
    assert pipeline_thirteen_bound.module("pipeline_seven").binding is pipeline_thirteen_fixtures.binding
    assert pipeline_thirteen_bound.module("paired_screen").DOMAINS == (69, 70, 71)
    assert pipeline_fourteen_bound.module("pipeline_seven").binding is pipeline_fourteen_fixtures.binding
    assert pipeline_fourteen_bound.module("paired_screen").DOMAINS == (72, 73, 74)
    assert pipeline_fifteen_bound.module("pipeline_seven").binding is pipeline_fifteen_fixtures.binding
    assert pipeline_fifteen_bound.module("paired_screen").DOMAINS == (75, 76, 77)
    assert pipeline_sixteen_bound.module("pipeline_seven").binding is pipeline_sixteen_fixtures.binding
    assert pipeline_sixteen_bound.module("paired_screen").DOMAINS == (78, 79, 80)
    assert pipeline_seventeen_bound.module("pipeline_seven").binding is pipeline_seventeen_fixtures.binding
    assert pipeline_seventeen_bound.module("paired_screen").DOMAINS == (81, 82, 83)
    assert pipeline_eighteen_bound.module("pipeline_seven").binding is pipeline_eighteen_fixtures.binding
    assert pipeline_eighteen_bound.module("paired_screen").DOMAINS == (84, 85, 86)
    assert pipeline_eight_score._SCREEN is pipeline_eight_bound.module("paired_screen")
    # The copies of the fourteenth study keep the naming rule of the earlier studies for every arm.
    assert (
        pipeline_eight_bound.module("pipeline_seven").named.__module__
        == "trial.pipeline_eight_bound.pipeline_seven"
    )


DRYING = "How long did the cooling of the Let lettings at Cornhill take?"
BRAND = "Which burner brand did the Let stall lettings at Cornhill use most?"


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex", "haystack", "pydantic_ai"])
def test_every_configuration_gives_its_names_to_one_rule(arm):
    seven = pipeline_nineteen_bound.module("pipeline_seven")
    assert seven.named is pipeline_nineteen_bound._named
    assert seven.named(_job(arm), ["average_crew_size", " crew  size "]) == ("average crew size", "crew size")


def test_a_name_is_credited_through_the_fact_it_names_only():
    release = pipeline_nineteen_fixtures.binding(87)
    read = names.readings(["cooling time"], DRYING, release)
    assert read == [["cooling time", "cooling"]]
    assert names.credited(read, ["cooling time"])


def test_a_name_is_credited_through_the_words_of_the_question_only():
    release = pipeline_nineteen_fixtures.binding(87)
    read = names.readings(["the average burner brand of the lettings"], BRAND, release)
    assert read == [["average burner brand", "burner brand"]]
    assert names.credited(read, ["burner brand"])


def test_a_name_with_no_reading_on_the_list_is_not_credited():
    release = pipeline_nineteen_fixtures.binding(87)
    read = names.readings(["cooling duration"], DRYING, release)
    assert read == [["cooling duration", "cooling"]]
    assert not names.credited(read, ["cooling time"])
    # Every name of a refusal needs a reading on the list.
    both = names.readings(["cooling time", "cooling duration"], DRYING, release)
    assert not names.credited(both, ["cooling time"]) and not names.credited([], ["cooling time"])


def test_the_readings_are_the_same_function_for_the_native_route_and_a_framework(tmp_path):
    seven = pipeline_nineteen_bound.module("pipeline_seven")
    rows = []
    with seven.Peers(dict.fromkeys(seven.ARMS[1:], Path("not-started"))) as idle:
        for arm in ("native", "langchain"):
            job = dict(_job(arm), question=DRYING)
            rows.append(seven.decide(job, "a" * 64, None, idle))
    assert seven.decide.__qualname__ == "_decide.<locals>.decided"
    assert all(row["readings"] == [] and row["error"] == "not_sent" for row in rows)
    score = pipeline_nineteen_bound.module("pipeline_seven_score")
    assert score.measure.__qualname__ == "_measure.<locals>.measured"
    # The copies of the earlier studies keep their rule.
    assert "readings" not in pipeline_eight_bound.module("pipeline_seven").decide.__code__.co_names


def test_a_lazy_import_inside_a_copy_reaches_the_copy():
    seven = pipeline_nineteen_bound.module("pipeline_seven")
    with pytest.raises(ValueError):
        seven.confirm_all([], [])
    assert "verify_records" not in seven.__dict__


def test_only_named_modules_are_bound():
    for name in (
        "pipeline_seven_inputs",
        "portable_fixtures",
        "pipeline_eight_bound",
        "pipeline_nineteen_inputs",
    ):
        with pytest.raises(ValueError):
            pipeline_nineteen_bound.module(name)
