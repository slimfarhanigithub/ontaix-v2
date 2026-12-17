# ADR 0008: Engine Adapter and Trial

Status: Proposed, 2026-12-17. Waits for trial T-001, which decides whether NVIDIA Auto Ontology is kept as the engine. If a criterion fails, the owner decides between keep and fix, discovery only, or the native implementation (D-186), and this ADR records his decision.
Requirements: FR-DAT-06, FR-DAT-22, FR-ASK-02, NFR-PRT-02, NFR-SEC-01, NFR-SEC-05, NFR-SEC-08, NFR-REL-04, S2, S3.
Decisions: D-004, D-056, D-161, D-186, D-028.

## Context

The discovery and query engine was first judged from its documentation only, so it must be replaceable (D-004). The engine drafts bindings and the third step of Ask; it must never become a second path to client data or run SQL of its own. The owner ruled that the engine leaves only by his word (D-186).

## Decision

### Our Own Interface

`packages/engine` defines our interface; the API never depends on a vendor's API (architecture section 7):

| Operation | Returns |
|---|---|
| `discover(scope)` | candidates for bindings, joins and new concepts |
| `draft_query(question, catalog)` | SQL text, the elements it used, a confidence |
| `check_answerable(question, catalog)` | answerable, or the missing elements |
| `snapshot()` / `restore(snapshot)` | the engine's model, for pinning in a release |
| `health()` | availability |

### Two Implementations

1. **NVIDIA Auto Ontology** (Apache-2.0), one instance and one store per organization, on the private network of the data plane, reading data sources only through Trino (ADR 0007). We use its discovery and its query drafting. We never expose its own execution path: the SQL it drafts is validated and executed by the data plane (ADR 0032).
2. **Native**: metadata and profiles from the data plane, mapping and SQL drafting by a language model given the catalog, validated by the parser. It is also the "without the model" baseline when given the raw schema only. It is built whatever the outcome of T-001.

The engine is used for discovery (architecture section 6.2), the drafted path of Ask (ADR 0031, step three) and `check_answerable`. Rules, metrics, breakdowns and personal agents never pass through it: their SQL comes from the compiler (ADR 0030).

Gaps we cover ourselves whatever the outcome: release versions, row-level security, authentication of the engine's internal services, and pinning of joins (its snapshot is stored in the release).

### The Trial

On the reference data, keep the NVIDIA engine if all hold (architecture section 7):

| Criterion | Measure |
|---|---|
| Discovery | finds at least 90% of the planted bindings |
| Drafting | its drafted SQL beats the native implementation on the question set |
| Federation | it runs against Trino |
| Load | its load on a data source stays within the query limits |
| Confinement | it returns SQL without executing it, or its execution can be confined |

When a criterion fails, the team does not decide. The orchestrator sends the owner the trial report, each criterion with its measure and its run, with the options (keep and fix, discovery only, native implementation) and its advice. Discovery only also needs his approval (D-186). The work that does not depend on the engine continues meanwhile.

```mermaid
flowchart TD
  t[T-001 on the reference data] --> ok{All criteria hold?}
  ok -->|yes| keep[Keep NVIDIA engine; record in this ADR]
  ok -->|no| rep[Trial report to the owner with options and advice]
  rep --> own[Owner decides; recorded in this ADR]
```

## Consequences

- The API and the Studio do not change when the engine is replaced (NFR-PRT-02).
- One engine release per organization is created by a platform job when the organization connects its first data source (architecture section 13); NFR-SEC-01 isolation holds per organization.
- Its Apache-2.0 notice ships in the bill of materials (NFR-SEC-08).
- When the engine is unavailable, the functions that use it say so and the rest keeps working (NFR-REL-04).

## Owner's Decision

Not yet taken. Recorded here after T-001.

## Open Points

- The T-001 criterion counts "at least 90% of the planted bindings". Proof P1 (test plan section 4) asks 90% of planted concept bindings and 85% of property bindings. The trial report should state which measure it applies.
