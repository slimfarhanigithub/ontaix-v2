# Status

Updated 2026-12-18.

## Wave

W0, Foundations. Started 2026-12-17.

## Finished

| Step | What | Evidence |
|---|---|---|
| 1 | Tools and sign-ins: git 2.55, gh (signed in), az (signed in, subscription Microsoft Azure Sponsorship), node 24.15, pnpm 9.12, uv 0.12.12; Docker Desktop running | Local check, 2026-12-17 |
| 2 | v1 carried over from commit `3c819e0`: 1,247 files; every v1 suite passed before any change (Studio vitest 639, API pytest 1,130 and 2 skipped by design, gateway 1, connectors 2, screenshots 86 of 86, end-to-end 3 of 3) | `docs/v1/ORIGIN.md`; local runs, 2026-12-17 |
| 3 | Private repository `slimfarhanigithub/ontaix-v2`; foundation commit on `main`; the tool's own files in `.git/info/exclude`; `.dockerignore` an allow-list | GitHub |
| 3 | CI identity of `ontaix-v2`, separate from v1's: scripts ready for the owner | #160 |
| 4 | Team definitions: 19 roles in `docs/team/` | #1 |
| 5 | 155 issues, one per story, labelled by epic and wave | GitHub issues |
| 6 | Architect: ADRs 0001 to 0037; contracts of wave 1 in full and outlines of later waves, with contract tests; the grammar of a selection; the contract aligned with the upgrade | #164, #165, #173, #185 |
| 6 | UX designer: `docs/ui-contract.md`, reviewed; Help in wave 7 | #157, #172 |
| 6 | Product owner: the open points of wave 0 settled | #170 |
| 6 | QA: the trace of requirements and criteria to tests in CI | #158 |
| 6 | QA: reference data, truth file and local data sources; the product owner's corrections; dependencies upgraded | #166, #179, #180 |
| 6 | Platform: pull request, nightly and gate pipelines; dependency, secret and static scans from the base commit; Linux screenshot baseline workflow; Helm lint and template in CI | #161, #174, #178, #181, #186 |
| 6 | Back end: `GET /v2/me` with the areas of the rail | #182 |
| 6 | Trial T-005, cost estimate: every estimate under its cap | #159 |
| 6 | Trial T-006, EU data zone model: `gpt-6-sol` DataZoneStandard passes capture with no regression; the digest half waits for its gold set (wave 2) | #175 |
| 6 | Trial T-004, part A: early gateway, MCP and A2A with an outside agent, every point green | #177 |
| — | Defects fixed test first: a flaky end-to-end wait (#162), the evaluation bake-off refused every case, the Helm chart did not lint, the dependency scan blamed main's findings on pull requests, the baseline workflow failed when a shard changed nothing | #167, #175, #178, #181, #186 |

## In Progress

| What | Branch / pull request |
|---|---|
| Front end: the demo out of the product build, the name Ontaix, Linux baselines regenerated and reviewed | #168, CI running |
| Front end: the shell — c3 (v1 admin pages into Catalog, Monitor, Governance, Admin portal), then c1 (frame, rail from `GET /v2/me`), c2 (menus), then (d) the Studio in the ontology editor | `frontend-workspaces/w0-shell-frame` |
| Back end: upgrade of a v1 database to workspaces and ontologies, seeds removed; QA verifying the merge with main; then the follow-ups of #185 | `backend-structure/w0-upgrade` |
| Back end: the API's vulnerable dependencies upgraded | `backend-knowledge/api-dependencies` |
| Trial T-001, the engine, with the native implementation | `backend-ask-apps/t-001-engine` |
| Trial T-002, Trino | `backend-data/t-002-trino` |
| The API's exports and emails still write the former name | issue #171 |
| A flaky import-budget test | issue #183 |
| The win32 screenshot baselines of the 85 changed scenes, regenerated locally | to come |

## Next

T-001 and T-002 reports; the upgrade merged; the shell; trial T-003 (speakers) when the workshop recording exists; then gate W0.

## Waits For The Owner

| What | Why |
|---|---|
| Running the Azure bootstrap and the first `terraform apply` of V2 dev (steps in `infra/scripts/README.md`) | L-006; his tenant grants role assignments only through him; unlocks V2's own environment |
| For trial T-004 part B: the name of a Microsoft Copilot Studio environment, his own sign-in at run time, and approval of a short-lived public address for the early gateway | D-175, D-185 |
| A paid GitHub plan for `slimfarhanigithub`, only if `main` must be protected by GitHub | L-005 |
| Information: `certifi` (MPL-2.0) is accepted unmodified as an exception to the permissive-only list | L-028 |
