# Status

Updated 2026-12-17.

## Wave

W0, Foundations. Started 2026-12-17.

## Finished

| Step | What | Evidence |
|---|---|---|
| 1 | Tools and sign-ins: git 2.55, gh (signed in), az (signed in, subscription Microsoft Azure Sponsorship), node 24.15, pnpm 9.12, uv 0.12.12; Docker Desktop installed, its engine started | Local check, 2026-12-17 |
| 2 | v1 carried over from commit `3c819e0`: 1,247 files | `docs/v1/ORIGIN.md` |
| 2 | v1 suites, local run on Windows: Studio vitest 639 passed; API pytest 1,130 passed and 2 skipped by design (one Linux-only, one needs a live model endpoint); gateway 1 passed; connectors 2 passed; ruff clean on all three | Local run, 2026-12-17 |
| 2 | v1 screenshot suite, local run on Windows against the win32 baselines: 86 of 86. Five scenes of the demo animation timed out at their 180 s limit in the full run (`clock.runFor`), then passed in a run of their own, 57 s to 1.8 min each; v1's CI passed them on Linux at the origin commit (run 42917795512 of the v1 repository) | Local run, 2026-12-17 |
| 2 | v1 end-to-end suite, local run: 3 of 3 | Local run, 2026-12-17 |
| 3 | Private repository `slimfarhanigithub/ontaix-v2`; foundation commit on `main` | GitHub |
| 4 | Team definitions: 19 roles in `docs/team/` | Pull request #1, merged |
| 5 | 155 issues, one per story, labelled by epic and wave; 29 labels | GitHub issues |

## In Progress

| Step | What | Branch / pull request |
|---|---|---|
| 3 | Protection of `main`: refused on the Free plan (L-005), held by process | none |
| 3 | CI identity of `ontaix-v2`, separate from v1's (L-006): Platform track | to come |
| 6 | Architect: contracts and ADRs | `architect/w0-contracts` |
| 6 | UX designer: `docs/ui-contract.md` | `ux-designer/ui-contract` |
| 6 | Back end, structure: v1 upgrade to workspaces, seeds removed | `backend-structure/w0-upgrade` |
| 6 | Front end, Workspaces: demo out, name Ontaix, shell, Studio in the editor | `frontend-workspaces/w0-shell` |
| 6 | QA: reference data, truth file, local stack | `qa/reference-data` |
| 6 | QA: trace of requirements to tests | `qa/trace` |
| 6 | Platform: CI identity, pipelines, cost estimate T-005 | `platform/w0-pipelines` |

## Next

The trials T-001 to T-004 and T-006 once the reference data and an Azure identity exist; then gate W0.

## Waits For The Owner

| What | Why |
|---|---|
| A paid GitHub plan for the account `slimfarhanigithub`, if `main` must be protected by GitHub | L-005 |
| Running the adapted Azure bootstrap once, when the Platform track has it ready | L-006; his tenant grants role assignments only through him |
