# ADR 0034: Model Adapter, Tiers and Zones

Status: Proposed, 2026-12-17. Waits for trial T-006, which decides which deployment that guarantees the EU data zone serves client content, or, if none passes, the owner's choice of another route (A-026).
Requirements: NFR-PRV-02, NFR-PRV-05, NFR-PRT-01, FR-CAP-13, FR-GOV-06, FR-DAT-14, FR-DAT-21, NFR-OPS-01, NFR-REL-04.
Decisions: D-019, D-066, D-067, D-069, D-070, A-026, A-009.

## Context

On 2026-11-25 the model of v1 decision 124 was offered in Microsoft Foundry on a global deployment only, and no model of its family there had an EU data zone (D-067; https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/claude-models-hosting-comparison, as cited in docs/09 section 9). Language models that receive client content must run in the EU data zone and must not train on it (NFR-PRV-02). The engine separates model roles for cost and speed (docs/09 section 4).

## Decision

### Purpose, Tier, Zone

Every call to a language model, speech or OCR passes through an adapter (architecture section 3, NFR-PRT-01). Each purpose declares (architecture section 12):

- **the data categories it may send**, which the adapter enforces against the organization's data policy (ADR 0016); the values and profile of a restricted property are never sent (ADR 0017);
- **its tier**: reasoning (drafting, selection, agent planning), fast (classification, rewriting a follow-up question) or embedding (the retrieval index).

Purposes: capture, digest, drafting of the structure of rules, metrics and processes, selection for Ask, mapping in discovery, drafting of queries, agent planning, wording of recommendations, and embedding.

The adapter chooses the deployment from the purpose and the data zone of the organization. The model that serves a zone is not fixed in code: it is decided by the evaluations of the test plan (NFR-PRV-02).

```mermaid
flowchart LR
  call[Call: purpose, organization, content] --> pol{Data categories allowed by purpose and policy?}
  pol -->|no| refuse[Refused]
  pol -->|yes| tier[Tier of the purpose]
  tier --> zone[Deployment allowed for the organization's zone]
  zone --> m[Model call]
  m --> rec[Hash, token counts, purpose, cost recorded]
```

### What Is Kept

Prompts and raw answers are not stored; their hashes, token counts and purpose are (carried). Usage is capped per organization and per month; when the cap is reached the step is skipped and the user is told (FR-CAP-13). Spans of model and agent calls follow one pinned version of the OpenTelemetry conventions for generative AI; nothing in audit, cost or the registry depends on them (D-070).

### Native Agents

Native agents run on Pydantic AI (MIT licence), which calls the gateway over MCP like any outside agent; its model calls pass through the same adapter. If the adapter cannot wrap them, the loop is written on the v1 clients instead, decided in the first days of wave 3. Single-shot drafting keeps the clients carried from v1 (D-066).

### The Trial

T-006 measures, on the v1 gold sets and the knowledge digest set, the deployments that can guarantee the EU data zone, with no regression against the model of v1 (test plan section 5). The global deployment of v1 decision 124 is not used for client organizations unless their policy accepts it (D-019). If none passes, the owner chooses: a second cloud contract for the model, another model family, or waiting; until then no client content reaches a global deployment (A-026).

## Consequences

- A change of model for a zone is configuration, not code.
- When the language model is unavailable, the functions that use it say so and the rest keeps working (NFR-REL-04).
- Where AI produced an answer, a draft or a message, a notice says so; "Drafted by AI" stays until a person approves (NFR-PRV-05, D-069).
