"""The Haystack configuration of the hosted comparison, run in its own environment without
credentials, network access or SQL execution.

One pipeline drafts and corrects, as the framework's recovery loop is built: the prompt builder
feeds a joiner, the joiner feeds the generator, a validator passes an accepted reply along
`validated` and sends any other back to the joiner along `validation_error` with the
conversation so far and what was found. The pipeline's own limit of runs per component ends the
loop.

The validator asks the caller what the common admission finds in the reply. The model is the
caller too: every request is written to standard output and its reply read from standard input,
so the caller alone holds the access token, counts the calls and saves each reply.

    in    {"context": ..., "question": ..., "calls": N}            one job a line
    out   {"request": {"messages": [...]}}      then in   {"text": reply or null}
    out   {"check": reply}                      then in   {"finding": "" or what was found}
    out   {"result": {"output": the last reply or null, "error": null or a name}}
"""

import json
import os
import sys
from importlib.metadata import version

SYSTEM = "Write one Trino SQL query for the authorized schema. Follow the supplied answer format."
PIN = "3.6.0"
ERROR = (
    "The reply above is not accepted.\n"
    "Error details:\n- {finding}\n"
    "Provide the corrected reply ONLY, in the answer format the request asks for."
)


class Exhausted(RuntimeError):
    """The model gave no reply."""


def tell(packet: dict) -> dict:
    print(json.dumps(packet, ensure_ascii=True), flush=True)
    line = sys.stdin.buffer.readline()
    if not line:
        raise ValueError("The caller closed the exchange")
    return json.loads(line)


def main() -> None:
    os.environ.update(
        HAYSTACK_TELEMETRY_ENABLED="False",
        HAYSTACK_CONTENT_TRACING_ENABLED="False",
        OTEL_SDK_DISABLED="true",
        DD_TRACE_ENABLED="false",
    )

    def offline(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.sendmsg"}:
            raise RuntimeError("Network disabled")

    sys.addaudithook(offline)

    from importlib import import_module

    haystack = import_module("haystack")
    Pipeline, component, tracing = haystack.Pipeline, haystack.component, haystack.tracing
    PipelineMaxComponentRuns = import_module("haystack.core.errors").PipelineMaxComponentRuns
    ChatPromptBuilder = import_module("haystack.components.builders").ChatPromptBuilder
    MockChatGenerator = import_module("haystack.components.generators.chat").MockChatGenerator
    BranchJoiner = import_module("haystack.components.joiners").BranchJoiner
    ChatMessage = import_module("haystack.dataclasses").ChatMessage

    tracing.disable_tracing()
    if version("haystack-ai") != PIN:
        raise RuntimeError("Unexpected Haystack release")

    state: dict = {}

    def respond(messages, tools):
        if tools is not None:
            raise ValueError("Unexpected tools")
        sent = [dict(role=m.role.value, content=m.text) for m in messages]
        text = tell({"request": {"messages": sent}})["text"]
        if not isinstance(text, str):
            raise Exhausted("no reply")
        return text

    @component
    class Admitted:
        """Passes a reply the common admission accepts; sends any other back with the finding."""

        @component.output_types(validated=list[ChatMessage], validation_error=list[ChatMessage])
        # The message class is loaded at run time, after the network hook, and the framework
        # reads these annotations to connect the component.
        def run(
            self,
            messages: list[ChatMessage],  # pyright: ignore[reportInvalidTypeForm]
            replies: list[ChatMessage],  # pyright: ignore[reportInvalidTypeForm]
        ) -> dict:
            reply = replies[-1]
            state["checked"] = reply.text
            found = tell({"check": reply.text})["finding"]
            if not found:
                return {"validated": [reply]}
            error = ChatMessage.from_user(ERROR.format(finding=found))
            return {"validation_error": [*messages, reply, error]}

    template = [
        ChatMessage.from_system(SYSTEM),
        ChatMessage.from_user("Schema\n{{ context }}\n\nRequest\n{{ question }}"),
    ]

    def build(calls: int):
        pipeline = Pipeline(max_runs_per_component=calls)
        pipeline.add_component("prompt", ChatPromptBuilder(template=template, required_variables="*"))
        pipeline.add_component("joiner", BranchJoiner(list[ChatMessage]))
        pipeline.add_component("model", MockChatGenerator(response_fn=respond))
        pipeline.add_component("admitted", Admitted())
        pipeline.connect("prompt.prompt", "joiner")
        pipeline.connect("joiner", "model.messages")
        pipeline.connect("joiner", "admitted.messages")
        pipeline.connect("model.replies", "admitted.replies")
        pipeline.connect("admitted.validation_error", "joiner")
        return pipeline

    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        result: dict = dict(output=None, error=None)
        state.clear()
        try:
            job = json.loads(line)
            if set(job) != {"context", "question", "calls"} or job["calls"] not in (1, 2, 3):
                raise ValueError("Unexpected job")
            inputs = {"context": job["context"], "question": job["question"]}
            done = build(job["calls"]).run({"prompt": inputs})
            (reply,) = done["admitted"]["validated"]
            result["output"] = reply.text
        except PipelineMaxComponentRuns:
            # The last reply stays refused: the caller decides it as it stands.
            result["output"] = state.get("checked")
        except Exception as exc:
            result["error"] = type(exc).__name__
        print(json.dumps({"result": result}, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
