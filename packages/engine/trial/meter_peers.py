"""Run in the market comparison environment without credentials or SQL execution."""

from __future__ import annotations

import json
import sys
from importlib.metadata import version
from typing import Any

from langchain_classic.chains.sql_database.query import create_sql_query_chain
from langchain_core.runnables import RunnableLambda
from llama_index.core.indices.struct_store.sql_retriever import NLSQLRetriever


def check(condition: bool) -> None:
    if not condition:
        raise ValueError("Invalid trial input.")


def tell(packet: dict) -> None:
    print(json.dumps(packet), flush=True)


class Scoped:
    def __init__(self, context):
        self.context = context

    dialect = "trino"

    def get_single_table_info(self, name):
        check(name == "release")
        return self.context

    def get_table_info(self, **kwargs):
        return self.context


class NoEmbeddings:
    def get_query_embedding(self, *a):
        raise RuntimeError("No embeddings allowed")


class Chat:
    def __init__(self):
        self.raw = ""
        self.sent = False

    def call(self, messages: list[dict]) -> str:
        check(not self.sent)
        self.sent = True
        tell({"request": {"messages": messages}})
        response = json.loads(sys.stdin.readline())
        self.raw = response["text"] or ""
        return self.raw

    def predict(self, prompt, **kwargs):
        return self.call([{"role": "user", "content": prompt.format(**kwargs)}])

    def lang(self, prompt, stop=None):
        result = self.call([{"role": "user", "content": prompt.to_string()}])
        for mark in stop or []:
            result = result.partition(mark)[0]
        return result


def process(job: dict) -> dict:
    arm = job["arm"]
    check(arm in ("langchain", "llamaindex"))
    chat: Any = Chat()
    context = job["context"]
    db: Any = Scoped(context)
    embed: Any = NoEmbeddings()
    rec = {}
    prompt = job["question"]
    if arm == "langchain":
        llm: Any = RunnableLambda(chat.lang)
        answer = create_sql_query_chain(llm, db).invoke({"question": prompt})
    else:
        rg = NLSQLRetriever(sql_database=db, tables=["release"], llm=chat, embed_model=embed, sql_only=True)
        _, info = rg.retrieve_with_metadata(prompt)
        answer = info["result"]
    # Strip transport formatting only, and never turn mixed content into a refusal.
    text = answer.strip().removeprefix("SQLQuery:").strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.removeprefix("```sql").removeprefix("```").removesuffix("```").strip()
    if text.startswith("REFUSE:") and "SELECT" not in chat.raw.upper() and "SQLResult:" not in chat.raw:
        rec["gap"] = [text[7:].strip()]
    elif text:
        rec["sql"] = text.rstrip(";")
    else:
        rec["failed"] = "blank"
    check(chat.sent)
    return rec


if __name__ == "__main__":
    versions = {
        name: version(name)
        for name in ["llama-index-core", "langchain-classic", "langchain-core", "sqlglot", "trino"]
    }
    check(
        versions
        == {
            "llama-index-core": "0.14.26",
            "langchain-classic": "1.1.0",
            "langchain-core": "1.9.5",
            "sqlglot": "30.41.0",
            "trino": "0.341.0",
        }
    )
    for line in sys.stdin:
        tell(process(json.loads(line)))
