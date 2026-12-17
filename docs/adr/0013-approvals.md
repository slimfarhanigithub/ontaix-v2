# ADR 0013: Approvals

Status: Accepted, 2026-12-17.
Requirements: FR-AGT-05, FR-USE-04, FR-USE-05, FR-ACT-05, FR-ACT-06, FR-ACT-11, FR-AGT-18, FR-GOV-08, NFR-REL-03, S4.
Decisions: D-003, D-063, D-126, D-177.

## Context

An action requested in the mode Requires approval must wait for a person, survive a restart, and run exactly once after approval (FR-AGT-05). Apollo showed approvals held as durable state (D-003, an idea only). An approver must see what will change, read at that moment, and must be able to decide from the web app, an email or a phone (FR-USE-04).

This ADR covers the approval of a requested action. The approval of model proposals, connections, releases and contracts follows the proposal queue and the release flow (ADR 0009) and is not changed here.

## Decision

### Tables

`approval`, `approval_event`, `channel` (architecture section 5, group Approvals). An approval belongs to one requested action. Its statuses are durable: requested, waiting, approved, rejected, expired, executed, failed. Every request, approval, rejection, run and failure is audited (FR-ACT-11). A channel carries messages only and is addressed by identifier.

```mermaid
flowchart LR
  req[request_action or a person's request] --> chk{Permissions, conditions, mode}
  chk -->|Not allowed| ref[Refused with reason]
  chk -->|Requires approval| ap[approval created; run stops; approver notified]
  chk -->|Automatic| run[one action_run]
  ap -->|approved| run
```

### What the Approver Sees

The approver sees, for each property, the current value and the new value, read at that moment and not stored. The approval and the audit keep the record identifier and the names of the properties only (FR-ACT-05). An approval button states its effect, and a decision says how many records it touches and whether it can be undone (D-063).

### Where It Is Given

In the web app, from a signed link in an email, and on a phone (FR-USE-04). The approver may approve, reject with a reason, or ask for more. An approval not given within the contract's delay escalates to the next approver and is shown as escalated (FR-USE-05). When the owner group has no active member, the approvals go to the Governors (FR-GOV-08, D-126).

### Exactly Once

An approval is stored before it is acknowledged. Approval, or the mode Automatic, creates one `action_run`, unique per request; the worker runs it as a job with a lease and a step journal (ADR 0011, ADR 0035), so a restart never runs it twice (ADR 0021).

## Consequences

- Proof P5 kills services at five points of an approval's life and expects exactly one execution, consistent statuses and a complete audit trail.
- An approval can be listed in the Inbox and in Monitor › Approvals from one table.

## Open Points

- Architecture section 5 says an approval belongs to one requested action. Architecture section 6.6c and FR-AGT-18 say a task between agents in the mode Requires approval also creates an `approval` that shows the receiver and the text. The kit does not say whether `approval` gains a second subject (a task) or a task approval lives elsewhere. ADR 0024 depends on it.
- FR-USE-05 says an escalated approval "is shown as escalated", but escalated is not one of the seven statuses. The kit does not say whether escalation is a status or an event of an approval that stays waiting.
- The kit does not say how the link in an email is signed or how long it is valid.
