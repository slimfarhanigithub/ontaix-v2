"""Mixing synthetic turns into one mono meeting recording: pure functions over PCM samples.

Every clip is 16 kHz, 16-bit mono PCM. Turns follow each other with a pause, or start before the
previous one ends (overlap); overlapping speech is summed and clipped to 16 bits. Optional white
Gaussian noise is added at a signal-to-noise ratio measured against the active speech.
"""

from __future__ import annotations

import io
import math
import random
import wave
from array import array
from dataclasses import dataclass

SAMPLE_RATE = 16000
_FRAME = SAMPLE_RATE // 100  # 10 ms
_ACTIVE_RMS = 300.0  # about 1% of full scale: above breath and TTS padding
_MERGE_GAP_SECONDS = 0.3


@dataclass(frozen=True)
class PlacedTurn:
    """A turn's place in the recording and its speech spans, in seconds."""

    index: int
    speaker: str
    start: float
    end: float
    spans: list[tuple[float, float]]


@dataclass(frozen=True)
class Mix:
    samples: array
    turns: list[PlacedTurn]

    @property
    def seconds(self) -> float:
        return len(self.samples) / SAMPLE_RATE


def read_clip(data: bytes) -> array:
    """Samples of a 16 kHz, 16-bit mono WAV clip."""
    with wave.open(io.BytesIO(data), "rb") as clip:
        if (clip.getnchannels(), clip.getsampwidth(), clip.getframerate()) != (1, 2, SAMPLE_RATE):
            raise ValueError("clip is not 16 kHz 16-bit mono")
        samples = array("h")
        samples.frombytes(clip.readframes(clip.getnframes()))
    return samples


def speech_spans(samples: array, rate: int = SAMPLE_RATE) -> list[tuple[float, float]]:
    """Runs of 10 ms frames above the activity level, merged across pauses under 0.3 s."""
    frame = rate // 100
    spans: list[tuple[float, float]] = []
    for k in range(0, len(samples) - frame + 1, frame):
        chunk = samples[k : k + frame]
        rms = math.sqrt(sum(s * s for s in chunk) / frame)
        if rms < _ACTIVE_RMS:
            continue
        start, end = k / rate, (k + frame) / rate
        if spans and start - spans[-1][1] < _MERGE_GAP_SECONDS:
            spans[-1] = (spans[-1][0], end)
        else:
            spans.append((start, end))
    return spans


def mix(
    clips: list[bytes],
    speakers: list[str],
    gaps_ms: list[int],
    overlaps_ms: list[int],
) -> Mix:
    """Place clip k+1 `gaps_ms[k]` after clip k ends, or `overlaps_ms[k]` before it ends when
    that is above zero."""
    if not (len(clips) == len(speakers) == len(gaps_ms) + 1 == len(overlaps_ms) + 1):
        raise ValueError("one speaker per clip and one gap and overlap per transition")
    decoded = [read_clip(c) for c in clips]
    starts: list[int] = []
    cursor = 0
    for k in range(len(decoded)):
        if k:
            if overlaps_ms[k - 1] > 0:
                shift = min(overlaps_ms[k - 1] * SAMPLE_RATE // 1000, len(decoded[k - 1]))
                cursor = starts[-1] + len(decoded[k - 1]) - shift
            else:
                cursor = starts[-1] + len(decoded[k - 1]) + gaps_ms[k - 1] * SAMPLE_RATE // 1000
        starts.append(cursor)
    total = max(s + len(c) for s, c in zip(starts, decoded, strict=True))
    acc = array("i", bytes(4 * total))
    for start, samples in zip(starts, decoded, strict=True):
        for k, value in enumerate(samples):
            acc[start + k] += value
    out = array("h", (max(-32768, min(32767, v)) for v in acc))
    turns = [
        PlacedTurn(
            index=k,
            speaker=speakers[k],
            start=start / SAMPLE_RATE,
            end=(start + len(samples)) / SAMPLE_RATE,
            spans=[
                (start / SAMPLE_RATE + a, start / SAMPLE_RATE + b) for a, b in speech_spans(samples)
            ],
        )
        for k, (start, samples) in enumerate(zip(starts, decoded, strict=True))
    ]
    return Mix(samples=out, turns=turns)


def add_noise(samples: array, snr_db: float, seed: int) -> array:
    """White Gaussian noise at `snr_db` below the RMS of the active (non-silent) speech."""
    power = count = 0
    for k in range(0, len(samples) - _FRAME + 1, _FRAME):
        chunk = samples[k : k + _FRAME]
        energy = sum(s * s for s in chunk)
        if math.sqrt(energy / _FRAME) >= _ACTIVE_RMS:
            power += energy
            count += _FRAME
    speech_rms = math.sqrt(power / count) if count else 0.0
    sigma = speech_rms / (10 ** (snr_db / 20))
    rng = random.Random(seed)
    gauss = rng.gauss
    return array("h", (max(-32768, min(32767, round(s + gauss(0.0, sigma)))) for s in samples))


def to_wav(samples: array) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SAMPLE_RATE)
        out.writeframes(samples.tobytes())
    return buffer.getvalue()
