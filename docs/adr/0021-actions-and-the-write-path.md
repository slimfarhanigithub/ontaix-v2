# ADR 0021: Actions and the Write Path

Status: Accepted, 2026-12-17.
Requirements: FR-ACT-01 to FR-ACT-11, FR-AGT-02, FR-AGT-05, FR-GTW-05, NFR-SEC-09, NFR-PRV-01, S2, S3, S4.
Decisions: D-137, D-144, D-145, A-048.

## Context

Data sources are read-only by contract and by test. Without a way to write, the loop stops at a message and a person retypes the change in another system (D-137). A write to a client's production system is the highest risk the product carries: it must have one path, a narrow one, and it must happen exactly once.

## Decision

### One Path

A client system is changed only by the run of an action (S3, NFR-SEC-09). An action is an item (ADR 0001). Tables: `action`, `action_version`, `action_target`, `action_condition`, `action_permission`, `action_test_case`, `action_request`, `action_run` (architecture section 5, group Actions).

- **Definition.** An action names the concept it applies to, the transition it performs, from which state to which state, and the properties it sets (FR-ACT-01): up to twenty per record (A-048).
- **Target.** A target of its own, never a data source: a REST API call, or a signed webhook to the client's own automation tool (FR-ACT-02, D-145). The target holds the address and a reference to its service account in the secret store, with the smallest permission that serves the action. An action never writes by SQL.
- **Conditions.** The state the record must be in and the rules that must hold, checked at the request and again just before the run (FR-ACT-03).
- **Permissions.** The groups of people who may request it, and one switch that opens it to agents. For an agent the mode comes from its contract: Automatic, Requires approval (the default) or Not allowed (FR-ACT-04).

### The Flow

```mermaid
sequenceDiagram
  participant R as Person or agent
  participant A as actions service
  participant Ap as Approver
  participant W as Worker
  participant T as Target system
  R->>A: request: action, record
  A->>A: permissions, conditions, mode
  alt Not allowed or a condition fails
    A-->>R: refused with the reason
  else Requires approval
    A->>Ap: approval: current and new value read now
    Ap->>A: approve
  end
  A->>W: one action_run, unique per request
  W->>W: check conditions again; build payload from the definition
  W->>T: one call, one record, idempotency key
  T-->>W: result recorded
```

1. A person on the page of a record, or an agent through `request_action`, names an action and a record. Both follow one path (FR-ACT-09, architecture section 6.6).
2. Requires approval creates an `approval` (ADR 0013); the approver sees the current and the new value of each property, read at that moment and not stored (FR-ACT-05).
3. Approval, or the mode Automatic, creates one `action_run`. `action_run.request_id` is unique: exactly once.
4. The worker checks the conditions again, builds the payload from the action's definition, and calls the target with an idempotency key. No text written by a language model enters the payload (NFR-SEC-09). Retries after a technical failure: three, with a growing delay (A-048).
5. The result, succeeded or failed with the answer of the target, is recorded. At the next state check the new state is seen and logged (ADR 0020).

A request and a run hold the record key and the names of the properties, never their values (FR-ACT-05). Every request, approval, rejection, run and failure is audited (FR-ACT-11).

### Control

An action is Draft until it is submitted for approval; approved by its Owner and by the Owner of the domain product of its concept, it is Live (FR-ACT-08). An action that an agent may run in the mode Automatic needs a Governor. Test cases evaluate the conditions and permissions and never write; Preview shows the change on a chosen record without running it. Pause refuses every request with that reason; runs per day are limited, 200 by default (FR-ACT-10, A-048).

### Network

Egress to targets leaves from the worker only, through an allow-list per organization. The service accounts of targets are mounted only in the worker (architecture section 11).

## Consequences

- Proof P5 uses action runs: the target system of the test receives each change once, with its idempotency key.
- The threat model covers a forged approval, a replayed request, a target that answers twice and a target that is not the one registered (architecture section 11).
- The gateway has no tool that writes to the model; `request_action` is its only tool that leads to a change in a client system (FR-GTW-05).

## Open Points

- The kit says the payload is built "from the action's definition and the values a person saw" (NFR-SEC-09), and that the approver sees "the new value" of each property (FR-ACT-05). It does not say where a new value comes from: fixed in the definition, derived from the transition, or supplied with the request by a person or an agent. If an agent can supply values, the contracts must say how they are typed and bounded.
