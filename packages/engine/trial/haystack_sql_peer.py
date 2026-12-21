"""Replay supplied replies through one offline Haystack SQL drafting pipeline."""

import json
import os
import sys
from importlib.metadata import version

SYSTEM = "Write one Trino SQL query for the authorized schema. Follow the supplied answer format."


def main() -> None:
    os.environ.update(
        HAYSTACK_TELEMETRY_ENABLED="False",
        HAYSTACK_CONTENT_TRACING_ENABLED="False",
        OTEL_SDK_DISABLED="true",
        DD_TRACE_ENABLED="false",
    )

    def offline(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.sendmsg"}:
            raise RuntimeError("Network disabled for offline replay")

    sys.addaudithook(offline)

    from importlib import import_module

    Pipeline = import_module("haystack").Pipeline
    tracing = import_module("haystack").tracing
    ChatPromptBuilder = import_module("haystack.components.builders").ChatPromptBuilder
    MockChatGenerator = import_module("haystack.components.generators.chat").MockChatGenerator
    ChatMessage = import_module("haystack.dataclasses").ChatMessage
    ChatRole = import_module("haystack.dataclasses").ChatRole

    tracing.disable_tracing()
    installed = version("haystack-ai")
    if installed != "3.6.0":
        raise RuntimeError("Unexpected Haystack release")

    def respond(messages, tools):
        record["calls"] += 1
        system, user = messages
        record["system"], record["user"] = system.text, user.text
        expected = "Schema\n" + request["context"] + "\n\nRequest\n" + request["question"]
        if (
            record["calls"] != 1
            or tools is not None
            or system != ChatMessage.from_system(SYSTEM)
            or user != ChatMessage.from_user(expected)
        ):
            raise ValueError("Unexpected dispatch")
        return request["reply"]

    template = [
        ChatMessage.from_system(SYSTEM),
        ChatMessage.from_user("Schema\n{{ context }}\n\nRequest\n{{ question }}"),
    ]
    pipeline = Pipeline()
    pipeline.add_component("prompt", ChatPromptBuilder(template=template, required_variables="*"))
    pipeline.add_component("model", MockChatGenerator(response_fn=respond))
    pipeline.connect("prompt.prompt", "model.messages")

    for line in sys.stdin.buffer:
        record: dict = dict(
            id=None, version=installed, system=None, user=None, output=None, calls=0, error=None
        )
        try:
            request = json.loads(line)
            record["id"] = request["id"]
            if any(type(request[key]) is not str for key in ("id", "context", "question", "reply")):
                raise TypeError("Expected text fields")
            inputs = {"context": request["context"], "question": request["question"]}
            result = pipeline.run({"prompt": inputs})
            (reply,) = result["model"]["replies"]
            if record["calls"] != 1 or reply.role != ChatRole.ASSISTANT or reply.tool_calls:
                raise ValueError("Unexpected generator output")
            record["output"] = reply.text
        except Exception as exc:
            record["error"] = type(exc).__name__
        print(json.dumps(record, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
