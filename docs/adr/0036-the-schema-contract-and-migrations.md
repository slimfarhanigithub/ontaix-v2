# ADR 0036: The Schema Contract and Migrations

Status: Accepted, 2026-12-17.
Requirements: NFR-PRT-03, NFR-PRT-04, NFR-REL-05, NFR-SEC-01. Stories: US-147.

## Context

In v1, `contracts/schema.sql` always described the current end state of the database. Alembic revision 0001 executes that file verbatim (the API image carries a copy, named by `ONTAIX_SCHEMA_SQL`), and every later revision, 0002 to 0015, is written to be idempotent, so that on a database that revision 0001 created from the current file it changes nothing.

That pattern holds only while every change is additive and keeps the names of the objects. V2 starts with a rename: `company` becomes `ontology` (architecture section 5), and later waves add many tables. If `schema.sql` followed the end state, revision 0001 would create `ontology` on an empty database, and revisions 0002 to 0015, which name `company`, would fail on it. Two sources of truth for one database also invite drift.

## Decision

### The Baseline Is Frozen

`contracts/schema.sql` is the baseline: the v1 end state at revision 0015. It is what revision 0001 executes, and it does not change again. A test holds the SHA-256 of the file (taken over LF line endings) and fails on any change. Revision 0001 and the image keep reading it as they do.

### Migrations Are the Only Way the Database Changes

Every change after the baseline is an Alembic revision under `apps/api/app/migrations/versions/`, numbered after 0015, written as expand, migrate, contract so that it deploys without downtime (NFR-REL-05). A revision that renames or drops something it no longer needs to be idempotent against the baseline: the chain is 0001 (the baseline), then 0002 to 0015 (idempotent, as in v1), then every V2 revision in order. The current schema of a database is what `alembic upgrade head` produces from an empty database.

### The Target Model Is a Contract of Its Own

`contracts/schema-target.sql` describes the tables the coming waves reach: in wave 0, the wave 1 target of architecture section 5. It is written as DDL on top of the baseline with `company` renamed `ontology`, so that it can be loaded and checked, but it is not executed by any migration. It is the contract the migrations of a wave implement: each table, column, constraint and policy a builder adds comes from it, and a difference is a contract change by the architect with a line in `docs/07`. A test checks that every table of the target carries `tenant_id` and has row-level security enabled (NFR-SEC-01).

When a wave's migrations have landed, the target of the next wave replaces the section of the file they implemented. The file always describes what is not built yet together with what is, so it stays one readable picture of the model.

### Ownership

The architect owns `schema.sql` (frozen) and `schema-target.sql`. A role that owns a module writes the migrations of its tables (for wave 0, the Back end (structure) role writes the revision that adds `workspace` and `item` and renames `company`); the architect reviews each against the target.

### The Upgrade of a v1 Database in Wave 0

Revisions 0016 to 0019 (expand, migrate, contract, then `idempotency_key`) bring a v1 database to workspaces. Where they differ from the target, the architect decided on 2026-12-18:

| Difference | Decision |
|---|---|
| `upgrade_report_entry` (A-038) | The target takes the table as built. It is read by `GET /v2/upgrade-report` (wave 0, `identity.manage`). An entry is never changed; the Administrator decides by changing the group's roles. |
| `concept_expansion.concept_id` nullable | The target follows: null when the ontology itself was expanded. |
| `concept_is_concept`, `concept_born_has_birth_action`, required domain product; `ontology` without `name` and `sub`, its id given by its item | The target follows (D-104): no row stands for the ontology, a concept with no parent is a top-level concept, every concept is in a domain product. |
| `created_by` of a workspace or an item no person made | The target makes `workspace.created_by`, `item.created_by` and `item.updated_by` nullable, and `item_definition.saved_by` nullable for the origin `upgrade` only. Null means that no person of the organization made the row: the upgrade, or the first workspace the operator gave a new organization in wave 0. No system user is created: a person that does not exist would be shown as one. |
| `workspace` without groups and archive; `item` without folder, owner group, creator, updater and recycle bin; removal of an ontology deletes its item row | The implementation reaches the target in wave 1. Its migration gives each existing workspace its two groups with no member, so no right widens; the Administrators of the organization add members. From wave 1 the removal of an ontology goes through the recycle bin, and its purge keeps the item row as a tombstone. |
| DTOs of `Workspace`, `Item`, `Ontology`, `DomainProductSummary`, `OntologyCreate` | The four operations served in wave 0 (`listWorkspaces`, `listOntologies`, `getOntology`, `createOntology`) are marked `x-wave: W0`; the properties that wave 1 brings carry `x-wave: W1`, and an answer leaves them out until then. `Item.family` and `Item.folderPath` are served in wave 0: the family follows from the type, and the path is empty while no folder exists. |
| `/v1/companies` still lists the starter vocabulary and the root cell | The contract follows D-104 and D-105: `start` is `one_cell` only, `proposals` is always empty, and `rootId` is the root handle, equal to the company id and never stored. |
| `GET /v2/upgrade-report` had no contract | Added, as a page of `UpgradeReportEntry`. The scope reads `ontology` or `domain`, and the group is a `GroupRef`. |

## Consequences

- An empty database and a v1 database reach the same schema through the same chain of revisions; the upgrade of a v1 database is a migration like any other.
- The data map of NFR-PRV-03 is generated by `tools/data_map.py` from the contracts, `contracts/schema.sql` with `contracts/schema-target.sql` applied on top of it, so it describes every table and column the target reaches. `apps/api/tests/test_head_schema_against_target.py` proves that every column of the database at `alembic upgrade head` is in the target with the same type, so the map covers the database as it runs. The isolation test of NFR-SEC-01 and the trace read the schema of `alembic upgrade head`.
- The v1 rule "`contracts/schema.sql` always describes the current end state" (`docs/v1/contracts.md`) no longer applies; it stays in the v1 history.
- `apps/api/tests/test_head_schema_against_target.py` compares the schema produced by `alembic upgrade head` with the target.
