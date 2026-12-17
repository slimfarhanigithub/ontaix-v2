# ADR 0010: Policy Engine

Status: Accepted, 2026-12-17.
Requirements: FR-DAT-13, FR-DAT-18, FR-DAT-21, FR-ASK-08, FR-GTW-03, FR-GTW-06, FR-AGT-04, FR-ACC-04, FR-GOV-07, NFR-SEC-01, NFR-SEC-04, NFR-SEC-05, S3.
Decisions: D-005, D-057, D-118, D-144, A-016.

## Context

People, BI exports, agents and applications must read through one policy engine that applies the live release, the role and the row filter, and logs the read (S3). Authorisation is Ontaix-native; OIDC is for authentication only (v1 ADR 0003, carried). Trino can decide access through a plugin, but one rule set must cover every route (docs/09 section 9, row "Access control in Trino", read 2026-11-25).

## Decision

### One Package

`packages/policy` is the single policy engine: permissions, row-level security, SQL validation, the plan check and limits (architecture section 3). It is embedded in the data plane (ADR 0007). There is no second path to data outside it (AGENTS.md section 7).

### Authorisation Model

Native groups, roles and scopes: organization, workspace, ontology, domain product. One permission function is used by every module (architecture section 11). Three sources of access, and no other:

1. a role on a scope;
2. an approved connection, which lets an item read what it is connected to (ADR 0001);
3. a published app, which gives its audience read access to the Live releases the app is connected to, inside the app only (ADR 0005).

A folder gives no access. Knowledge material is readable only with a role on its workspace. Role changes take effect at the next request (FR-ACC-04). Permissions of an agent contract are rows (`contract_permission`, `contract_agent`), so the engine checks them by lookup (architecture section 5).

### The Query Pipeline

Every query from any caller passes the same eight steps (architecture section 8):

```mermaid
flowchart LR
  p[1 Parse: one SELECT] --> r[2 Resolve against the caller's release catalog]
  r --> c[3 Permission and contract per concept and property]
  c --> f[4 Row filter in; restricted properties out]
  f --> pl[5 Plan]
  pl --> l[6 Limits]
  l --> e[7 Execute and stream]
  e --> lg[8 Log]
```

1. Parse with sqlglot; reject anything but one SELECT. A statement from the compiler arrives as a tree and is not parsed again.
2. Resolve every table and column against the release catalog of the caller; reject unknown ones. In a drafted query every join must be an approved relationship binding.
3. Check the caller's permission and contract for each concept and property.
4. Inject the row filter predicates. Remove the restricted properties the caller may not read; a statement that needs one is refused with its reason in business words (ADR 0017).
5. Plan, without running (ADR 0032).
6. Apply the limits of the data source (ADR 0007).
7. Execute and stream; never persist rows unless the organization policy allows a stated use (ADR 0016).
8. Log: caller, release, query hash, selection hash, plan summary, references, duration, row count, outcome.

Deny by default: every refusal carries a machine-readable reason (FR-GTW-03). Content read from documents, databases and agents never changes what a tool may do: permissions are checked on every call, whatever a model outputs (NFR-SEC-04).

### Tenancy

Every table carries `tenant_id` under row-level security in PostgreSQL, with least-privilege database roles (carried, v1 ADR 0017). Trino keeps each organization on its own catalogs.

### Where the Permission Function Lives

The permission function is one pure function in `packages/policy`. Given who asks, the permission and the scope, and the grants of the caller — roles on scopes, approved connections, published apps, restricted properties, row filters — it answers allowed or refused, with a machine-readable reason. It reads no database and calls no network. `apps/api`, `apps/gateway` and `apps/dataplane` import it, so the same answer is given whether the access ends in the data plane (a query) or not (an approval, the edit of an item). The `identity` and `workspaces` modules of the API load the grants; the gateway and the data plane receive them from the API with the caller's token. No module decides access with code of its own; architecture section 4 says the same.

## Consequences

- Ask in an app, exports, personal agents and the gateway get the same answer for the same caller (FR-GTW-06).
- The gate suite "Policy engine" (hostile SQL, multiple statements, unknown columns, scope escapes) runs against this package.
- Every caller has to resolve its release and its scope before it reaches the data plane.
