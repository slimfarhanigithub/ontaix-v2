# ADR 0008: Engine Adapter and Trial

Status: Accepted, 2026-12-19. Proposed 2026-12-17.
Requirements: FR-DAT-06, FR-DAT-22, FR-ASK-02, NFR-PRT-02, NFR-SEC-01, NFR-SEC-05, NFR-SEC-08, NFR-REL-04, S2, S3.
Decisions: D-004, D-028, D-056, D-161, D-186, L-092, L-124.

## Context

Ontaix needs to link business terms to physical data, refuse questions the release
cannot answer and check drafted SQL before execution. A wrong answer about missing
data can look like a real zero. A faster response cannot compensate for that error.
The engine must remain replaceable without changing the Studio or the API.

## Decision

**Use the native engine for discovery, query drafting and `check_answerable`.**
Keep the NVIDIA Auto Ontology adapter available for explicit comparisons.
There is no automatic switch to NVIDIA if a request fails.

On 19 December 2026, after the [trial report and recommendation](../trials/T-001-engine.md#decision),
the owner delegated this choice under D-186. [L-124](../07-decisions-and-assumptions.md#4-log)
records the outcome. Future changes of engine still require the owner's approval.
This decision selects an implementation for V2. It does not certify production readiness.

### Evidence

[T-001](../trials/T-001-engine.md#summary) tested NVIDIA Auto Ontology at
`a8bc7cc` against native on four Trino catalogs and 147 synthetic tables.
The five retention criteria were set before the comparison. Two failed.

| Criterion | Primary result | Consequence |
|---|---|---|
| Discovery | [Native](../trials/T-001/discovery-native.json) grounded 21/21 concepts, 77/77 properties and 17/17 relationships. [NVIDIA](../trials/T-001/discovery-nvidia.json) grounded 15/21, 42/77 and 12/17. Exact defect counts were 5/6 and 0/6 respectively. | Native was stronger on the named scope. Neither met P1. |
| Drafting | [Native](../trials/T-001/drafting-native.json) scored 14/15. [NVIDIA](../trials/T-001/drafting-nvidia.json) scored 12/15. Both answered 12/13 answerable questions correctly. Only native refused both questions missing evidence. | NVIDIA had to beat native. The difference in totals came from refusals. |
| Federation | Both used Trino. Native found all three planted cross-catalog relationships. The tested NVIDIA connector bound one catalog per connection and missed all three. | A working connection alone did not establish cross-source coverage. |
| Load | [Discovery records](../trials/T-001/load.json) show 269 native discovery queries overall and 1,027 NVIDIA discovery queries on ERP alone. Source timeout and concurrency checks passed. | The trial set no default daily or row budget. There is no verdict on those limits. |
| Confinement | Native planned its 12 drafts without executing them. NVIDIA executed queries before the outer checks. [Trino rules](../trials/T-001/confinement-rules.json) denied all seven disallowed attempts. | NVIDIA met this criterion through confinement. Native lets the data plane check the draft first. |

### Alternatives and limits

- **Keep and fix NVIDIA.** It built a first ontology without a list of business concepts
  and was faster on the 15 questions. Median recorded time was 10.2 seconds for NVIDIA
  and 19.9 for native. Keeping it would still require addressing grounding, missing-data
  responses and execution before the data plane can inspect the draft.
- **Use NVIDIA for discovery only.** This would retain its data-only start and require
  a second service. Its own retrieval linked 57 of 98 requested bindings correctly.
  Having an attribute somewhere in the generated model did not identify its meaning.
- **Use native.** The selected implementation matched all 98 requested bindings and
  kept draft execution separate. It received named concepts, properties and relationships.
  NVIDIA inferred its ontology. Native drafted against the approved reference catalog
  with default reasoning. NVIDIA used its own model with reasoning disabled for tool
  calls. The trial compares these configurations, with no claim of market leadership.

## Consequences

### Interface and boundaries

When the API integrates with the engine, it must depend on the `Engine` protocol
in `packages/engine` (NFR-PRT-02).

| Operation | Returns |
|---|---|
| `discover(scope)` | candidates for bindings, joins and new concepts |
| `draft_query(question, catalog)` | SQL and its references, or a refusal |
| `check_answerable(question, catalog)` | answerability and missing elements |
| `snapshot()` / `restore(snapshot)` | an engine-specific release snapshot |
| `health()` | engine availability |

Discovery consumes scoped metadata and profiles. A person approves proposals.
For step three of Ask, the release defines visible bindings and permitted joins.
The data plane owns the policy check, planning, execution and read log (ADR 0032).
Rules, metrics, breakdowns and personal agents use the compiler (ADR 0030).
If the engine is unavailable, affected operations report that state (NFR-REL-04).

## Open Points

- Native missed one mismatched join type, raised 109 other findings of unmeasured
  precision and incorrectly refused Q10. Repeat the full discovery proof on fresh
  data. A later successful probe leaves the original P1 failure intact.
- Demonstrate dataset-only discovery, including properties, relationships and
  state lists, independently of the named-scope result (FR-DAT-22).
- The native snapshot is stateless. The release must pin bindings and joins.
  API integration and per-organization engine store isolation remain W1 work
  under US-032 and L-092.
- Run the 60-question W3 proof in the apps, with three wordings per question.
  Check all ten required refusals and the separation between certified, compiled
  and drafted answers. Keep any engine-only comparison separate from P2.
  Match context, reasoning settings and budgets where possible and record deviations.
- Keep the software bill of materials and required third-party notices, including
  NVIDIA's Apache-2.0 notice, in each release (NFR-SEC-08).
