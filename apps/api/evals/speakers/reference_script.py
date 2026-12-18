"""Converts the reference data's speech script into a speaker script for synthesis.

The reference script (`tests/reference-data/knowledge/speech-script.json`) describes each
speaker's voice as a profile (gender, age band, accent) and holds one or more files of
utterances. A voice map (JSON, speaker id to neural voice name) chooses the synthetic voice for
each profile; the converted script's id ends in `-synthetic-<voice set>`, so every file made from
it says it is synthetic.

    uv run python -m evals.speakers.reference_script \
        --source ../../tests/reference-data/knowledge/speech-script.json \
        --file purchase-to-pay-workshop-1 \
        --voices evals/speakers/scripts/workshop-voices-accent.json --out workshop-accent.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from evals.speakers.speaker_script import SpeakerScript


def convert(source: dict, file_id: str, voices: dict[str, str], voice_set: str) -> SpeakerScript:
    """One file of the reference script, with the voice map applied. Every speaker of the file
    needs a voice; the speaker's role and profile are kept for the report."""
    file = next((f for f in source["files"] if f["file"] == file_id), None)
    if file is None:
        raise ValueError(f"no file {file_id!r} in the source")
    profiles = {s["id"]: s for s in source["speakers"]}
    used = list(dict.fromkeys(u["speaker"] for u in file["utterances"]))
    missing = [s for s in used if s not in voices]
    if missing:
        raise ValueError(f"no voice for {missing}")
    speakers = []
    for speaker_id in used:
        profile = profiles[speaker_id]
        voice = profile.get("voice", {})
        described = ", ".join(str(voice[k]) for k in ("gender", "age_band", "accent") if k in voice)
        speakers.append(
            {
                "id": speaker_id,
                "role": f"{profile.get('role', '')} ({described})",
                "voice": voices[speaker_id],
            }
        )
    turns = [
        {"speaker": u["speaker"], "text": u["text"]}
        for u in sorted(file["utterances"], key=lambda u: u["n"])
    ]
    language = file.get("language", "en")
    return SpeakerScript.model_validate(
        {
            "id": f"{file_id}-synthetic-{voice_set}",
            "locale": "en-GB" if language == "en" else language,
            "speakers": speakers,
            "turns": turns,
        }
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="evals.speakers.reference_script")
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--file", required=True)
    p.add_argument("--voices", type=Path, required=True, help="JSON: speaker id to voice name")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)
    voice_map = json.loads(args.voices.read_text(encoding="utf-8"))
    voice_set = voice_map.pop("set")
    script = convert(
        json.loads(args.source.read_text(encoding="utf-8")), args.file, voice_map, voice_set
    )
    args.out.write_text(script.model_dump_json(by_alias=True, indent=1), encoding="utf-8")
    print(f"{script.id}: {len(script.turns)} turns, {script.characters} characters")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
