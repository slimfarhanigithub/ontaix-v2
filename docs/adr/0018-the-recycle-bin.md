# ADR 0018: The Recycle Bin

Status: Accepted, 2026-12-17.
Requirements: FR-WSP-18, FR-WSP-09, FR-APP-10, FR-ADM-01, FR-ADM-03, NFR-PRV-04, FR-AUD-01.
Decisions: D-122.

## Context

One click must never lose a model or an app (D-122). Microsoft Fabric keeps deleted items in a recycle bin of the workspace for 7 to 90 days set by the administrator (https://learn.microsoft.com/fabric/admin/item-recovery, as cited in docs/07 D-122 and docs/09 section 9).

## Decision

### Deletion Keeps the Row

A deleted item keeps its row with `deleted_at`, `deleted_by` and `purge_at` (architecture section 5, group Workspaces). The retention period is an organization setting: 30 days by default, between 7 and 90 (FR-WSP-18, FR-ADM-01).

- An item on which another item is still connected cannot be deleted; the page names what is connected to it (FR-WSP-18, FR-WSP-09).
- While the item is in the bin, every read path leaves it out: nothing reads it.
- Its own connections are suspended: their status becomes `suspended` (ADR 0001). A suspended connection gives no access.
- A deleted app leaves Apps at once. Unpublishing or deleting an app shows its audience and its usage first (FR-APP-10).

### Restore or Purge

An Administrator of the workspace restores the item within its period, with its folder, its connections as they were, its releases and its history; or deletes it for good. At `purge_at` a job purges it, with an audit entry (FR-WSP-18, NFR-PRV-04).

```mermaid
stateDiagram-v2
  [*] --> Active
  Active --> InBin: delete, nothing connected to it
  InBin --> Active: restore, connections approved again as they were
  InBin --> Purged: purge_at reached, or deleted for good
  Purged --> [*]
```

A deleted organization does not go to a recycle bin (FR-ADM-03).

## Consequences

- Every repository that reads items filters on `deleted_at`; the gate suite "Recycle bin" proves that a deleted item is unreadable by every read path at once.
- The purge is one job type of the worker, audited, and nothing else is purged with the item (test plan section 4).
- The event catalogue carries item deleted, restored and purged (architecture section 15).

## Open Points

- The kit does not say whether a workspace deleted under FR-WSP-09 goes to a recycle bin, nor what becomes of the releases and the live pointer of an ontology when it is purged.
