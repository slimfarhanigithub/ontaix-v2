"""The speaker trial's scorer, script loading and mixing: pure functions, no network."""

from __future__ import annotations

import io
import wave
from array import array

import pytest

from evals.speakers.mixing import mix, speech_spans
from evals.speakers.reference_script import convert
from evals.speakers.scoring import (
    Segment,
    Word,
    align,
    best_mapping,
    normalise,
    score_segments,
    score_words,
)
from evals.speakers.speaker_script import SpeakerScript


def _words(text: str, speaker: str, turn: int) -> list[Word]:
    return [Word(w, speaker, turn) for w in normalise(text)]


def test_normalise_spells_numbers_and_drops_punctuation() -> None:
    assert normalise("Twelve-month churn: 25% of 1,200 orders!") == [
        "twelve", "month", "churn", "twenty", "five", "percent", "of",
        "one", "thousand", "two", "hundred", "orders",
    ]  # fmt: skip
    assert normalise("We’re fine") == ["we're", "fine"]


def test_align_counts_each_edit_once() -> None:
    result = align("a b c d e".split(), "a x c e f".split())
    assert (result.correct, result.substitutions, result.deletions, result.insertions) == (
        3,
        1,
        1,
        1,
    )
    assert result.word_error_rate == pytest.approx(3 / 5)


def test_best_mapping_is_one_to_one_and_maximal() -> None:
    counts = {("h1", "A"): 5, ("h1", "B"): 6, ("h2", "B"): 10, ("h2", "A"): 0}
    # Greedy would give h2->B and h1->A (15); h1->B, h2->A would be 6. The best is 15.
    assert best_mapping(counts) == {"h1": "A", "h2": "B"}


def test_wder_counts_words_given_to_the_wrong_speaker() -> None:
    reference = _words("hello there team", "A", 0) + _words("good morning all", "B", 1)
    hypothesis = [
        Word("hello", "1"),
        Word("there", "1"),
        Word("team", "2"),
        Word("good", "2"),
        Word("morning", "2"),
        Word("all", "2"),
    ]
    score = score_words(reference, hypothesis)
    assert score.mapping == {"1": "A", "2": "B"}
    assert score.wrong_speaker == 1
    assert score.wder == pytest.approx(1 / 6)
    assert score.turn_accuracy == 1.0
    assert score.alignment.word_error_rate == 0.0
    assert (score.by_speaker["A"].words, score.by_speaker["A"].wrong) == (3, 1)
    assert score.by_speaker["A"].given_to == "A"
    assert score.by_speaker["B"].wder == 0.0


def test_per_speaker_tally_shows_a_merged_speaker() -> None:
    reference = (
        _words("alpha beta gamma", "A", 0)
        + _words("delta epsilon", "B", 1)
        + _words("zeta eta theta iota", "A", 2)
    )
    hypothesis = [Word(w.text, "1") for w in reference]
    score = score_words(reference, hypothesis)
    assert score.mapping == {"1": "A"}
    assert score.by_speaker["B"].given_to == "A"
    assert (score.by_speaker["B"].turns, score.by_speaker["B"].turns_right) == (1, 0)
    assert score.by_speaker["B"].wder == 1.0


def test_wder_counts_an_extra_detected_speaker_as_wrong() -> None:
    reference = _words("one two three four", "A", 0)
    hypothesis = [Word("one", "1"), Word("two", "1"), Word("three", "2"), Word("four", "2")]
    score = score_words(reference, hypothesis)
    assert score.wder == pytest.approx(0.5)


def test_der_splits_miss_false_alarm_and_confusion() -> None:
    reference = [Segment("A", 0.0, 2.0), Segment("B", 2.0, 4.0)]
    hypothesis = [Segment("x", 0.0, 1.0), Segment("y", 1.0, 4.0), Segment("y", 4.0, 5.0)]
    score = score_segments(reference, hypothesis)
    assert score.mapping == {"y": "B", "x": "A"}
    assert score.reference_seconds == pytest.approx(4.0)
    assert score.missed_seconds == pytest.approx(0.0)
    assert score.false_alarm_seconds == pytest.approx(1.0)
    assert score.confusion_seconds == pytest.approx(1.0)
    assert score.der == pytest.approx(0.5)


def test_der_scores_overlap_for_both_speakers() -> None:
    reference = [Segment("A", 0.0, 2.0), Segment("B", 1.0, 3.0)]
    hypothesis = [Segment("x", 0.0, 1.5), Segment("y", 1.5, 3.0)]
    score = score_segments(reference, hypothesis)
    # One second of two-speaker overlap where only one speaker is found at a time: 1 s missed,
    # and the speaker found is always one of the two, so no confusion.
    assert score.reference_seconds == pytest.approx(4.0)
    assert score.missed_seconds == pytest.approx(1.0)
    assert score.confusion_seconds == pytest.approx(0.0)


def test_der_collar_leaves_boundaries_out() -> None:
    reference = [Segment("A", 0.0, 2.0)]
    hypothesis = [Segment("x", 0.2, 2.0)]
    assert score_segments(reference, hypothesis).der == pytest.approx(0.1)
    assert score_segments(reference, hypothesis, collar=0.25).der == pytest.approx(0.0)


def test_script_rejects_an_unknown_speaker_and_duplicate_voices() -> None:
    base = {
        "id": "s",
        "locale": "en-GB",
        "speakers": [
            {"id": "A", "voice": "en-GB-RyanNeural"},
            {"id": "B", "voice": "en-GB-SoniaNeural"},
        ],
        "turns": [{"speaker": "A", "text": "hi"}, {"speaker": "C", "text": "hello"}],
    }
    with pytest.raises(ValueError, match="unknown speaker"):
        SpeakerScript.model_validate(base)
    base["turns"] = [{"speaker": "A", "text": "hi"}]
    base["speakers"][1]["voice"] = "en-GB-RyanNeural"  # type: ignore[index]
    with pytest.raises(ValueError, match="same voice"):
        SpeakerScript.model_validate(base)


def _clip(samples: list[int]) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(array("h", samples).tobytes())
    return buffer.getvalue()


def test_speech_spans_split_on_long_silence_only() -> None:
    tone = [3000, -3000] * 800  # 0.1 s
    silence_short = [0] * 1600  # 0.1 s
    silence_long = [0] * 8000  # 0.5 s
    samples = array("h", [0] * 800 + tone + silence_short + tone + silence_long + tone)
    spans = speech_spans(samples, 16000)
    assert len(spans) == 2
    assert spans[0][0] == pytest.approx(0.05, abs=0.011)
    assert spans[0][1] == pytest.approx(0.35, abs=0.011)


def test_mix_places_turns_with_gaps_and_overlap() -> None:
    tone = [3000, -3000] * 8000  # 1 s each
    clips = [_clip(tone), _clip(tone), _clip(tone)]
    result = mix(clips, ["A", "B", "A"], gaps_ms=[500, 500], overlaps_ms=[0, 400])
    assert [round(t.start, 2) for t in result.turns] == [0.0, 1.5, 2.1]
    assert len(result.samples) == round(3.1 * 16000)
    assert max(result.samples) <= 32767


def test_reference_script_converts_with_a_voice_map() -> None:
    source = {
        "speakers": [
            {"id": "A", "role": "Lead", "voice": {"gender": "female", "accent": "Irish English"}},
            {"id": "B", "role": "Clerk", "voice": {"gender": "male"}},
        ],
        "files": [
            {
                "file": "f1",
                "language": "en",
                "utterances": [
                    {"n": 2, "speaker": "B", "text": "Second."},
                    {"n": 1, "speaker": "A", "text": "First."},
                ],
            }
        ],
    }
    script = convert(source, "f1", {"A": "en-IE-EmilyNeural", "B": "en-GB-RyanNeural"}, "x")
    assert script.id == "f1-synthetic-x"
    assert [t.text for t in script.turns] == ["First.", "Second."]
    assert script.speaker("A").role == "Lead (female, Irish English)"
    with pytest.raises(ValueError, match="no voice"):
        convert(source, "f1", {"A": "en-IE-EmilyNeural"}, "x")
