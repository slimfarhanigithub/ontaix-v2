"""Replay a custom SQL drafting prompt in Pydantic AI with a local text responder."""

import asyncio
import json
import os
import sys
from importlib.metadata import version

SYSTEM = "Write one Trino SQL query for the authorized schema. Follow the supplied answer format."
PIN = "2.82.0"


def _offline(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system"}:
        raise PermissionError("External I/O disabled")


def _unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate input key")
    return result


async def _batch():
    # asyncio has created its own wake-up sockets. Block new sockets before
    # importing any framework code, even when running without a network sandbox.
    sys.addaudithook(_offline)
    installed = version("pydantic-ai-slim")
    if installed != PIN:
        raise RuntimeError("Unexpected Pydantic AI release")

    from importlib import import_module

    Agent = import_module("pydantic_ai").Agent
    from typing import Any

    models: Any = import_module("pydantic_ai.models")
    message = import_module("pydantic_ai.messages")
    ModelRequest, ModelResponse = message.ModelRequest, message.ModelResponse
    SystemPromptPart, TextPart, UserPromptPart = (
        message.SystemPromptPart,
        message.TextPart,
        message.UserPromptPart,
    )
    FunctionModel = import_module("pydantic_ai.models.function").FunctionModel
    UsageLimits = import_module("pydantic_ai.usage").UsageLimits

    models.ALLOW_MODEL_REQUESTS = False
    Agent.instrument_all(False)

    async def dispatch(row, result):
        user = "Schema\n" + row["context"] + "\n\nRequest\n" + row["question"]

        async def respond(messages, info):
            result["calls"] += 1
            if result["calls"] != 1 or len(messages) != 1 or not isinstance(messages[0], ModelRequest):
                raise ValueError("Unexpected model request")
            system_part, user_part = messages[0].parts
            if not isinstance(system_part, SystemPromptPart) or not isinstance(user_part, UserPromptPart):
                raise ValueError("Unexpected message types")
            result["system"], result["user"] = system_part.content, user_part.content
            if (
                result["system"] != SYSTEM
                or result["user"] != user
                or info.instructions
                or not info.allow_text_output
                or info.function_tools
                or info.output_tools
                or info.model_request_parameters.native_tools
            ):
                raise ValueError("Unexpected prompt or tools")
            return ModelResponse(parts=[TextPart(row["reply"])])

        agent = Agent(
            FunctionModel(respond, model_name="offline-sql"),
            name="sql_peer",
            system_prompt=SYSTEM,
            output_type=str,
            tools=(),
            retries=0,
        )
        response = await agent.run(user, usage_limits=UsageLimits(request_limit=1, tool_calls_limit=0))
        if result["calls"] != 1 or not isinstance(response.output, str):
            raise ValueError("Unexpected agent output")
        result["output"] = response.output

    for line in sys.stdin.buffer:
        result = dict(id=None, version=installed, system=None, user=None, output=None, calls=0, error=None)
        try:
            row = json.loads(line.decode("utf-8"), object_pairs_hook=_unique)
            if isinstance(row, dict) and isinstance(row.get("id"), str):
                result["id"] = row["id"]
            if (
                not isinstance(row, dict)
                or set(row) != {"id", "context", "question", "reply"}
                or not all(isinstance(value, str) for value in row.values())
            ):
                raise ValueError("Expected one text-only replay record")
            await dispatch(row, result)
        except Exception as exc:
            result["error"] = type(exc).__name__
        print(json.dumps(result, ensure_ascii=True, allow_nan=False), flush=True)


if __name__ == "__main__":
    for key in list(os.environ):
        if key.upper() not in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP"}:
            del os.environ[key]
    os.environ.update(
        OTEL_SDK_DISABLED="true",
        LOGFIRE_SEND_TO_LOGFIRE="false",
        LOGFIRE_CONSOLE="false",
        DO_NOT_TRACK="1",
    )
    asyncio.run(_batch())
