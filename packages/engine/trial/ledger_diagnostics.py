"""Classify failed synthetic trial replies with fixed codes. No content or exception text is stored."""

from ontaix_engine.analytics.calculation import _check_size, _Pipeline, checked_release
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.provider_json import decode_response

CODES = {
    "no_content",
    "invalid_json",
    "reply_shape",
    "reason",
    "native_contract",
    "peer_format",
    "bounds",
    "filter",
    "derive",
    "group",
    "window",
    "step",
    "result",
}


def category(raw: str | None, arm: str, reply: dict, release: EventRelease) -> str | None:
    if "failed" not in reply:
        return None
    if not raw:
        return "no_content"
    if arm in ("langchain", "llamaindex"):
        return "peer_format"
    try:
        obj = decode_response(raw)
    except ValueError:
        return "invalid_json"
    if arm == "native":
        return "native_contract"
    if isinstance(obj, dict) and set(obj) in ({"missing"}, {"unsupported"}):
        return "reason"
    if not isinstance(obj, dict) or set(obj) not in ({"result"}, {"steps", "result"}):
        return "reply_shape"
    steps = obj.get("steps", [])
    if not isinstance(steps, list) or len(steps) > 6 or len(raw) > 12000:
        return "bounds"
    try:
        _check_size(obj)
        pipeline = _Pipeline(checked_release(release))
    except ValueError:
        return "bounds"
    for index, step in enumerate(steps):
        try:
            pipeline.step(step, index)
        except ValueError:
            if isinstance(step, list) and step and step[0] in ("filter", "derive", "group", "window"):
                return step[0]
            return "step"
    return "result"
