"""Construction of the Ontaix discovery and drafting engine selected in ADR 0008."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ontaix_engine.native.chat_model import ChatModel
    from ontaix_engine.native.metadata_source import MetadataSource
    from ontaix_engine.native.native_engine import NativeEngine


def create_engine(
    model: ChatModel, source: MetadataSource, *, max_attempts: int = 3, single_aggregate: bool = False
) -> NativeEngine:
    """Bind the caller's model and scoped data plane without a global client or provider fallback."""
    from ontaix_engine.native.native_engine import NativeEngine

    if type(max_attempts) is not int or not 1 <= max_attempts <= 4:
        raise ValueError("Allow one initial draft and at most three corrections.")
    return NativeEngine(model, source, max_attempts=max_attempts, single_aggregate=single_aggregate)
