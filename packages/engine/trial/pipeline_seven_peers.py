"""The LangChain and LlamaIndex configurations of the hosted comparison, run in their own
environment without credentials, network access of their own or SQL execution. The network and
new processes are blocked before a framework is loaded.

Each configuration drafts with its installed handler and corrects with its own retry step:

    langchain    `create_sql_query_chain` drafts; `RetryWithErrorOutputParser` sends the original
                 prompt, the completion and the error back to the model while its parser refuses
                 the completion
    llamaindex   `NLSQLRetriever` drafts inside `NLSQLTableQueryEngine` with `sql_only`;
                 `RetryQueryEngine` asks again with `FeedbackQueryTransformation` while its
                 evaluator fails the response

The parser and the evaluator ask the caller what the common admission finds in the reply. The
model is the caller too: every request is written to standard output and its reply read from
standard input, so the caller alone holds the access token, counts the calls and saves each
reply.

    in    {"arm": ..., "context": ..., "question": ..., "calls": N}    one job a line
    out   {"request": {"messages": [...]}}      then in   {"text": reply or null}
    out   {"check": reply}                      then in   {"finding": "" or what was found}
    out   {"result": {"output": the last reply or null, "error": null or a name}}
"""

from __future__ import annotations

import asyncio
import json
import sys
from importlib.metadata import version
from typing import Any


def _offline(event: str, args: tuple) -> None:
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system"}:
        raise PermissionError("External I/O disabled")


# The one event loop the frameworks run on opens its wake-up sockets here. From the next line
# on no socket opens and no process starts, so the imports below follow the block.
asyncio.set_event_loop(asyncio.new_event_loop())
sys.addaudithook(_offline)

from langchain_classic.chains.sql_database.query import create_sql_query_chain  # noqa: E402
from langchain_classic.output_parsers.retry import RetryWithErrorOutputParser  # noqa: E402
from langchain_core.exceptions import OutputParserException  # noqa: E402
from langchain_core.output_parsers import BaseOutputParser  # noqa: E402
from langchain_core.runnables import RunnableLambda  # noqa: E402
from llama_index.core.base.response.schema import Response  # noqa: E402
from llama_index.core.evaluation.base import BaseEvaluator, EvaluationResult  # noqa: E402
from llama_index.core.indices.struct_store.sql_query import NLSQLTableQueryEngine  # noqa: E402
from llama_index.core.llms import CompletionResponse, CustomLLM, LLMMetadata  # noqa: E402
from llama_index.core.llms.callbacks import llm_completion_callback  # noqa: E402
from llama_index.core.query_engine.retry_query_engine import RetryQueryEngine  # noqa: E402
from llama_index.core.settings import Settings  # noqa: E402

PINS = {
    "llama-index-core": "0.14.26",
    "langchain-classic": "1.1.0",
    "langchain-core": "1.9.5",
}


class Exhausted(RuntimeError):
    """The calls of the position are used up, or the model gave no reply."""


def check(condition: bool) -> None:
    if not condition:
        raise ValueError("Invalid trial input.")


def tell(packet: dict) -> dict:
    print(json.dumps(packet, ensure_ascii=True), flush=True)
    line = sys.stdin.readline()
    check(bool(line))
    return json.loads(line)


class Caller:
    """The model and the admission finding, both asked of the calling process."""

    def __init__(self, calls: int):
        self.left = calls
        self.checked: str | None = None

    def ask(self, messages: list[dict]) -> str:
        if self.left <= 0:
            raise Exhausted("no call left")
        self.left -= 1
        text = tell({"request": {"messages": messages}})["text"]
        if not isinstance(text, str):
            raise Exhausted("no reply")
        return text

    def finding(self, text: str) -> str:
        self.checked = text
        found = tell({"check": text})["finding"]
        check(isinstance(found, str))
        return found


class Scoped:
    """The authorised schema as the only table description. It executes nothing."""

    dialect = "trino"

    def __init__(self, context: str):
        self.context = context

    def get_single_table_info(self, name: str) -> str:
        check(name == "release")
        return self.context

    def get_table_info(self, **kwargs: Any) -> str:
        return self.context


class NoEmbeddings:
    def get_query_embedding(self, *a: Any) -> list[float]:
        raise RuntimeError("No embeddings allowed")


class Admitted(BaseOutputParser[str]):
    """Passes a completion the common admission accepts and refuses any other with the finding."""

    caller: Any

    def parse(self, text: str) -> str:
        found = self.caller.finding(text)
        if found:
            raise OutputParserException(found)
        return text


def langchain(job: dict, caller: Caller) -> str:
    prompts: list[Any] = []

    def call(prompt: Any, stop: list[str] | None = None) -> str:
        prompts.append(prompt)
        result = caller.ask([{"role": "user", "content": prompt.to_string()}])
        for mark in stop or []:
            result = result.partition(mark)[0]
        return result

    llm: Any = RunnableLambda(call)
    db: Any = Scoped(job["context"])
    draft = create_sql_query_chain(llm, db).invoke({"question": job["question"]})
    retry = RetryWithErrorOutputParser.from_llm(
        llm=llm, parser=Admitted(caller=caller), max_retries=caller.left
    )
    return retry.parse_with_prompt(draft, prompts[0])


class Bridge(CustomLLM):
    """The model of the caller as a completion model."""

    caller: Any

    @property
    def metadata(self) -> LLMMetadata:
        return LLMMetadata(model_name="caller")

    @llm_completion_callback()
    def complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponse:
        return CompletionResponse(text=self.caller.ask([{"role": "user", "content": prompt}]))

    @llm_completion_callback()
    def stream_complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> Any:
        raise RuntimeError("No streaming")


class Finding(BaseEvaluator):
    """Passes a response the common admission accepts; its feedback is the finding."""

    def __init__(self, caller: Caller):
        self.caller = caller

    def _get_prompts(self) -> dict:
        return {}

    def _update_prompts(self, prompts_dict: dict) -> None:
        return None

    async def aevaluate(
        self,
        query: str | None = None,
        response: str | None = None,
        contexts: Any = None,
        **kwargs: Any,
    ) -> EvaluationResult:
        found = self.caller.finding(response or "")
        return EvaluationResult(
            query=query, response=response, passing=not found, feedback=found or "admitted"
        )


def llamaindex(job: dict, caller: Caller) -> str:
    model = Bridge(caller=caller)
    Settings.llm = model
    db: Any = Scoped(job["context"])
    embed: Any = NoEmbeddings()
    engine = NLSQLTableQueryEngine(
        sql_database=db,
        llm=model,
        tables=["release"],
        embed_model=embed,
        sql_only=True,
        synthesize_response=False,
    )
    answer = RetryQueryEngine(engine, Finding(caller), max_retries=caller.left - 1).query(job["question"])
    text = answer.response if isinstance(answer, Response) else None
    check(isinstance(text, str))
    return str(text)


def process(job: dict) -> dict:
    check(set(job) == {"arm", "context", "question", "calls"} and job["arm"] in ("langchain", "llamaindex"))
    check(type(job["calls"]) is int and 1 <= job["calls"] <= 3)
    caller = Caller(job["calls"])
    try:
        output = (langchain if job["arm"] == "langchain" else llamaindex)(job, caller)
    except OutputParserException:
        # The last completion stays refused: the caller decides it as it stands.
        return dict(output=caller.checked, error=None)
    except Exhausted as stop:
        return dict(output=None, error=str(stop))
    return dict(output=output, error=None)


def main() -> None:
    check({name: version(name) for name in PINS} == PINS)
    for line in sys.stdin:
        if line.strip():
            print(json.dumps({"result": process(json.loads(line))}, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
