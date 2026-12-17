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

## In Progress

| Step | What | Branch / pull request |
|---|---|---|
| 3 | Protection of `main`: refused on the Free plan (L-005), held by process | none |
| 3 | CI identity of `ontaix-v2`, separate from v1's (L-006): Platform track | to come |
| 4 | Team definitions: 19 roles in `docs/team/` | `orchestrator/team` |

## Next

Step 5, the stories as issues; then step 6, the tracks of wave 0.

## Waits For The Owner

| What | Why |
|---|---|
| A paid GitHub plan for the account `slimfarhanigithub`, if `main` must be protected by GitHub | L-005 |
| Running the adapted Azure bootstrap once, when the Platform track has it ready | L-006; his tenant grants role assignments only through him |
