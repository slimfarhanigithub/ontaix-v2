"""Azure AI Speech for the speaker trial: neural text to speech and fast transcription with
speaker separation, on one Speech resource's custom subdomain, keyless.

The Entra token comes from the signed-in Azure CLI (`AzureCliCredential`) for
`https://cognitiveservices.azure.com/.default`; the identity needs Cognitive Services Speech User
on the resource. Tokens are never logged or written: a failure keeps only its HTTP status and
the service's error code.
"""

from __future__ import annotations

import json
import logging
import time
from xml.sax.saxutils import escape, quoteattr

import httpx
from azure.identity import AzureCliCredential

from app.clients.llm_log_redaction import protect_loggers

logger = logging.getLogger(__name__)

TOKEN_SCOPE = "https://cognitiveservices.azure.com/.default"
TTS_PATH = "/tts/cognitiveservices/v1"
TTS_FORMAT = "riff-16khz-16bit-mono-pcm"
TRANSCRIBE_API_VERSION = "2024-11-15"
TRANSCRIBE_PATH = "/speechtotext/transcriptions:transcribe"
USER_AGENT = "ontaix-eval"
_TOKEN_REFRESH_SECONDS = 300

_REDACTING_FILTER = protect_loggers(("azure", "msal", "urllib3", "httpx", "httpcore"))


class SpeechServiceError(Exception):
    """A non-200 answer; carries the status and the service's error code only."""


class AzureSpeech:
    def __init__(self, endpoint: str) -> None:
        self._endpoint = endpoint.rstrip("/")
        self._credential = AzureCliCredential()
        self._token = ""
        self._expires = 0.0

    def synthesize(
        self,
        text: str,
        voice: str,
        locale: str,
        rate: str = "+0%",
        pitch: str = "+0%",
        style: str | None = None,
    ) -> bytes:
        """One clip, 16 kHz 16-bit mono WAV."""
        body = escape(text)
        body = f"<prosody rate={quoteattr(rate)} pitch={quoteattr(pitch)}>{body}</prosody>"
        if style:
            body = f"<mstts:express-as style={quoteattr(style)}>{body}</mstts:express-as>"
        ssml = (
            "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' "
            "xmlns:mstts='https://www.w3.org/2001/mstts' "
            f"xml:lang={quoteattr(locale)}><voice name={quoteattr(voice)}>{body}</voice></speak>"
        )
        for attempt in range(5):
            response = httpx.post(
                self._endpoint + TTS_PATH,
                headers={
                    **self._headers(),
                    "Content-Type": "application/ssml+xml",
                    "X-Microsoft-OutputFormat": TTS_FORMAT,
                },
                content=ssml.encode("utf-8"),
                timeout=60,
            )
            if response.status_code == 429 or response.status_code >= 500:
                time.sleep(2 * (attempt + 1))
                continue
            break
        _raise_for(response, "synthesis")
        return response.content

    def transcribe(self, wav: bytes, locale: str, max_speakers: int) -> dict:
        """Fast transcription with speaker separation; the service's JSON answer."""
        definition = {
            "locales": [locale],
            "diarization": {"enabled": True, "maxSpeakers": max_speakers},
            "profanityFilterMode": "None",
        }
        response = httpx.post(
            f"{self._endpoint}{TRANSCRIBE_PATH}?api-version={TRANSCRIBE_API_VERSION}",
            headers=self._headers(),
            files={
                "audio": ("meeting.wav", wav, "audio/wav"),
                "definition": (None, json.dumps(definition), "application/json"),
            },
            timeout=1800,
        )
        _raise_for(response, "transcription")
        return response.json()

    def _headers(self) -> dict[str, str]:
        if time.time() > self._expires - _TOKEN_REFRESH_SECONDS:
            access = self._credential.get_token(TOKEN_SCOPE)
            self._token, self._expires = access.token, float(access.expires_on)
        return {"Authorization": f"Bearer {self._token}", "User-Agent": USER_AGENT}


def _raise_for(response: httpx.Response, what: str) -> None:
    if response.status_code == 200:
        return
    code = ""
    try:
        payload = response.json()
        error = payload.get("error", payload) if isinstance(payload, dict) else {}
        code = str(error.get("code", "")) if isinstance(error, dict) else ""
    except ValueError:
        pass
    logger.warning("speech %s refused: HTTP %s %s", what, response.status_code, code)
    raise SpeechServiceError(f"{what}: HTTP {response.status_code} {code}".strip())
