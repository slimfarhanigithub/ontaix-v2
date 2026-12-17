# ADR 0011: Jobs, Idempotency and the Outbox

Status: Accepted, 2026-12-17.
Requirements: NFR-REL-03, FR-AGT-05, FR-ACT-06, FR-GTW-07, FR-DFL-03, S4.
Decisions: D-003, D-022, D-064, D-065.

## Context

A proposal, an approval, a release and a requested action are stored before they are acknowledged, survive a restart, and are applied exactly once (S4). Background work (digest, discovery, checks, runs, replays, measurements, Git sync, purges) must survive the death of a worker. Fewer moving parts were preferred: jobs, schedules and the outbox live in PostgreSQL, with no message broker in version 1 (D-022). v1's extraction runner already proved the lease pattern. ADR 0035 fixes the step journal inside a job.

## Decision

### Jobs With Leases

Jobs live in PostgreSQL (`job`, `job_step`, `schedule`; architecture section 5, group Jobs). A worker claims a job with `FOR UPDATE SKIP LOCKED`, takes a lease with an epoch (owner, epoch, until), renews it, and writes only while it holds the lease (fencing), as v1's extraction runner does. A job whose worker dies is resumed. A job has its attempts and an idempotency key.

### Schedules

Schedules are rows. One scheduler holds a PostgreSQL advisory lock, so only one instance enqueues scheduled jobs at a time.

### Idempotency

Every job and every mutating API call from agents carries an idempotency key (architecture section 10). An action run is unique per request (`action_run.request_id` unique) and calls its target with an idempotency key (ADR 0021).

### Outbox

A status change writes an outbox row in the same transaction. The outbox feeds the WebSocket of the Studio (carried), notifications, and the gateway event stream. An event never exists without its state change, and a state change never exists without its event (v1 ADR 0005, carried). Agents receive events by a signed webhook they registered or by `get_events` with a cursor; the gateway keeps no long-lived connection (D-064).

```mermaid
sequenceDiagram
  participant C as Caller
  participant API as apps/api
  participant PG as PostgreSQL
  participant W as Worker
  C->>API: request with idempotency key
  API->>PG: BEGIN state change, audit, outbox row, job row COMMIT
  API-->>C: acknowledged after commit
  W->>PG: claim job FOR UPDATE SKIP LOCKED, lease with epoch
  W->>PG: write only while the lease holds
  PG-->>API: outbox rows feed WebSocket, notifications, gateway events
```

### One Package

`packages/jobs` hides the mechanism behind three calls, enqueue, step and schedule, so that a durable-execution library can replace it later without touching the callers (architecture section 10). DBOS Transact was examined and not adopted for version 1 (D-065).

## Consequences

- No new infrastructure: PostgreSQL holds the system of record, the queue and the outbox.
- Proof P5 (durable approvals) kills services at five points of an approval's life and expects exactly one execution each.
- Job backlog is a dashboard and an alert of NFR-OPS-01.

## Open Points

- D-022 says no message broker in version 1, and architecture section 10 says the outbox feeds the WebSocket (carried). The carried v1 code publishes the outbox to NATS JetStream through a relay (v1 ADR 0005; the comment on the `outbox` table in `apps/api/app/migrations/versions/0005_expansion_and_document_extraction.py`; `contracts/events.yaml`, `info.description`). The kit does not say whether NATS is removed in V2 or kept as the internal relay of the WebSocket.
- Architecture section 10 requires idempotency keys on mutating calls from agents. NFR-REL-03 requires them on mutating calls from agents and from the Studio. This ADR records the architecture; the contracts should follow NFR-REL-03 unless `docs/07` says otherwise.
