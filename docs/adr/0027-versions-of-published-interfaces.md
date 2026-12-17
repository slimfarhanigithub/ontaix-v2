# ADR 0027: Versions of Published Interfaces

Status: Accepted, 2026-12-17.
Requirements: NFR-PRT-03, NFR-PRT-04, FR-MOD-22, FR-GTW-08. Stories: US-147.

## Context

NFR-PRT-03 makes the REST API, the MCP tools of the gateway, the webhooks and the SCIM endpoint published interfaces: a breaking change is a new version, and the previous one keeps working for at least six months, with a notice in each response. Architecture section 15 asks that every path carry its version.

The contract carried from v1 served every path under one base, `/api/v1`, written in the server address rather than in the paths. Its only client is the Studio, deployed with the API. V2 adds resource groups, and revises some v1 resources (companies become ontologies, the v1 settings become policies, the audit log gains its chain). Some v1 paths were described in the contract but never served by the API (connectors, sources, bindings, agents, users, groups, roles, scopes), because v1 removed those pages on 2026-10-11.

## Decision

### The Version Is the First Segment of Every Path

The server base is `/api`; every path starts with its version, `/v1/` or `/v2/`. The URLs the Studio calls do not change: `/api` + `/v1/companies` is the address it called before. A test fails any path without its version.

- `/v1/` holds the surface carried from v1, with its own rules.
- `/v2/` holds the resource groups of V2. A V2 path whose shape must break later becomes `/v3/...`; the V2 path stays served for six months.

### Deprecation

A v1 operation that a V2 operation replaces is marked `deprecated: true` and carries three fields that a test checks:

- `x-deprecated-since`: the planned date its replacement is served (the end of the wave that builds it);
- `x-sunset`: its end date, at least six months later;
- `x-replaced-by`: the replacing operation, or `none` with the reason when nothing replaces it (the Appearance page, D-090; the model language, D-131).

Every successful answer of a deprecated operation carries the `Deprecation` header (RFC 9745: a structured field date, `@` and seconds since 1970; it may be in the future) and the `Sunset` header (RFC 8594: an HTTP date), and a `Link` header naming the replacement. Both RFCs were read on 2026-12-17 at https://www.rfc-editor.org/rfc/rfc9745.html and https://www.rfc-editor.org/rfc/rfc8594.html.

The dates are estimates from the delivery plan (wave 1 ends in week 7, wave 2 in week 12, wave 4 in week 18, counted from 2026-12-17). A date moves later when its wave does; it never moves earlier, because a client may plan on it.

| Replacement served in | Deprecated since | Served until |
|---|---|---|
| Wave 1 | 2027-02-04 | 2027-08-31 |
| Wave 2 | 2027-03-11 | 2027-09-30 |
| Wave 4 | 2027-04-22 | 2027-10-31 |

### Paths Described but Never Served

The v1 paths of connectors, sources, bindings, agents, users, groups, roles and scopes were never served by the API and no client calls them. They leave the contract; V2 revises each of them as a V2 resource group. Removing a description of a path that never answered breaks no client.

### Wave of Each Operation

Every V2 operation names the wave that builds it (`x-wave`), the requirements it serves (`x-requirements`) and its permission (`x-ontaix-permission`) from the vocabulary declared once in the contract (`x-ontaix-permissions`). An operation of a later wave is an outline: its path and operation id are fixed now, its schemas are minimal and grow, additively, in its wave. Before its wave the API does not serve it: no page and no client may call it (AGENTS.md section 2).

### The Other Published Interfaces

- **Events** (`contracts/events.yaml`): the version 2 channels are marked `x-ontaix-since: v2` with their wave. A breaking change of a payload is a new event type; the old one is still emitted for six months.
- **MCP tools** (`contracts/mcp-tools.yaml`): the catalogue has its own semantic version. A breaking change is a new major version, served beside the previous one for six months, and every answer of the previous one carries the notice.
- **A2A** (`contracts/a2a.yaml`): the version of the protocol is negotiated by its own header; the gateway also accepts the earlier wire format during version 1 (D-182).
- **Item definitions** (`contracts/definitions/`): each schema is closed and versioned; the product keeps reading every version it published (ADR 0019).
- **SCIM**: its paths are under `/v2/scim/`, versioned like the rest of the REST API.

### Inside One Version

Inside one version only additive changes are allowed: a new path, a new optional field, a new event type, a new value in an enumeration that clients are told to tolerate. Removing or renaming a field, changing its type or making it required is breaking.

### Moving a Date

When a gate report moves a wave, the next contract change moves the dates of the operations whose replacement that wave serves. A date moves later, never earlier.

## Consequences

- One rule reads the version of any call from its address; the gateway and the ingress route by it.
- The Studio keeps calling `/api/v1/...` unchanged in wave 0 and moves to `/api/v2/...` resource group by resource group, before each end date.
- The authorisation matrix and the trace of US-147 read `x-ontaix-permission`, `x-wave` and `x-requirements` from the contract.
- `contracts/openapi.yaml` holds both versions in one file during version 1; a version is removed from it on its end date, by a contract change logged in `docs/07`.
