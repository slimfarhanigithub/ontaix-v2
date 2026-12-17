# ADR 0037: Module Boundaries Inside apps/api

Status: Accepted, 2026-12-17.
Requirements: FR-WSP-05, NFR-PRT-03, NFR-PRT-06, S3.
Decisions: D-002, D-035.

## Context

`apps/api` is one FastAPI process, carried from v1 and extended, and the only writer of the system of record (architecture section 3). Several builder roles work on it in parallel, each in its own area. v1 split its API into six modules, each owning its tables and reading another only through its public services (v1 ADR 0001). V2 has many more parts.

## Decision

### Rule

One package per module. A module exposes services and owns its tables. Modules talk through services, never through each other's repositories (architecture section 4).

### The Modules

The list and its descriptions are those of architecture section 4; a module that section 4 names without a description is marked "named only".

| Module | Owns |
|---|---|
| `identity` | users, groups, sign-in, SCIM provisioning, access requests, erasure |
| `organizations` | named only |
| `workspaces` | workspaces, folders, items, connections, the connection map, the recycle bin |
| `definitions` | the JSON definition of every item, its schemas, export, import, Git sync |
| `knowledge` | material, sessions, digest, statements and their versions, what each ontology made of them |
| `model` | ontologies, domain products, concepts and their homes, references, relationships, properties, states and transitions, deprecations |
| `proposals` | named only |
| `capture` | typed and spoken capture, ontology files |
| `data` | data sources, datasets, discovery orchestration, bindings, checks, drift, lineage, row-level security, restricted properties; dataflows in version 1.1 |
| `meaning` | rules, metrics |
| `processes` | the process item, its measures and deviations |
| `releases` | named only |
| `ask` | questions, answers, flags, records |
| `apps` | content, audience, versions, publishing, usage |
| `agents` | registry, contracts, triggers, runs, channels, personal agents, reviews |
| `actions` | definitions, targets, conditions, permissions, approvals, runs |
| `recommendations` | named only |
| `value` | named only |
| `audit` | named only |
| `admin` | named only |
| `notifications` | named only |

### One Question to Workspaces

`workspaces` owns what is common to the nine types: the item record (type, workspace, name, status, access) and the connections. Each type keeps its own module and tables. Every other module asks `workspaces` one question, "may this item use that one?", and never reads the connection tables itself.

```mermaid
flowchart LR
  apps[apps] -->|may this item use that one?| ws[workspaces]
  agents[agents] --> ws
  model[model] --> ws
  data[data] --> ws
  actions[actions] --> ws
  ws --> conn[(item, connection)]
```

### Outside apps/api

The gateway (`apps/gateway`), the worker (`apps/worker`) and the data plane (`apps/dataplane`) are separate deployables. Shared logic lives in `packages/` (policy, compiler, engine, connectors, jobs), never in a direct import across deployables (AGENTS.md section 4).

### Tables Without a Named Module

- `gap` and `gap_resolution` belong to `model`: a gap belongs to one ontology and its Owner resolves it. `statement_verdict` belongs to `knowledge`.
- `embedding` belongs to a `retrieval` module.
- `job`, `job_step` and `schedule` belong to `packages/jobs`, which every module calls and none reads directly.
- `item_definition`, `git_link` and `git_sync` belong to `definitions`.
- `approval`, `approval_event` and `channel` belong to an `approvals` module, which `actions` and `agents` both use.

Architecture section 4 lists these modules.

## Consequences

- A builder role works in its modules; a change to another module's tables goes through that module's services.
- The v1 `company` table becomes `ontology`, owned by `model` (architecture sections 4 and 5).
- Where a group of tables in architecture section 5 matches one module by name (Releases, Recommendations, Value, Audit), the schema contract assigns it to that module; the groups that match none are listed below.

## Open Points

- The carried v1 code in `apps/api/app/` is arranged by layer (`routers/`, `services/`, `repositories/`, `models/`), not one package per module. The kit does not say whether the carried code moves to one package per module in wave 0, or whether a module is a set of files across the layer folders.
