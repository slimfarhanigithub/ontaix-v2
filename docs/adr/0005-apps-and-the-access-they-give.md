# ADR 0005: Apps and the Access They Give

Status: Accepted, 2026-12-17.
Requirements: FR-APP-01 to FR-APP-11, FR-USE-01 to FR-USE-06, FR-ASK-01, FR-AUD-01, S3.
Decisions: D-037, D-040, D-042, D-047, D-088, D-113, A-017, A-018.

## Context

What business users open is an app (D-037), as a report is published in Power BI. Business users never see a workspace and need no role on one (D-042). The audience of an app is the access the app gives, so the owner of the model must know it (D-047). Preview must not become a way to read what the Builder may not read (D-113).

## Decision

### Access

A published app is the third source of access (architecture section 11). It gives its audience read access to the Live releases the app is connected to, inside the app only. Row filters and restricted properties still apply to every person (FR-APP-05, ADR 0017). The audience needs no role on the workspace or on the ontologies.

### Tables

`app`, `app_version`, `app_audience`, `app_content`, `app_agent`, `app_usage` (architecture section 5, group Apps):

- A published version is immutable: content, audience and connections as they were at publication.
- `app.published_version_id` is what the area Apps reads. Unpublish clears it at once.
- A group of the audience has a status: requested, approved, removed. Only approved groups are published.
- An attached agent must be registered and connected to one of the app's ontologies (A-018).
- Usage is counts per day, never question text.

### From Draft to Published

```mermaid
flowchart LR
  create[Create: connections and audience requested] --> appr[Owners approve both]
  appr --> prev[Preview as a member]
  prev --> pub[Publish: checks, app_version, pointer in one transaction]
  pub --> draft[Later changes go to the draft]
  draft --> pub
```

1. A Builder creates the app and requests its connections and its audience. The Owners of the domain products concerned approve both: the request shows who will read through the app (FR-APP-11). When the Builder is an Owner of a connected domain product, the creation records the request and the approval together (D-088).
2. A group added later is a new request to the same Owners. A group removed loses the app at once.
3. Preview runs the app through the same path as Apps, with the rights and row filter of a chosen member applied on top of the Builder's own: it never shows what the Builder may not read. The audit names the Builder as actor and the member as subject (FR-APP-06, ADR 0015).
4. Publish checks that every connection and every group of the audience is approved and that at least one of the ontologies has a Live release. It writes an immutable `app_version` and moves `app.published_version_id` in one transaction (FR-APP-04).
5. An app reads the Live releases of its ontologies; a new release reaches it without republishing (FR-APP-08).

An app offers Ask, Metrics, the attached agents and their approvals, and the read-only model (A-017, FR-APP-03). It holds no free-design report or dashboard (D-040).

## Consequences

- Access stays explainable: a role, an approved connection, or a published app.
- The connection map can draw, for each app, the people it reaches (FR-WSP-07).
- The gate suite "Apps" proves that an app is visible to its audience and to nobody else, and that unpublish is immediate.

## Open Points

- Architecture section 5 gives an audience group the statuses requested, approved and removed. A connection has `refused` as well; the kit does not say what an audience request that an Owner refuses becomes.
