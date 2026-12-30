# Typed clause development results

22 December 2026 in Paris. Candidate `05f808a` passed the
[development rule](protocol.md) for a new five-way study. **All
questions were available during development.** The previous blind
[0/15 and the four peer results](../paired-five/results.md) stand.
No new blind score, comparison or promotion follows from this screen.

| Bank | Exact calculations | Correct named refusals | Explicit ambiguity abstentions |
|---|---:|---:|---:|
| Previous paired questions | 12/12 | 3/3 | — |
| New development contrasts | 15/15 | 3/3 | 6/6 |
| Calendar repeats, excluded from totals | 3/3 | — | — |

Each calculation had to return eight exact results on authorized
synthetic data and a ninth on a separate nonzero witness. Three
original calculations would admit a constant zero on all eight
primary populations. The witnesses rule out that error here.
The model returned the same text on all three repeats. Every
calculation passed both Trino plans and every read matched its
independent references. Across 270 reads there were zero wrong
figures, planning failures or read errors. Across all twelve
non-numerical requests there were zero attempted answers, unresolved
attempts or reads. All six missing facts were identified correctly.

## What changed

The earlier application offered no viable calculation on the 12
paired numerical questions. The new reader can bind several clauses
together, check the business unit and present a proposed calculation.
The model agreed with the suggested measure on all 30 numerical
positions including repeats. A wrong suggestion could therefore
survive model review. All wordings were known and the same three
released schemas were reused. The constrained operations may still
miss new requests. A fresh test should measure how often a correct
choice is available before inference and how often the final answer
is correct across *all* questions, including unsupported ones.

## Measurement and reproduction

All 42 positions received one local Qwen3 4B Instruct 2507 Q4_K_M
response. Total inference took 1,260.44 seconds with 30,721 input
and 383 output tokens. Hosted cost EUR 0. Local electricity and
hardware costs were unmeasured.

| Stage | Observations | Median | p95 |
|---|---:|---:|---:|
| Inference | 42 | 29.51 s | 41.64 s |
| Decision including admission | 42 | 189.59 ms | 432.75 ms |
| Two plans and read, primary populations | 240 | 254.61 ms | 528.32 ms |
| Two plans and read, including witnesses | 270 | 244.07 ms | 518.86 ms |

Timings exclude startup, prompt preparation, fixture setup and
reference computation. Two collections from the private captures
produced identical [decisions](decisions.jsonl) apart from assessment
time. From `packages/engine` run `python -m trial.clause_replay` to
check the frozen requests, both sets of reference answers, authorized
populations, approved queries and 1,291 [events](observations.jsonl)
across 30 installations in isolated Trino 484. Keep the markers
and captures private. Never resend these positions.

Next, freeze the candidate and decision criteria before independent
authors supply new business questions for all five applications.
Preserve the same scope, one-call budget, final authorization and
two-plan validation. Require another independent confirmation of any
qualifying result. Production Ask, DAX execution and all five T-001
criteria remain unchanged.
