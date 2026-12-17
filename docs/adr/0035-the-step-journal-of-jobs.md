# ADR 0035: The Step Journal of Jobs

Status: Accepted, 2026-12-17.
Requirements: NFR-REL-03, FR-AGT-05, FR-ACT-06, FR-DFL-03, S4.
Decisions: D-022, D-065.

## Context

A job whose worker dies is resumed (ADR 0011). With leases alone, a resumed job starts again from its beginning: it would repeat a model call, which costs money and may give another answer, or an action, which would change a client system twice. A durable-execution library on PostgreSQL (DBOS Transact, MIT) was examined and not adopted for version 1; the journal brings the one property that was missing without a new dependency at the centre of the system (D-065; https://github.com/dbos-inc/dbos-transact-py, as cited in docs/09 section 9).

## Decision

### A Job Is a List of Named Steps

A job is a list of named steps. The result of each completed step is stored with the job in `job_step` (architecture section 10). A resumed job starts at the first step that has no result; the stored results of earlier steps are read, not computed again.

A model call or an action is always a step of its own, so it is never repeated (architecture section 10). A step is written only while its worker holds the lease (fencing, ADR 0011).

```mermaid
sequenceDiagram
  participant W1 as Worker 1
  participant PG as job, job_step
  participant W2 as Worker 2
  W1->>PG: step 1 done, result stored
  W1->>PG: step 2: model call, result stored
  W1--xW1: dies during step 3
  W2->>PG: claim job, new epoch
  W2->>PG: read results of steps 1 and 2
  W2->>PG: run step 3, then the rest
```

### Three Calls

`packages/jobs` hides the mechanism behind three calls (architecture section 10):

| Call | Does |
|---|---|
| enqueue | creates a job, with its idempotency key |
| step | runs a named step once and stores its result, or returns the stored result |
| schedule | creates or changes a schedule row |

A durable-execution library can replace the mechanism later without touching the callers.

## Consequences

- An action run is a job whose call to the target is one step: a restart never calls the target twice (ADR 0021, proof P5).
- A digest, a discovery or an agent run that is resumed never repeats a model call (NFR-REL-03; docs/09 section 5).

## Open Points

- `job_step` stores the result of each completed step. The kit does not say what a step result may hold when a step reads client data; no client row is stored by default (ADR 0016), so the contracts should state that a stored step result holds aggregates, keys or references only, through a line in `docs/07`.
