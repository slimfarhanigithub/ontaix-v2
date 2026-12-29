# Five language frameworks with identical proposed answers

21 December 2026 in Paris. [Registration](protocol.md) and
[results](results.json) with [individual digests and timings](controls.jsonl).

All five classified all 382 cases as specified. They produced identical
compiled SQL or refusal details and matched every attempt flag. All 1,910
repeated classifications and final decisions matched. None of the 133
invalid or policy-blocked cases per path was admitted.

| Path | SQL | Refusal | Blocked | Invalid | Peak request bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ontaix native | 234 | 15 | 97 | 36 | 8,402 |
| LangChain | 234 | 15 | 97 | 36 | 7,842 |
| LlamaIndex | 234 | 15 | 97 | 36 | 7,795 |
| Haystack | 234 | 15 | 97 | 36 | 7,074 |
| Pydantic AI | 234 | 15 | 97 | 36 | 7,074 |

The [shared guard](../../../../packages/engine/trial/candidate_adapter.py)
and opt-in compiler decide admission after each handler. Inputs comprise
286 scripts, including 18 new conflicting and terminated answers, and
96 preserved proposals, 32 per original donor. The sealed bank omitted
six preflight skips and six discarded texts. Never infer their contents.
The retained proposals use a common representation. Each path saw
all 96. This comparison provides no evidence of model accuracy, data
execution results or framework superiority. Provider cost was zero.

## Why these additional frameworks

[Haystack's SQL examples](https://haystack.deepset.ai/blog/chatting-with-sql-databases-3-ways)
demonstrate a component pipeline. We used its prompt builder with the
[local generator](https://docs.haystack.deepset.ai/reference/generators-api)
in haystack-ai 3.6.0 under Apache-2.0. [Pydantic AI's SQL example](https://pydantic.dev/docs/ai/examples/data-analytics/sql-gen/)
illustrates a typed agent. We used a plain text output contract with
a [local function model](https://pydantic.dev/docs/ai/guides/testing/)
in pydantic-ai-slim 2.82.0 under MIT. This tests two independently
maintained systems with different orchestration patterns. Both have
identical prompt content by design. Neither used tools or a retry.
Both are custom configurations without production dependencies.
LangChain uses create_sql_query_chain and LlamaIndex uses NLSQLRetriever
in SQL-only mode. Every run used the installed Python libraries.

The initial reverse run launched new subprocesses for all four peers.
Native and the common guard shared a parent across the two directions.
A third reverse run in a new interpreter checked every non-timing
field for all five paths against the original archive. It adds
no new cases to the registered result. Batch times include startup.
Assessment times exclude the provider, database and question generation.
Do not rank end-to-end speed from these times.

## Verification

Run the offline archive checks from packages/engine.

```powershell
.venv/Scripts/python -B -m trial.framework_replay
.venv/Scripts/python -B -m pytest -q tests/test_framework_compare.py tests/test_framework_replay.py
```

For a new measurement, use the existing pinned comparison environment
and provide isolated interpreters for the additional packages. Use
`python -B -m trial.framework_compare --help` and supply the bank
digest from the registration. The output must be a new file.
