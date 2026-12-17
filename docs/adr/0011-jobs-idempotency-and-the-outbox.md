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

### No Message Broker

The outbox stays in PostgreSQL and is its own delivery mechanism, as D-022 says: the WebSocket hub, the notifications and the gateway event stream read outbox rows by tenant sequence, woken by `LISTEN`/`NOTIFY`, and each keeps its own cursor. There is no NATS in V2. Nothing in the carried code or infrastructure runs NATS; it remains only as text: the `servers.nats` entry, the subject wording and the header names of `contracts/events.yaml`, and the comment on the `outbox` table of migration 0005. The event names `ontaix.{tenantId}.{aggregate}.{action}` stay as the names of event types. The contract text leaves in wave 1, with the first version 2 events, by a contract change; the comment changes with the first migration that touches the `outbox` table.

Idempotency keys follow NFR-REL-03: every mutating call of the Studio and of agents carries one (`contracts/openapi.yaml`, `IdempotencyKey`), except the sign-in operations, which are single-use by their token.

## Consequences

- No new infrastructure: PostgreSQL holds the system of record, the queue and the outbox.
- Proof P5 (durable approvals) kills services at five points of an approval's life and expects exactly one execution each.
- Job backlog is a dashboard and an alert of NFR-OPS-01.
