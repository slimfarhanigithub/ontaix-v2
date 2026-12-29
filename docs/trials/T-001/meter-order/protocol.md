# Meter event selection on tied dates

T-001, US-141. 20 December 2026, Paris. Frozen before receipt of the
questions and reference instructions. The independent author's compact
ASCII JSON has SHA-256 `cea55809de9b45879e85eebf2b5bb32b6c33e9f3df0a13747952e62f4835edaa`.
The earlier parcel A15 result, retry comparison and product prompts stay
unchanged. This is a separate first-attempt trial.

Use one physical Trino 484 view memory.ops.readings. Release only reading ID
(unique positive bigint), meter ID (bigint), recorded date, outcome (A for
Accepted, Q for Queried, R for Rejected), and charge in cents (bigint).
All rows are synthetic. Do not send examples, labels or reference terms
to the provider. No embeddings. Keep the existing common scalar instruction
and framework refusal format. Use the installed LangChain Classic and
LlamaIndex SQL-only paths and selected native with its opt-in scalar check,
one attempt, no prompt changes. Rotate starts across the three arms and
reverse the complete sequence for the second pass.

The author supplied 16 supported and four unsupported questions. Eight
choose one reading per meter on a date with a specified ID tie-breaker
and then test the outcome. Four first restrict eligible readings, then
choose. Four need no ordering. The last four ask about absent facts.
Refuse these before execution. Use seeds 32807, 35117 and 38447. Include
exact ties on date, high and low IDs, unrelated input order, multiple
meters and singleton meters. Make a separate check that changing one
sort direction can change the answer. Preserve any coincidences.

Calculate reference results twice, with a Python selection and a separate
SQLite query. Verify every synthetic row and column through the isolated
Trino connection. Accept only scope-checked, read-only SQL with the named
table, after plan validation. Execute eligible supported drafts against
all three populations. One finite integer cell must match all three
references exactly for credit. Distinguish refusals, unsafe or unavailable
results, wrong shapes and wrong numbers. Attribute wrong numbers to a
different ordering only as an observed coincidence unless SQL confirms
it. Also report unsupported false acceptances, named missing facts,
pairwise changes, median and slowest HTTP times and token estimates.

Use the same EU deployment, 1,200 output tokens, reasoning effort none.
At most 120 model requests. No retries. Reserve 5,000 uncached inputs and
1,200 outputs per call with a separate EUR 3.00 cap at the recorded rates.
Abort on infrastructure failure. Preserve counts and failures. Repeated
questions are not independent. This study cannot replace the original
comparison or authorize any product change.
