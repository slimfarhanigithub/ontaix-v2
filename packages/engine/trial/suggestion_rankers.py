"""Network-free adapters for ordinal table review. Optional frameworks run outside the engine."""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from importlib.metadata import version
from typing import Any

from ontaix_engine.provider_json import decode_response

Complete = Callable[[dict], str]


def ordered(text: str) -> list[int]:
    value = decode_response(text)
    if isinstance(value, dict) and set(value) == {"ranked_document_ids"}:
        ids = value["ranked_document_ids"]
        if isinstance(ids, list) and all(type(i) is int for i in ids) and sorted(ids) == list(range(16)):
            return ids
    raise ValueError("Invalid permutation.")


def validate_choices(text: str) -> None:
    # Negative and zero document numbers could otherwise index from the end.
    seen = set()
    for line in text.strip().splitlines():
        match = re.fullmatch(r"Doc: *([1-9]|1[0-6]), *Relevance: *(10|[1-9])", line.strip())
        if not match or match[1] in seen:
            raise ValueError("Invalid choice.")
        seen.add(match[1])


def _langchain(docs: list[str], query: str, complete: Complete) -> list[int]:
    if (version("langchain-classic"), version("langchain-core")) != ("1.1.0", "1.9.5"):
        raise ValueError("Wrong comparator environment.")
    from langchain_classic.retrievers.document_compressors.listwise_rerank import LLMListwiseRerank
    from langchain_core.documents import Document
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.outputs import ChatResult
    from langchain_core.runnables import RunnableLambda

    class Transport(BaseChatModel):
        @property
        def _llm_type(self) -> str:
            return "ordinal-review"

        def _generate(self, *args: Any, **kwargs: Any) -> ChatResult:
            raise RuntimeError("Only structured output is available.")

        def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:
            def send(prompt: Any) -> Any:
                roles = {"human": "user", "system": "system"}
                messages = [dict(role=roles[m.type], content=m.content) for m in prompt.to_messages()]
                shape = schema.model_json_schema()
                shape["additionalProperties"] = False
                contract = dict(
                    type="json_schema", json_schema=dict(name="RankDocuments", strict=True, schema=shape)
                )
                answer = complete(dict(messages=messages, response_format=contract))
                return schema(ranked_document_ids=ordered(answer))

            return RunnableLambda(send)

    ranker = LLMListwiseRerank.from_llm(Transport(), top_n=16)
    selected = ranker.compress_documents([Document(page_content=d) for d in docs], query)
    return [docs.index(d.page_content) for d in selected]


def _llama(docs: list[str], query: str, complete: Complete) -> list[int]:
    if version("llama-index-core") != "0.14.26":
        raise ValueError("Wrong comparator environment.")
    from llama_index.core.llms import CompletionResponse, CustomLLM, LLMMetadata
    from llama_index.core.postprocessor import LLMRerank
    from llama_index.core.schema import NodeWithScore, TextNode

    request = complete

    class Transport(CustomLLM):
        @property
        def metadata(self) -> LLMMetadata:
            return LLMMetadata(context_window=16384, num_output=800, is_chat_model=False)

        def complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponse:
            answer = request(dict(messages=[dict(role="user", content=prompt)]))
            validate_choices(answer)
            return CompletionResponse(text=answer)

        def stream_complete(self, *args: Any, **kwargs: Any) -> Any:
            raise RuntimeError("No streaming.")

    ranker = LLMRerank(llm=Transport(), top_n=16, choice_batch_size=16)
    nodes = [NodeWithScore(node=TextNode(text=d)) for d in docs]
    selected = ranker.postprocess_nodes(nodes, query_str=query)
    return [docs.index(d.node.get_content()) for d in selected]


def rank(job: dict, complete: Complete) -> list[int]:
    docs, query = job["documents"], job["question"]
    if len(docs) != 16 or len(set(docs)) != 16:
        raise ValueError("Expected 16 different tables.")
    if job["arm"] == "langchain":
        return _langchain(docs, query, complete)
    if job["arm"] == "llamaindex":
        return _llama(docs, query, complete)
    if job["arm"] != "candidate":
        raise ValueError("Unknown study arm.")
    context = "\n".join(f"{i}. {d}" for i, d in enumerate(docs))
    messages = [
        dict(role="system", content=job["instruction"]),
        dict(role="user", content=f"{query}\n{context}"),
    ]
    return ordered(complete(dict(messages=messages, response_format=dict(type="json_object"))))


class _Prepared(Exception):
    pass


def _exchange(body: dict) -> str:
    print(json.dumps({"request": body}), flush=True)
    if sys.argv[1:] == ["--render"]:
        raise _Prepared()
    packet = decode_response(sys.stdin.readline())
    if not isinstance(packet, dict) or not isinstance(packet.get("text"), str):
        raise ValueError("No response.")
    return packet["text"]


def main() -> None:
    for line in sys.stdin:
        try:
            result = rank(decode_response(line), _exchange)
        except _Prepared:
            continue
        except Exception:
            # Never include raw provider or framework messages in a run artifact.
            print(json.dumps({"failure": True}), flush=True)
        else:
            print(json.dumps({"ids": result}), flush=True)


if __name__ == "__main__":
    main()
