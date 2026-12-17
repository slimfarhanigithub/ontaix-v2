# Origin Of The Ontaix v1 Carry-Over

This folder holds the documents of Ontaix v1 as history. They are read-only: nobody edits them after the carry-over, and where they differ from the documents of `docs/`, the documents of `docs/` win.

## Source

| Fact | Value |
|---|---|
| Source folder | `C:\Users\Slim\source\Ontaix` |
| Source commit | `3c819e004bc69799d80768b271792eedf8c34aff` (2026-11-10) |
| State of the source | Clean working tree: the tracked files of that commit, nothing else |
| Carried on | 2026-12-17 |
| Files copied | 1,247 |

## What Was Copied And Where

- Every tracked file of the commit, at the same path, except the files below.
- `docs/**` of v1 went to `docs/v1/**`.
- `docs/design-system.md` of v1 went to `docs/v1/design-system.md` and to `docs/design-system.md`, where it stays the visual source of truth.

## What Was Not Copied

| File | Reason |
|---|---|
| `README.md` | The kit has its own |
| The rules file of v1 for coding tools | The kit has `AGENTS.md` |
| `docs/prompts/day-0-bootstrap.md` | The kit has its own prompts |
| `infra/scripts/ontaix-ci.env` | The CI identity is regenerated for `ontaix-v2` |

Nothing untracked was copied: no `.git/`, no `node_modules/`, no virtual environment, no cache, no `.env` file, no Terraform working folder, no test output. `apps/api/tests/private/` does not exist in the source folder, so nothing of it was copied.

The history of v1 is not carried. This repository starts its own.

## What Was Changed On Arrival

The rule of `AGENTS.md` section 6 was applied before the first commit.

| File | Change |
|---|---|
| `.gitignore` | Two lines that named the folder a coding tool keeps for itself were removed. The local exclude file covers them. |
| `.dockerignore` | Rewritten as an allow-list. |
| `docs/v1/decisions.md`, rows 172 and 180 | The name of the rules file of a coding tool became "the project rules file" (two places). |
| `docs/v1/adr/0017-organizations-and-sign-in.md`, line 18 | Same rewording (one place). |
| `docs/v1/adr/0019-design-system.md`, line 43 | Same rewording (one place). |

No sentence of `docs/v1/` said that a coding tool built a part of the product, so none was reworded for that reason. The names of language models and agent platforms stay where the code, the infrastructure, the evaluations and `reference/` hold them.
