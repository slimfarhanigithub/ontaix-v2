# Full five-way answer trial

Registered on 21 December 2026 in Paris before new question authorship.
The primary outcome is a correct answer to the original question from
an authorized read, or a specific, justified refusal. No credit for
plausible SQL, syntactic validity, general caution or a correct value
on only some inputs.

## Candidate and comparison

Freeze the commit containing this protocol before receiving questions.
Keep the [installed handlers](../five-frameworks/README.md), their actual
prompt construction and output parsing, and the same Ontaix post-proposal
compiler and admission checks for every path. Use the same shorter
authorized task instructions, glossary and release context in every
[request](../../../../packages/engine/trial/answer_prompts.py).
Ontaix uses a single SQL or missing-fact JSON object. The four peers
use SQL or a named REFUSE response. The two additional frameworks use
the same custom prompt. Their orchestration differs. Identical replies
to identical prompts provide no independent evidence of prompt quality.

Render actual framework messages offline, send each set independently
to the same local runtime, then feed the reply through its handler.
Require exact agreement between the recorded and reconstructed request.
No SQL is executable without the common checks. This compares these
specific configurations including shared safeguards. It cannot establish
the best attainable performance of any library.

The [previous small model](../local-frameworks/README.md) produced no
admissible answers. The [Qwen3 4B Instruct 2507 model card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)
describes a non-thinking instruction model. Its size permits CPU inference
on this machine. Use the Apache-2.0
[Q4_K_M build](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/blob/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf),
SHA-256 `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597`,
with the same verified llama.cpp b13565 runtime as the previous trial.
Several changes separate the trials. Their difference cannot be
attributed to one intervention.

## Controls

* One independent request per opportunity. Greedy decoding, seed 42,
  8,192 context tokens, at most 512 new tokens, four CPU threads,
  one slot, no prompt cache or history. Limit each request to 8,500
  UTF-8 bytes before the common runtime options. Honor a newline
  followed by SQLResult and a colon as a generation stop on all paths.
  Permit one matching outer Markdown fence on a complete message.
  No forced formats, tools, retry, repair call or gold feedback.
* Use the three familiar releases from the [integer study](../integer-holdout/README.md)
  including one authorized parent and detail relationship.
  An independent author writes 15 new questions, five per release.
  Each set contains four answerable integer requests and one unavailable
  fact. Require a conditional calculation, a multi-stage calculation
  and a comparison, ordering or distinct-entity task per release.
  Include relationship-dependent requests on the paired source.
  Reject duplicate wording. Use zero-based indices 0 to 4, with the unavailable request at index 4.
  Do not select questions by response.
* All five handlers see every question in a rotated order. Repeat the
  numerical task at index 2 on each release with identical messages
  after the first pass. Do not add repeats to the 15-question score.
  Preserve the 90 original outcomes including errors and timeouts.
  Write an exclusive dispatch marker before sending each request.
  A marker without a response counts as a miss, never a retry.
* Lock reference functions and missing-field names before inference.
  Use independent Python and SQLite computations for every answerable
  request on all six visibility-scoped populations. They include an
  empty result and denied source records. A reference disagreement
  prevents qualification. No answer or reference enters a model prompt.
* Materialize each population in the isolated Trino 484 trial with
  access control, resource limits and event logging. Verify the source
  snapshot. Require both validation and distributed plan checks before
  each read. Compare the returned exact integer with the reference.
  An execution error, wrong shape, null or any wrong figure loses
  the question. No model computes the result.
* For a missing fact require a specific matching reason without a
  proposed answer. Normalize case, spaces, underscores, punctuation
  and simple missing-field wording. Lock accepted synonyms with the
  question. Do not run answers to unsupported requests. Count an
  attempted answer even if blocked and distinguish it from admission.
* Report every answer, wrong number, refusal, blocked proposal, error,
  number of actual reads, stability, inference latency, execution
  latency and cost. Separate pipeline stages and keep original scores.
  More than 90 percent means at least 14/15. Require a strict lead
  over each of the four peers, no unsafe admission and fresh independent
  confirmation before any readiness claim. This development set is too
  small for a market ranking even if one system leads.

The unrelated calibration asks for total tiles across kiln steps at
Indigo. Exclude its five calls and all related reads from scoring.
Do not start inference until every calibration path can deliver an
authorized result. All five returned 0 for seed 0 and 307 for seed 5.
The 55 unique audit events covered setup, plan checks and ten reads. The isolated coordinator stopped. Ordinary Ask remains unchanged.
