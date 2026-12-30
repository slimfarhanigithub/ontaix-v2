"""The Pydantic AI configuration of the hosted comparison, run in its own environment without
credentials, network access or SQL execution.

One agent drafts and corrects: an output validator raises `ModelRetry` with what was found in
a reply that is not accepted, and the agent sends that back to the model within its budget of
output retries and its limit of requests.

The validator asks the caller what the common admission finds in the reply. The model is the
caller too: every request is written to standard output and its reply read from standard input,
so the caller alone holds the access token, counts the calls and saves each reply.

    in    {"context": ..., "question": ..., "calls": N}            one job a line
    out   {"request": {"messages": [...]}}      then in   {"text": reply or null}
    out   {"check": reply}                      then in   {"finding": "" or what was found}
    out   {"result": {"output": the last reply or null, "error": null or a name}}
"""

import asyncio
import json
import os
import sys
from importlib.metadata import version

SYSTEM = "Write one Trino SQL query for the authorized schema. Follow the supplied answer format."
PIN = "2.82.0"


class Exhausted(RuntimeError):
    """The model gave no reply."""


def _offline(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system"}:
        raise PermissionError("External I/O disabled")


def tell(packet: dict) -> dict:
    print(json.dumps(packet, ensure_ascii=True), flush=True)
    line = sys.stdin.buffer.readline()
    if not line:
        raise ValueError("The caller closed the exchange")
    return json.loads(line)


async def _batch():
    # asyncio has created its own wake-up sockets. Block new sockets before importing any
    # framework code.
    sys.addaudithook(_offline)
    if version("pydantic-ai-slim") != PIN:
        raise RuntimeError("Unexpected Pydantic AI release")

    from importlib import import_module
    from typing import Any

    pydantic_ai = import_module("pydantic_ai")
    Agent, ModelRetry = pydantic_ai.Agent, pydantic_ai.ModelRetry
    models: Any = import_module("pydantic_ai.models")
    message = import_module("pydantic_ai.messages")
    ModelRequest, ModelResponse = message.ModelRequest, message.ModelResponse
    SystemPromptPart, TextPart = message.SystemPromptPart, message.TextPart
    UserPromptPart, RetryPromptPart = message.UserPromptPart, message.RetryPromptPart
    FunctionModel = import_module("pydantic_ai.models.function").FunctionModel
    UsageLimits = import_module("pydantic_ai.usage").UsageLimits
    UnexpectedModelBehavior = import_module("pydantic_ai.exceptions").UnexpectedModelBehavior

    models.ALLOW_MODEL_REQUESTS = False
    Agent.instrument_all(False)

    def wire(messages) -> list[dict]:
        """The conversation of the agent as chat messages, in order."""
        sent = []
        for item in messages:
            if isinstance(item, ModelRequest):
                for part in item.parts:
                    if isinstance(part, SystemPromptPart):
                        sent.append(dict(role="system", content=part.content))
                    elif isinstance(part, UserPromptPart) and isinstance(part.content, str):
                        sent.append(dict(role="user", content=part.content))
                    elif isinstance(part, RetryPromptPart) and part.tool_name is None:
                        sent.append(dict(role="user", content=part.model_response()))
                    else:
                        raise ValueError("Unexpected request part")
            elif isinstance(item, ModelResponse):
                texts = [part.content for part in item.parts if isinstance(part, TextPart)]
                if len(texts) != len(item.parts):
                    raise ValueError("Unexpected response part")
                sent.append(dict(role="assistant", content="".join(texts)))
            else:
                raise ValueError("Unexpected message")
        return sent

    async def dispatch(job, state) -> str:
        async def respond(messages, info):
            if (
                info.instructions
                or not info.allow_text_output
                or info.function_tools
                or info.output_tools
                or info.model_request_parameters.native_tools
            ):
                raise ValueError("Unexpected prompt or tools")
            text = tell({"request": {"messages": wire(messages)}})["text"]
            if not isinstance(text, str):
                raise Exhausted("no reply")
            return ModelResponse(parts=[TextPart(text)])

        agent = Agent(
            FunctionModel(respond, model_name="caller"),
            name="sql_peer",
            system_prompt=SYSTEM,
            output_type=str,
            tools=(),
            retries={"tools": 0, "output": job["calls"] - 1},
        )

        @agent.output_validator
        def admitted(data: str) -> str:
            state["checked"] = data
            found = tell({"check": data})["finding"]
            if found:
                raise ModelRetry(found)
            return data

        user = "Schema\n" + job["context"] + "\n\nRequest\n" + job["question"]
        limits = UsageLimits(request_limit=job["calls"], tool_calls_limit=0)
        try:
            response = await agent.run(user, usage_limits=limits)
        except UnexpectedModelBehavior:
            # The last reply stays refused: the caller decides it as it stands.
            return state["checked"]
        if not isinstance(response.output, str):
            raise ValueError("Unexpected agent output")
        return response.output

    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        result: dict = dict(output=None, error=None)
        try:
            job = json.loads(line.decode("utf-8"))
            if set(job) != {"context", "question", "calls"} or job["calls"] not in (1, 2, 3):
                raise ValueError("Unexpected job")
            result["output"] = await dispatch(job, {})
        except Exception as exc:
            result["error"] = type(exc).__name__
        print(json.dumps({"result": result}, ensure_ascii=True, allow_nan=False), flush=True)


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
