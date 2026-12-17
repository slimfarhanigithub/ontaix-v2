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

## Consequences

- An empty database and a v1 database reach the same schema through the same chain of revisions; the upgrade of a v1 database is a migration like any other.
- The data map of NFR-PRV-03, the isolation test of NFR-SEC-01 and the trace read the schema of `alembic upgrade head`, not `schema.sql`.
- The v1 rule "`contracts/schema.sql` always describes the current end state" (`docs/v1/contracts.md`) no longer applies; it stays in the v1 history.
- A later test can compare the schema produced by `alembic upgrade head` with the part of the target that a wave declared built. It is not written in wave 0, because no V2 table exists yet.
