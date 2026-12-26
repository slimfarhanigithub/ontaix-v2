"""Closed transport metadata shared by the new offline comparison arms."""

import math
import re

_TOP = {"choices", "created", "model", "system_fingerprint", "object", "usage", "id", "timings"}
_TIMING = {
    "cache_n",
    "prompt_n",
    "prompt_ms",
    "prompt_per_token_ms",
    "prompt_per_second",
    "predicted_n",
    "predicted_ms",
    "predicted_per_token_ms",
    "predicted_per_second",
}
_USAGE = {"completion_tokens", "prompt_tokens", "total_tokens", "prompt_tokens_details"}


def _count(v: object) -> bool:
    return type(v) is int and v >= 0


def single_channel(reply: object) -> bool:
    """Only the agreed assistant content slot may carry free text."""
    if type(reply) is not dict or not set(reply) <= _TOP:
        return False
    if reply.get("model", "local") != "local" or reply.get("object", "chat.completion") != "chat.completion":
        return False
    for name, pattern in (
        ("id", r"chatcmpl-[a-zA-Z0-9_-]{32}"),
        ("system_fingerprint", r"b[0-9]+-[a-f0-9]{7,16}"),
    ):
        if name in reply and not (type(reply[name]) is str and re.fullmatch(pattern, reply[name])):
            return False
    if not _count(reply.get("created", 0)):
        return False
    timings = reply.get("timings", {})
    if type(timings) is not dict or not set(timings) <= _TIMING:
        return False
    for value in timings.values():
        if isinstance(value, str):
            if not re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,32})?", value):
                return False
            value = float(value)
        if type(value) not in (float, int) or not 0 <= value <= 1e15 or not math.isfinite(value):
            return False
    usage = reply.get("usage", {})
    if type(usage) is not dict or not set(usage) <= _USAGE:
        return False
    for k, v in usage.items():
        if k == "prompt_tokens_details":
            if type(v) is not dict or set(v) != {"cached_tokens"} or not _count(v["cached_tokens"]):
                return False
        elif not _count(v):
            return False
    choices = reply.get("choices")
    if type(choices) is not list or len(choices) != 1 or type(choices[0]) is not dict:
        return False
    c = choices[0]
    if (
        not set(c) <= {"finish_reason", "index", "message"}
        or type(c.get("index", 0)) is not int
        or c.get("index", 0) != 0
    ):
        return False
    msg = c.get("message")
    return (
        c.get("finish_reason") in ("stop", "length")
        and type(msg) is dict
        and set(msg) == {"role", "content"}
        and msg["role"] == "assistant"
        and type(msg["content"]) is str
    )
