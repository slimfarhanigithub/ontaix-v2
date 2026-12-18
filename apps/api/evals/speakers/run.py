"""Trial T-003: does fast transcription with speaker separation tell apart the speakers of a
scripted meeting?

From `apps/api`, signed in with `az login`:

    uv run python -m evals.speakers.run --script evals/speakers/scripts/smoke-six.json \
        --endpoint https://<subdomain>.cognitiveservices.azure.com \
        --budget-eur 5 --out ../../docs/trials/T-003-results/smoke.json

Each turn is synthesised once with its speaker's neural voice (clips are cached in the work
directory, so a rerun spends nothing on synthesis), the clips are mixed into one 16 kHz mono
recording with seeded pauses, and every variant is transcribed:

- `clean`: no overlap, no noise;
- `noisy`: the script's overlaps (and `--inject-overlap`) applied, white noise at `--snr-db`.

The output JSON holds the setup, the cost estimate, every score and the transcript's phrases
(speaker, times, text); the `.md` beside it holds the table.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from evals.speakers.azure_speech import TRANSCRIBE_API_VERSION, AzureSpeech
from evals.speakers.mixing import Mix, add_noise, mix, to_wav
from evals.speakers.scoring import Segment, Word, normalise, score_segments, score_words
from evals.speakers.speaker_script import SpeakerScript, load_script

# Azure Retail Prices API, France Central, EUR, read 2026-12-17: S1 Neural Text To Speech
# Characters 13.673 per million; Fast Transcription Speech To Text 0.3282 per hour, plus
# S1 Speech to Text Enhanced Feature Audio 0.2735 per hour counted in case speaker separation
# is billed as an enhanced feature.
TTS_EUR_PER_MILLION_CHARS = 13.673
TRANSCRIBE_EUR_PER_HOUR = 0.3282 + 0.2735
GAP_MS = (250, 900)
COLLAR_SECONDS = 0.25
EXIT_OVER_BUDGET = 3


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    script = load_script(args.script)
    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    max_speakers = [int(v) for v in args.max_speakers.split(",")]
    work = args.work_dir or Path(tempfile.gettempdir()) / "ontaix-t003"
    (work / "clips").mkdir(parents=True, exist_ok=True)
    speech = AzureSpeech(args.endpoint)

    new_chars = sum(
        len(t.text)
        for t in script.turns
        if not _clip_path(work, script, t.speaker, t.text).exists()
    )
    tts_eur = new_chars * TTS_EUR_PER_MILLION_CHARS / 1_000_000
    print(f"synthesis: {new_chars} new characters, about EUR {tts_eur:.2f}", flush=True)
    if tts_eur > args.budget_eur:
        print("over budget before synthesis", file=sys.stderr)
        return EXIT_OVER_BUDGET
    clips = _synthesise(speech, script, work)

    gaps = _gaps(len(script.turns) - 1, args.seed)
    overlaps = [t.overlap_ms for t in script.turns[1:]]
    for spec in args.inject_overlap:
        turn, ms = (int(x) for x in spec.split(":"))
        overlaps[turn - 1] = ms
    speakers = [t.speaker for t in script.turns]
    mixes = {
        "clean": mix(clips, speakers, gaps, [0] * len(gaps)),
        "noisy": mix(clips, speakers, gaps, overlaps),
    }
    seconds = sum(mixes[v].seconds for v in variants) * len(max_speakers)
    stt_eur = seconds / 3600 * TRANSCRIBE_EUR_PER_HOUR
    print(f"transcription: {seconds / 60:.1f} min of audio, about EUR {stt_eur:.2f}", flush=True)
    if tts_eur + stt_eur > args.budget_eur:
        print("over budget before transcription", file=sys.stderr)
        return EXIT_OVER_BUDGET

    reference_words = [
        Word(w, t.speaker, k) for k, t in enumerate(script.turns) for w in normalise(t.text)
    ]
    runs = []
    for variant in variants:
        placed = mixes[variant]
        samples = placed.samples
        if variant == "noisy":
            samples = add_noise(samples, args.snr_db, args.seed)
        wav = to_wav(samples)
        (work / f"{script.id}-{variant}.wav").write_bytes(wav)
        for cap in max_speakers:
            started = time.monotonic()
            answer = speech.transcribe(wav, script.locale, cap)
            elapsed = time.monotonic() - started
            runs.append(_score(variant, cap, placed, reference_words, answer, elapsed))
            print(_line(runs[-1]), flush=True)

    record = {
        "trial": "T-003",
        "script": script.id,
        "scriptFile": args.script.as_posix(),
        "synthetic": True,
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "service": {
            "endpoint": args.endpoint,
            "api": f"fast transcription, api-version {TRANSCRIBE_API_VERSION}",
            "locale": script.locale,
            "synthesis": "neural text to speech, riff-16khz-16bit-mono-pcm",
        },
        "voices": {
            s.id: {
                "role": s.role,
                "voice": s.voice,
                "rate": s.rate,
                "pitch": s.pitch,
                "style": s.style,
            }
            for s in script.speakers
        },
        "turns": len(script.turns),
        "referenceWords": len(reference_words),
        "seed": args.seed,
        "gapsMs": list(GAP_MS),
        "overlapsMs": {str(k + 1): ms for k, ms in enumerate(overlaps) if ms},
        "snrDb": args.snr_db,
        "audioSeconds": {v: round(mixes[v].seconds, 2) for v in variants},
        "costEstimateEur": {"synthesis": round(tts_eur, 4), "transcription": round(stt_eur, 4)},
        "runs": runs,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=1), encoding="utf-8")
    args.out.with_suffix(".md").write_text(_table(record), encoding="utf-8")
    print(f"written {args.out}", flush=True)
    return 0


def _score(
    variant: str, cap: int, placed: Mix, reference: list[Word], answer: dict, elapsed: float
) -> dict:
    phrases = answer.get("phrases", [])
    hyp_words: list[Word] = []
    hyp_segments: list[Segment] = []
    for phrase in phrases:
        speaker = str(phrase.get("speaker", "?"))
        hyp_words.extend(Word(w, speaker) for w in normalise(phrase.get("text", "")))
        words = phrase.get("words") or [phrase]
        for w in words:
            start = w["offsetMilliseconds"] / 1000
            hyp_segments.append(Segment(speaker, start, start + w["durationMilliseconds"] / 1000))
    ref_segments = [Segment(turn.speaker, a, b) for turn in placed.turns for a, b in turn.spans]
    words = score_words(reference, hyp_words)
    der = score_segments(ref_segments, hyp_segments)
    der_collar = score_segments(ref_segments, hyp_segments, collar=COLLAR_SECONDS)
    al = words.alignment
    return {
        "variant": variant,
        "maxSpeakers": cap,
        "detectedSpeakers": len({w.speaker for w in hyp_words}),
        "wder": round(words.wder, 4),
        "wordsAttributed": words.attributed,
        "wordsWrongSpeaker": words.wrong_speaker,
        "turnAccuracy": round(words.turn_accuracy, 4),
        "turnsRight": words.turns_right,
        "turns": words.turns,
        "wer": round(al.word_error_rate, 4),
        "edits": {
            "correct": al.correct,
            "substitutions": al.substitutions,
            "deletions": al.deletions,
            "insertions": al.insertions,
        },
        "der": round(der.der, 4),
        "derCollar025": round(der_collar.der, 4),
        "derParts": {
            "referenceSeconds": round(der.reference_seconds, 2),
            "missedSeconds": round(der.missed_seconds, 2),
            "falseAlarmSeconds": round(der.false_alarm_seconds, 2),
            "confusionSeconds": round(der.confusion_seconds, 2),
        },
        "mapping": words.mapping,
        "bySpeaker": {
            speaker: {
                "words": t.words,
                "wrong": t.wrong,
                "wder": round(t.wder, 4),
                "turns": t.turns,
                "turnsRight": t.turns_right,
                "givenTo": t.given_to,
            }
            for speaker, t in words.by_speaker.items()
        },
        "elapsedSeconds": round(elapsed, 1),
        "durationMilliseconds": answer.get("durationMilliseconds"),
        "phrases": [
            {
                "speaker": p.get("speaker"),
                "offsetMs": p.get("offsetMilliseconds"),
                "durationMs": p.get("durationMilliseconds"),
                "text": p.get("text"),
            }
            for p in phrases
        ],
    }


def _synthesise(speech: AzureSpeech, script: SpeakerScript, work: Path) -> list[bytes]:
    clips = []
    for k, turn in enumerate(script.turns):
        path = _clip_path(work, script, turn.speaker, turn.text)
        if not path.exists():
            s = script.speaker(turn.speaker)
            path.write_bytes(
                speech.synthesize(turn.text, s.voice, script.locale, s.rate, s.pitch, s.style)
            )
            if (k + 1) % 20 == 0:
                print(f"  synthesised {k + 1}/{len(script.turns)}", flush=True)
        clips.append(path.read_bytes())
    return clips


def _clip_path(work: Path, script: SpeakerScript, speaker_id: str, text: str) -> Path:
    s = script.speaker(speaker_id)
    key = json.dumps([s.voice, s.rate, s.pitch, s.style, script.locale, text])
    return work / "clips" / (hashlib.sha256(key.encode()).hexdigest()[:24] + ".wav")


def _gaps(count: int, seed: int) -> list[int]:
    rng = random.Random(seed)
    return [rng.randint(*GAP_MS) for _ in range(count)]


def _line(run: dict) -> str:
    return (
        f"{run['variant']:6} max {run['maxSpeakers']:2}: detected {run['detectedSpeakers']}, "
        f"WDER {run['wder']:.2%}, turns {run['turnAccuracy']:.2%}, WER {run['wer']:.2%}, "
        f"DER {run['der']:.2%} (collar {run['derCollar025']:.2%}), {run['elapsedSeconds']} s"
    )


def _table(record: dict) -> str:
    lines = [
        f"# T-003 Run: {record['script']}",
        "",
        f"Date {record['date']}. Synthetic recording. Audio seconds: {record['audioSeconds']}.",
        "",
        "| Variant | Max speakers | Detected | WDER | Turn accuracy | WER | DER "
        "| DER, 0.25 s collar |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in record["runs"]:
        lines.append(
            f"| {r['variant']} | {r['maxSpeakers']} | {r['detectedSpeakers']} | "
            f"{r['wder']:.2%} ({r['wordsWrongSpeaker']}/{r['wordsAttributed']}) | "
            f"{r['turnAccuracy']:.2%} ({r['turnsRight']}/{r['turns']}) | {r['wer']:.2%} | "
            f"{r['der']:.2%} | {r['derCollar025']:.2%} |"
        )
    lines += [
        "",
        "Per speaker: words given to the wrong speaker, turns right, and the speaker most of its "
        "words were given to.",
        "",
        "| Variant | Max speakers | Speaker | WDER | Turns right | Given to |",
        "|---|---|---|---|---|---|",
    ]
    for r in record["runs"]:
        for speaker, t in r["bySpeaker"].items():
            lines.append(
                f"| {r['variant']} | {r['maxSpeakers']} | {speaker} | "
                f"{t['wder']:.2%} ({t['wrong']}/{t['words']}) | {t['turnsRight']}/{t['turns']} | "
                f"{t['givenTo'] or 'unmapped'} |"
            )
    return "\n".join(lines) + "\n"


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="evals.speakers.run", description=__doc__.splitlines()[0])
    p.add_argument("--script", type=Path, required=True)
    p.add_argument("--endpoint", required=True, help="the Speech resource's custom subdomain")
    p.add_argument("--budget-eur", type=float, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--variants", default="clean,noisy")
    p.add_argument("--max-speakers", default="6", help="comma list, one transcription each")
    p.add_argument("--snr-db", type=float, default=20.0)
    p.add_argument("--seed", type=int, default=3)
    p.add_argument(
        "--inject-overlap",
        action="append",
        default=[],
        help="TURN:MS, start turn TURN (0-based, >= 1) MS before the previous ends",
    )
    p.add_argument("--work-dir", type=Path, default=None)
    return p


if __name__ == "__main__":
    raise SystemExit(main())
