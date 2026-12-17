# ADR 0001: Workspaces, Folders, Items and Connections

Status: Accepted, 2026-12-17.
Requirements: FR-WSP-01 to FR-WSP-09, FR-WSP-11 to FR-WSP-15, FR-DST-04, FR-AGT-18, FR-APP-11, S3. Stories: US-025 (upgrade, wave 0), the workspace stories of wave 1.
Decisions: D-034, D-035, D-042, D-043, D-047, D-048, D-049, D-073, D-083, D-088, D-135, D-137, D-138, D-143, D-177, A-016, A-021, A-038.

## Context

An organization arranges its work in workspaces, as in Power BI (D-034). A workspace holds items of nine types: data source, dataflow (version 1.1), dataset, knowledge, ontology, process, agent, action and app (FR-WSP-02). Items depend on each other, and access to client data and to the model must stay explainable. Access has three sources and no other: a role on a scope, an approved connection, a published app (architecture section 11). Folders must make a workspace easier to read without adding a second access model (D-049).

## Decision

### Workspace

A workspace belongs to one organization. An Administrator of the organization creates, renames and archives it (FR-WSP-01). Groups receive the role Administrator or Builder on a workspace; Owner stays a role on a domain product; Governor and Auditor stay organization-wide (FR-WSP-03, A-016). Creating a workspace creates its two groups, administrators and builders, with the creator in both (FR-WSP-15, D-073). An archived workspace is read-only, and its Live content keeps serving what is connected to it (FR-WSP-09).

### Item

The `workspaces` module owns what is common to every type: the `item` record (type, workspace, name, status, access) and the connections. Each type keeps its own module and tables (architecture section 4). An item has one workspace and one type; the type never changes (FR-WSP-11). Its name is unique for its type in the workspace, whatever its folder (FR-WSP-14).

An item's identifier is the identifier of its row in its type's table: an ontology's id is its item id. In the upgrade from v1 a company id becomes the ontology id and the item id, so no identifier changes (architecture section 5, D-043).

### Folder

A `folder` belongs to one workspace and has at most one parent, in the same workspace. The service limits the depth to five and refuses to delete a folder that is not empty (FR-WSP-12, A-021). `item.folder_id` is empty at the top level. A folder is only a place: no permission, connection or release rule reads it. Moving an item changes that one column and writes an audit entry (FR-WSP-13). Business users never see a folder.

### Connection

A `connection` links two items in an allowed direction (FR-WSP-05):

| From (the item that reads) | To (the item connected to) | Approved by |
|---|---|---|
| dataset | data source | an Administrator of the data source's workspace |
| ontology | knowledge item, dataset | an Administrator of their workspace |
| process, agent, app | ontology | the Owners of the domain products concerned |
| action | the ontology of its concept | the Owners of the domain products concerned |
| agent, app | action | the Owner of the action |
| agent | agent (task between agents) | the Owner of the receiving agent (FR-AGT-18, D-177) |

A connection carries its scope (domain products), its status and who asked and who decided. The statuses are `requested`, `approved`, `refused` and `removed`, plus `suspended` while one end is in the recycle bin (ADR 0018). A connection in any status but `approved` gives no access.

A Builder of the item that reads requests it; it can be asked from either end (D-083). Inside one workspace, a connection to knowledge, a data source or a dataset asked by a Builder of that workspace is approved at once and recorded. When the person who asks is an Owner of what is connected to and the four-eyes policy does not ask for another person, the request and the approval are one action, recorded as both (D-088). Every other connection waits for the owner of what is connected to. A connection can cross workspaces; nothing is copied (FR-WSP-06).

Every other module asks `workspaces` one question, "may this item use that one?", and never reads the connection tables itself.

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved: owner approves
  requested --> refused: owner refuses
  approved --> removed: removed, impact shown first
  approved --> suspended: one end deleted to the recycle bin
  suspended --> approved: item restored
  suspended --> removed: item purged
```

### Upgrade From v1

Each organization receives one workspace with its name; each v1 company becomes an ontology item in it (D-043). No right widens (A-038): roles map to the scopes that correspond to theirs, and the role of Builder on a workspace is given in wave 1.

## Consequences

- One access model with three sources. Folders add none.
- The connection check is one service call, which the policy engine and every module use.
- The connection map of the Catalog (FR-WSP-07) is a read of the connection table.
- Removing a connection shows its impact first (FR-WSP-06); the gate suite "Workspaces and connections" proves no read without an approved connection.

## Open Points

- Architecture section 5 (group Workspaces) lists the allowed directions as "ontology on knowledge or data source; app or agent on ontology". FR-WSP-05, D-143 and FR-DST-04 say an ontology reads through datasets only, and FR-WSP-05 and D-177 add process, action, dataset and agent-to-agent connections. This ADR follows FR-WSP-05; architecture section 5 needs the same list.
- Architecture section 5 approves at creation "a connection to knowledge or to a data source inside one workspace"; FR-WSP-05 adds datasets and requires that a Builder of that workspace asks. This ADR follows FR-WSP-05.
- The kit names the transition from `suspended` back to `approved` on restore (FR-WSP-18: "its connections as they were") but does not say what a suspended connection becomes at purge. `removed` is the only end status the kit offers; the contracts should confirm it.
