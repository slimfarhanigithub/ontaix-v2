"""Speaker separation scores: pure functions over a reference script and a diarized transcript.

Three measures, all computed after one optimal one-to-one mapping of detected speakers to
reference speakers (a detected speaker left unmapped counts as wrong everywhere):

- Word diarization error rate (WDER): of the reference words the recogniser found (correct or
  substituted in the word alignment), the share attributed to the wrong speaker. It is the
  measure the product feels: each sentence of a transcript keeps the speaker it is attributed
  to, and that speaker is the evidence of every statement drawn from it.
- Diarization error rate (DER), NIST style, on 10 ms frames: (missed speech + false alarm +
  speaker confusion) / reference speech time, with an optional collar around every reference
  boundary that is left out of the count.
- Turn accuracy: the share of reference turns whose words mostly go to the right speaker.

Word error rate comes from the same alignment. The alignment anchors on the longest common runs
of words (difflib) and computes an exact edit distance only between anchors, so long
recordings align in seconds; the edit count can only be equal to or above the true minimum.
"""

from __future__ import annotations

import difflib
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

FRAME_SECONDS = 0.01

_ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
_TOKEN = re.compile(r"[a-z0-9']+")


@dataclass(frozen=True)
class Word:
    """One normalised word and the speaker it belongs to (reference) or was given (hypothesis)."""

    text: str
    speaker: str
    turn: int = -1


@dataclass(frozen=True)
class Segment:
    """A span of speech, in seconds, by one speaker."""

    speaker: str
    start: float
    end: float


@dataclass(frozen=True)
class Alignment:
    """Word alignment: pairs of (reference index, hypothesis index) for correct and substituted
    words, and the edit counts."""

    pairs: list[tuple[int, int]]
    correct: int
    substitutions: int
    deletions: int
    insertions: int

    @property
    def word_error_rate(self) -> float:
        ref = self.correct + self.substitutions + self.deletions
        return (self.substitutions + self.deletions + self.insertions) / ref if ref else 0.0


@dataclass(frozen=True)
class SpeakerTally:
    """One reference speaker's words and turns, and the reference speaker its words were most
    often given to after mapping ("" when to an unmapped detected speaker)."""

    words: int
    wrong: int
    turns: int
    turns_right: int
    given_to: str

    @property
    def wder(self) -> float:
        return self.wrong / self.words if self.words else 0.0


@dataclass(frozen=True)
class WordScore:
    alignment: Alignment
    mapping: dict[str, str]
    wrong_speaker: int
    attributed: int
    turns: int
    turns_right: int
    by_speaker: dict[str, SpeakerTally]

    @property
    def wder(self) -> float:
        return self.wrong_speaker / self.attributed if self.attributed else 0.0

    @property
    def turn_accuracy(self) -> float:
        return self.turns_right / self.turns if self.turns else 0.0


@dataclass(frozen=True)
class DiarizationScore:
    reference_seconds: float
    missed_seconds: float
    false_alarm_seconds: float
    confusion_seconds: float
    mapping: dict[str, str]

    @property
    def der(self) -> float:
        if not self.reference_seconds:
            return 0.0
        errors = self.missed_seconds + self.false_alarm_seconds + self.confusion_seconds
        return errors / self.reference_seconds


def normalise(text: str) -> list[str]:
    """Lower case, digits spelt out, punctuation dropped, hyphens split; apostrophes kept."""
    text = text.lower().replace("%", " percent ").replace("&", " and ")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    text = re.sub(r"[-‐-―/]", " ", text)
    text = text.replace("’", "'")
    words: list[str] = []
    for token in _TOKEN.findall(text):
        token = token.strip("'")
        if not token:
            continue
        if token.isdigit():
            words.extend(_number_words(int(token)).split())
        else:
            words.append(token)
    return words


def align(reference: list[str], hypothesis: list[str]) -> Alignment:
    """Anchor on common runs, then an exact edit distance inside each gap between anchors."""
    matcher = difflib.SequenceMatcher(a=reference, b=hypothesis, autojunk=False)
    pairs: list[tuple[int, int]] = []
    correct = substitutions = deletions = insertions = 0
    ref_at = hyp_at = 0
    for block in matcher.get_matching_blocks():
        gap = _edit_alignment(reference[ref_at : block.a], hypothesis[hyp_at : block.b])
        for kind, i, j in gap:
            if kind == "sub":
                substitutions += 1
                pairs.append((ref_at + i, hyp_at + j))
            elif kind == "ok":
                correct += 1
                pairs.append((ref_at + i, hyp_at + j))
            elif kind == "del":
                deletions += 1
            else:
                insertions += 1
        for k in range(block.size):
            pairs.append((block.a + k, block.b + k))
        correct += block.size
        ref_at, hyp_at = block.a + block.size, block.b + block.size
    return Alignment(pairs, correct, substitutions, deletions, insertions)


def score_words(reference: list[Word], hypothesis: list[Word]) -> WordScore:
    """WDER, WER and turn accuracy under the best one-to-one speaker mapping."""
    alignment = align([w.text for w in reference], [w.text for w in hypothesis])
    counts: dict[tuple[str, str], int] = Counter()
    for i, j in alignment.pairs:
        counts[(hypothesis[j].speaker, reference[i].speaker)] += 1
    mapping = best_mapping(counts)
    wrong = sum(
        1 for i, j in alignment.pairs if mapping.get(hypothesis[j].speaker) != reference[i].speaker
    )
    by_turn: dict[int, Counter[str]] = defaultdict(Counter)
    for i, j in alignment.pairs:
        by_turn[reference[i].turn][mapping.get(hypothesis[j].speaker, "")] += 1
    turn_speaker = {w.turn: w.speaker for w in reference}
    right_turns = {
        turn for turn, votes in by_turn.items() if votes.most_common(1)[0][0] == turn_speaker[turn]
    }
    given: dict[str, Counter[str]] = defaultdict(Counter)
    for i, j in alignment.pairs:
        given[reference[i].speaker][mapping.get(hypothesis[j].speaker, "")] += 1
    by_speaker = {}
    for speaker in sorted(set(turn_speaker.values())):
        votes = given.get(speaker, Counter())
        own_turns = [t for t, s in turn_speaker.items() if s == speaker]
        by_speaker[speaker] = SpeakerTally(
            words=sum(votes.values()),
            wrong=sum(n for to, n in votes.items() if to != speaker),
            turns=len(own_turns),
            turns_right=sum(1 for t in own_turns if t in right_turns),
            given_to=votes.most_common(1)[0][0] if votes else "",
        )
    return WordScore(
        alignment=alignment,
        mapping=mapping,
        wrong_speaker=wrong,
        attributed=len(alignment.pairs),
        turns=len(turn_speaker),
        turns_right=len(right_turns),
        by_speaker=by_speaker,
    )


def score_segments(
    reference: list[Segment], hypothesis: list[Segment], collar: float = 0.0
) -> DiarizationScore:
    """Frame-level DER; frames within `collar` seconds of a reference boundary are not scored."""
    ref_frames = _frames(reference)
    hyp_frames = _frames(hypothesis)
    excluded: set[int] = set()
    if collar > 0:
        width = round(collar / FRAME_SECONDS)
        for seg in reference:
            for edge in (round(seg.start / FRAME_SECONDS), round(seg.end / FRAME_SECONDS)):
                excluded.update(range(edge - width, edge + width))
    overlap: dict[tuple[str, str], int] = Counter()
    for frame, refs in ref_frames.items():
        if frame in excluded:
            continue
        for hyp in hyp_frames.get(frame, ()):
            for ref in refs:
                overlap[(hyp, ref)] += 1
    mapping = best_mapping(overlap)
    ref_total = missed = false_alarm = confusion = 0
    for frame in set(ref_frames) | set(hyp_frames):
        if frame in excluded:
            continue
        refs = ref_frames.get(frame, set())
        hyps = hyp_frames.get(frame, set())
        mapped = {mapping[h] for h in hyps if h in mapping}
        ref_total += len(refs)
        missed += max(0, len(refs) - len(hyps))
        false_alarm += max(0, len(hyps) - len(refs))
        confusion += min(len(refs), len(hyps)) - len(refs & mapped)
    return DiarizationScore(
        reference_seconds=ref_total * FRAME_SECONDS,
        missed_seconds=missed * FRAME_SECONDS,
        false_alarm_seconds=false_alarm * FRAME_SECONDS,
        confusion_seconds=confusion * FRAME_SECONDS,
        mapping=mapping,
    )


def best_mapping(counts: dict[tuple[str, str], int]) -> dict[str, str]:
    """The one-to-one map of hypothesis to reference speakers with the largest total count.

    Dynamic programming over subsets of reference speakers: exact, and fast for the dozen or so
    speakers of a meeting.
    """
    hyps = sorted({h for h, _ in counts})
    refs = sorted({r for _, r in counts})
    if len(refs) > 16:
        raise ValueError("too many reference speakers for an exact mapping")
    best: dict[int, tuple[int, tuple[tuple[str, str], ...]]] = {0: (0, ())}
    for hyp in hyps:
        step = dict(best)
        for used, (total, chosen) in best.items():
            for k, ref in enumerate(refs):
                bit = 1 << k
                if used & bit:
                    continue
                gain = counts.get((hyp, ref), 0)
                if not gain:
                    continue
                candidate = (total + gain, (*chosen, (hyp, ref)))
                if candidate[0] > step.get(used | bit, (-1, ()))[0]:
                    step[used | bit] = candidate
        best = step
    _, chosen = max(best.values(), key=lambda item: item[0])
    return dict(chosen)


def _frames(segments: list[Segment]) -> dict[int, set[str]]:
    frames: dict[int, set[str]] = defaultdict(set)
    for seg in segments:
        for frame in range(round(seg.start / FRAME_SECONDS), round(seg.end / FRAME_SECONDS)):
            frames[frame].add(seg.speaker)
    return frames


def _edit_alignment(ref: list[str], hyp: list[str]) -> list[tuple[str, int, int]]:
    """Levenshtein with backtrace: (kind, ref index, hyp index) per step."""
    if not ref:
        return [("ins", -1, j) for j in range(len(hyp))]
    if not hyp:
        return [("del", i, -1) for i in range(len(ref))]
    rows, cols = len(ref) + 1, len(hyp) + 1
    cost = [[0] * cols for _ in range(rows)]
    for i in range(rows):
        cost[i][0] = i
    for j in range(cols):
        cost[0][j] = j
    for i in range(1, rows):
        for j in range(1, cols):
            same = ref[i - 1] == hyp[j - 1]
            cost[i][j] = min(
                cost[i - 1][j - 1] + (0 if same else 1),
                cost[i - 1][j] + 1,
                cost[i][j - 1] + 1,
            )
    steps: list[tuple[str, int, int]] = []
    i, j = len(ref), len(hyp)
    while i or j:
        if i and j and cost[i][j] == cost[i - 1][j - 1] + (0 if ref[i - 1] == hyp[j - 1] else 1):
            steps.append(("ok" if ref[i - 1] == hyp[j - 1] else "sub", i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i and cost[i][j] == cost[i - 1][j] + 1:
            steps.append(("del", i - 1, -1))
            i -= 1
        else:
            steps.append(("ins", -1, j - 1))
            j -= 1
    steps.reverse()
    return steps


def _number_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if n < 1000:
        rest = n % 100
        return _ONES[n // 100] + " hundred" + ("" if not rest else " and " + _number_words(rest))
    if n < 1_000_000:
        rest = n % 1000
        head = _number_words(n // 1000) + " thousand"
        if not rest:
            return head
        return head + (" and " if rest < 100 else " ") + _number_words(rest)
    return " ".join(_ONES[int(d)] for d in str(n))
