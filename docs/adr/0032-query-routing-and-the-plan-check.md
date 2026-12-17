# ADR 0032: Query Routing and the Plan Check

Status: Proposed, 2026-12-17. Waits for trial T-002, which measures, per connector, pass-through against Trino's own push-down on the conformance set, and decides the route by default for each connector, or single-source queries only.
Requirements: FR-DAT-18, FR-DAT-05, FR-DST-03, NFR-SEC-05, NFR-PRF-03, NFR-PRF-05, S3, S6.
Decisions: D-005, D-057, D-086, A-045.

## Context

Trino does not push every operation down to a data source: a calculation inside an aggregate is not pushed, and a join is pushed only inside one catalog. Without a plan it would pull rows out of a client's production database to do the work itself (D-057; https://trino.io/docs/current/optimizer/pushdown.html, as cited in docs/09 section 9, read 2026-11-25). A pass-through table function runs a native query whole in the data source for the main relational connectors (https://trino.io/blog/2022/07/22/polymorphic-table-functions, same citation).

## Decision

### Every Query Is Planned

Before a query runs, the data plane asks the federation layer for its plan, without running it (FR-DAT-18, step 5 of the pipeline in ADR 0010). The plan is logged with the query.

### Two Routes

| Query | Route |
|---|---|
| On one data source, built by the compiler | passed through whole, in the dialect of that data source, through Trino's pass-through table function; the data source does all the work and only the result travels |
| On one data source, drafted by the engine | Trino's own planner: only compiler statements are passed through |
| Across data sources | runs in Trino only when the plan shows its filters applied at each data source and the rows to move within the limit; otherwise refused with its reason |

```mermaid
flowchart TD
  q[Query reaches step 5] --> src{One data source?}
  src -->|yes| orig{Built by the compiler?}
  orig -->|yes| pt[Pass-through, source dialect]
  orig -->|no, drafted| tp[Trino planner]
  src -->|no| pl[Plan in Trino]
  pl --> ok{Filters at each source and rows to move within limit?}
  ok -->|yes| run[Run in Trino]
  ok -->|no| ref[Refused with reason]
```

The compiler writes the same tree in the federation dialect or in the dialect of one data source (ADR 0030).

### The Trial

Per connector, on the conformance set: equal results, rows moved, time, behaviour on tables of ten million rows, limits and cancellation (architecture section 8). It also confirms the SQL analytics endpoint of Microsoft Fabric through the SQL Server connector (A-045).

### Fallback

If federation fails the trial: direct connectors, single-source queries only, and cross-source questions refused with their reason (S6, D-005). In version 1 a concept takes its data from one data source in any case (D-086).

## Consequences

- The gate suite "Plan check" proves that a cross-source query whose plan would move more rows than the limit is refused before any row leaves a data source, and that a compiler statement reaches its source as one statement.
- Proof P4 requires identical metric values through each route to the data source.
- Heavy work stays in the client's platform (NFR-PRF-05).
