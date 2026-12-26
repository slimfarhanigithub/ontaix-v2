# Five-way wording study registration

22 December 2026 in Paris, before inference. Candidate d7cbcbc and its
[decision criteria](protocol.md) were frozen before wording was commissioned.
This comparison measures development performance on known business intents.
The original [blind results](../semantic-five/results.md) stand.

Three independent authors wrote five questions apiece from descriptions
of the intended report and release. An exact duplicate for the missing fact
on release 52 was returned to its author for replacement before registration.
All 15 final wordings passed the historical duplication check.
Separate review matched every release and index against the two independent
[original numerical references](../semantic-five/targets.json). They agree
on all 96 primary and 12 nonzero witness values. All three absent dependencies
are genuine. No question or repeat is discretionary after registration.

We retain the [frozen gap list](../semantic-five/gaps.json) for all five
applications. The matcher can reject valid synonyms. For example, on 52/4
it accepts “first technician dispatch” and “regional manager sign-off” but
rejects the possessive spelling “regional manager’s sign-off”. Interpret
a missed refusal accordingly and leave the score as registered.

## Request identities

[Requests](requests.json) record 90 positions and 60 distinct hashes.
Repeats must match the initial prompt. The Haystack and Pydantic AI
applications have identical wire prompts and distinct installed handlers.
The generation step rebuilds every prompt before any inference. No question
has a prefilled outcome. All applications use the same local model settings,
release, read controls, fixtures and scorer. The instructions and allowed
response formats differ by application.

| Application | Verified package versions | Largest request in bytes |
|---|---|---:|
| Ontaix | trial at d7cbcbc | 3,797 |
| LangChain | langchain-classic 1.1.0, langchain-core 1.9.5 | 4,800 |
| LlamaIndex | llama-index-core 0.14.26 | 4,753 |
| Haystack | haystack-ai 3.6.0 | 3,941 |
| Pydantic AI | pydantic-ai-slim 2.82.0 | 3,941 |

The [100-file manifest](inputs.json) covers the candidate inputs, source
paths, protocol and reference data. Read as UTF-8 with LF newlines.
The [study verifier](../../../../packages/engine/trial/role_study.py)
checks all three digests directly or through the sealed registration.

| File | SHA-256 |
|---|---|
| questions.json | `d1f4457ecd604cdca1f3580b00d36ff171b4c86928c17179336b7e0023a3f459` |
| requests.json | `e5381948e8097dc2841ebe1e7eafba46ccceac9aae4a824d3a9149f824f40af3` |
| inputs.json | `8b07eff326f30794f008e5474f34f904ade90a9c3e9c7cff57de2fa955750a93` |

Retain private per-position dispatch markers and captures on the trial
machine. Never repeat a sent position, including after an interruption.
Archive only decisions, authorized synthetic observations, metrics and
replay checks in this local checkout. No deployment or hosted inference.
