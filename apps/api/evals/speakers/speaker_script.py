"""A speaker script: who speaks, with which synthetic voice, and the turns in order.

The file is JSON:

    {"id": "...", "locale": "en-GB",
     "speakers": [{"id": "S1", "role": "Facilitator", "voice": "en-GB-RyanNeural",
                   "rate": "+0%", "pitch": "+0%"}],
     "turns": [{"speaker": "S1", "text": "...", "overlapMs": 0}]}

`overlapMs` on a turn starts it that many milliseconds before the previous turn ends; it is
applied only in the variants that ask for overlap.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ScriptSpeaker(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    role: str = ""
    voice: str
    rate: str = "+0%"
    pitch: str = "+0%"
    style: str | None = None


class ScriptTurn(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    speaker: str
    text: str = Field(min_length=1)
    overlap_ms: int = Field(default=0, ge=0, alias="overlapMs")


class SpeakerScript(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    locale: str = "en-GB"
    speakers: list[ScriptSpeaker] = Field(min_length=1)
    turns: list[ScriptTurn] = Field(min_length=1)

    @model_validator(mode="after")
    def _consistent(self) -> SpeakerScript:
        ids = [s.id for s in self.speakers]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate speaker id")
        voices = [(s.voice, s.rate, s.pitch, s.style) for s in self.speakers]
        if len(set(voices)) != len(voices):
            raise ValueError("two speakers have the same voice")
        unknown = {t.speaker for t in self.turns} - set(ids)
        if unknown:
            raise ValueError(f"unknown speaker in turns: {sorted(unknown)}")
        return self

    def speaker(self, speaker_id: str) -> ScriptSpeaker:
        return next(s for s in self.speakers if s.id == speaker_id)

    @property
    def characters(self) -> int:
        return sum(len(t.text) for t in self.turns)


def load_script(path: Path) -> SpeakerScript:
    return SpeakerScript.model_validate(json.loads(path.read_text(encoding="utf-8")))
