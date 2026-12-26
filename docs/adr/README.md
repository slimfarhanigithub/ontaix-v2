# Architecture Decision Records

The ADRs of Ontaix V2, listed in `docs/04-architecture.md` section 15. Each states the architecture as the kit (documents 00 to 12) fixes it; where the kit is silent or contradicts itself, the ADR says so under "Open Points". An ADR whose choice waits for a trial of wave 0 is Proposed and names the trial (`docs/07-decisions-and-assumptions.md` section 3). The ADRs of Ontaix v1 are history, in `docs/v1/adr/`.

| Number | Title | Status | Trial | Requirements |
|---|---|---|---|---|
| [0001](0001-workspaces-folders-items-and-connections.md) | Workspaces, folders, items and connections | Accepted | | FR-WSP-01 to FR-WSP-15, FR-DST-04, FR-AGT-18 |
| [0002](0002-the-parent-tree-of-concepts-without-a-company-root.md) | The parent tree of concepts without a company root | Accepted | | FR-MOD-08, FR-MOD-13, FR-MOD-16 |
| [0003](0003-the-home-of-a-concept-and-reuse-across-ontologies.md) | The home of a concept and reuse across ontologies | Accepted | | FR-MOD-17 to FR-MOD-19, FR-CAP-09, FR-APP-07 |
| [0004](0004-knowledge-and-its-digest.md) | Knowledge and its digest | Accepted | | FR-KNW-01 to FR-KNW-16, FR-CAP-03, FR-CAP-05 to FR-CAP-08 |
| [0005](0005-apps-and-the-access-they-give.md) | Apps and the access they give | Accepted | | FR-APP-01 to FR-APP-11, FR-USE-01 to FR-USE-06 |
| [0006](0006-personal-agents-as-stored-recipes.md) | Personal agents as stored recipes | Accepted | | FR-PAG-01 to FR-PAG-12 |
| [0007](0007-data-plane-and-trino.md) | Data plane and Trino | Proposed | T-002 | FR-DAT-01 to FR-DAT-05, FR-DAT-18, NFR-SEC-05 |
| [0008](0008-engine-adapter-and-trial.md) | Engine adapter and trial | Accepted | [T-001](../trials/T-001-engine.md#decision) · Native (D-186, L-124) | FR-DAT-06, FR-DAT-22, FR-ASK-02, NFR-PRT-02 |
| [0009](0009-release-model.md) | Release model | Accepted | | FR-REL-01 to FR-REL-10 |
| [0010](0010-policy-engine.md) | Policy engine | Accepted | | FR-DAT-13, FR-DAT-18, FR-GTW-03, FR-GTW-06, NFR-SEC-05 |
| [0011](0011-jobs-idempotency-and-the-outbox.md) | Jobs, idempotency and the outbox | Accepted | | NFR-REL-03, FR-AGT-05, FR-GTW-07 |
| [0012](0012-agent-identity.md) | Agent identity | Proposed | T-004 (verifies the two grants) | FR-GTW-02, FR-AGT-11, FR-AGT-12 |
| [0013](0013-approvals.md) | Approvals | Accepted | | FR-AGT-05, FR-USE-04, FR-USE-05, FR-ACT-05 |
| [0014](0014-recommendations-and-strength.md) | Recommendations and strength | Accepted | | FR-REC-01 to FR-REC-10 |
| [0015](0015-audit-chain-with-actor-and-subject.md) | Audit chain, with actor and subject | Accepted | | FR-AUD-01 to FR-AUD-04, FR-ACC-10 |
| [0016](0016-client-data-policy.md) | Client data policy | Accepted | | FR-DAT-14, NFR-PRV-01 to NFR-PRV-04 |
| [0017](0017-restricted-properties-and-the-scope-fingerprint-of-stored-results.md) | Restricted properties and the scope fingerprint of stored results | Accepted | | FR-DAT-21, FR-MET-08, FR-ASK-05, FR-APP-06 |
| [0018](0018-the-recycle-bin.md) | The recycle bin | Accepted | | FR-WSP-18 |
| [0019](0019-item-definitions-and-their-schemas.md) | Item definitions and their schemas | Accepted | | FR-WSP-20, FR-WSP-21, NFR-PRT-05 |
| [0020](0020-states-the-state-log-and-triggers.md) | States, the state log and triggers | Accepted | | FR-MOD-23 to FR-MOD-26, FR-AGT-16 |
| [0021](0021-actions-and-the-write-path.md) | Actions and the write path | Accepted | | FR-ACT-01 to FR-ACT-11, NFR-SEC-09 |
| [0022](0022-the-git-integration.md) | The Git integration | Accepted | | FR-WSP-22, FR-WSP-23 |
| [0023](0023-the-digest-in-its-fixed-order-the-checks-behind-a-confidence-and-the-conformance-job.md) | The digest in its fixed order, the checks behind a confidence and the conformance job | Accepted | | FR-KNW-17 to FR-KNW-24, FR-MOD-27, FR-VAL-08 |
| [0024](0024-tasks-between-agents-and-the-effective-access.md) | Tasks between agents and the effective access | Proposed | T-004 | FR-AGT-18, FR-GTW-10, FR-GTW-11 |
| [0025](0025-the-agent-card-and-its-store.md) | The agent card and its store | Proposed | T-004 | FR-AGT-19, FR-GTW-10, FR-GTW-11 |
| [0026](0026-deprecation.md) | Deprecation | Accepted | | FR-MOD-22 |
| [0027](0027-versions-of-published-interfaces.md) | Versions of published interfaces | Accepted | | NFR-PRT-03 |
| [0028](0028-erasure-by-opaque-identifiers.md) | Erasure by opaque identifiers | Accepted | | FR-ACC-10, FR-AUD-01 |
| [0029](0029-layout-system.md) | Layout system | Proposed | Review by the UX designer | FR-WSP-25, FR-WSP-19, NFR-UXA-01 |
| [0030](0030-the-compiler-and-the-grammar-of-a-selection.md) | The compiler and the grammar of a selection | Accepted | | FR-RUL-09, FR-MET-01, FR-MET-04, FR-ASK-12 |
| [0031](0031-the-four-steps-of-ask.md) | The four steps of Ask | Accepted | | FR-ASK-01 to FR-ASK-08, FR-APP-07 |
| [0032](0032-query-routing-and-the-plan-check.md) | Query routing and the plan check | Proposed | T-002 | FR-DAT-18, NFR-SEC-05 |
| [0033](0033-the-retrieval-index.md) | The retrieval index | Accepted | | FR-ASK-02, FR-MOD-18, FR-CAP-10 |
| [0034](0034-model-adapter-tiers-and-zones.md) | Model adapter, tiers and zones | Proposed | T-006 | NFR-PRV-02, NFR-PRT-01, FR-CAP-13 |
| [0035](0035-the-step-journal-of-jobs.md) | The step journal of jobs | Accepted | | NFR-REL-03 |
| [0036](0036-the-schema-contract-and-migrations.md) | The schema contract and migrations | Accepted | | NFR-PRT-03, NFR-REL-05 |
| [0037](0037-module-boundaries-inside-apps-api.md) | Module boundaries inside apps/api | Accepted | | NFR-PRT-03, NFR-PRT-06 |

## Template

```text
# ADR NNNN: Title In Title Case

Status: Accepted, YYYY-MM-DD.   (or)   Status: Proposed, YYYY-MM-DD. Waits for trial T-00x, which decides <what>.
Requirements: FR-..., NFR-..., S1 to S6 where relevant. Stories: US-... (optional)
Decisions: D-..., A-... (the rows of docs/07 it rests on)

## Context
## Decision
## Consequences
## Open Points   (only when there are some)
```

An ADR changes only through the architect and a line in `docs/07-decisions-and-assumptions.md`.
