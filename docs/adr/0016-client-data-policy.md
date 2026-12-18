# ADR 0016: Client Data Policy

Status: Accepted, 2026-12-17.
Requirements: FR-DAT-14, FR-DAT-21, FR-CAP-07, FR-KNW-22, FR-RUL-04, FR-ACT-05, FR-MOD-26, FR-DFL-04, NFR-PRV-01, NFR-PRV-02, NFR-PRV-03, NFR-PRV-04, S1.
Decisions: D-006, D-018, D-019, D-139, D-168, A-009.

## Context

The product runs in the owner's environment and connects read-only to client production databases (D-006). Client rows are the client's, and a language model is an outside processor. What may be shown, stored or sent must be a decision of the organization, with safe defaults.

## Decision

### Nothing Stored by Default

No client row is stored by default (D-018, NFR-PRV-01). Results are streamed to the person and discarded. What is stored (architecture section 12):

| Stored | Where it comes from |
|---|---|
| The model and its definitions | people and approved proposals |
| Evidence text from capture | knowledge material and capture |
| Aggregates: counts, check results, process statistics, metric values | the data plane |
| Business keys of rule matches, hashable by policy | rule runs (FR-RUL-04) |
| Query hashes | every query |
| Hashed record keys, states and times | the state log (FR-MOD-26) |
| Record identifier and property names, never values | action requests and runs (FR-ACT-05) |

From version 1.1 a dataflow stores its output, only where the organization's data policy allows it (D-139, FR-DFL-04).

### The Organization's Data Policy

The data policy of each organization decides (FR-DAT-14):

| Setting | Values | Default |
|---|---|---|
| Show sample rows | off, masked, on | masked (architecture section 12) |
| Store sample rows as evidence | off, on with a retention | off |
| Send rows to a language model | off, on | off |
| Send column names and profiles to a language model | off, on | on |

The values and the profile of a restricted property never reach a language model, whatever the policy (FR-DAT-21, ADR 0017). A-009 assumes the pilot client accepts that column names and profiles reach a language model in the EU data zone.

### Language Models

Each language-model purpose declares the data categories it may send, and the model adapter enforces it (ADR 0034). A language model receives client content only in a deployment that processes data in the EU data zone and does not train on it (NFR-PRV-02, D-019). Prompts and raw answers are not stored; their hashes, token counts and purpose are (carried). A validated, structured result of a model may be stored, for a stated purpose and a stated retention in the data map: the drafts of an expansion, an extraction or an ontology import until a person turns them into proposals, a proposal and its evidence, and the intents and drafts of a parse (`teach_parse.model_output`, `learning_example.model_output`) while the organization's learning switch is on (ADR 0014). Validated means checked against the schema of its purpose and stripped of everything else; the text the model returned is never kept.

### Recordings and Retention

A recording that the platform transcribed is kept until every statement from it is approved, rejected or discarded, then deleted; the organization policy can shorten it (D-168, FR-KNW-22). Retention periods are settings, and purges run on schedule as jobs and are audited (NFR-PRV-04). The data map lists every category stored, where, for how long and why; it is generated from the schema into `docs/security/data-map.md` (NFR-PRV-03).

## Consequences

- The data plane's step 7 never persists rows unless the policy allows a stated use (ADR 0010).
- The data map is generated from the schema (NFR-PRV-03), so it changes with every schema change.
- The data policy is an organization setting and every change is audited (FR-ADM-01).
