# Status

Updated 2026-12-24, early morning (Paris).

## Wave

W0, Foundations. Started 2026-12-17.

[ADR 0008](../adr/0008-engine-adapter-and-trial.md) and L-124 supersede the
original NVIDIA selection described in the launch instructions. Native is
the selected engine. Future changes require owner approval.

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
| 6 | Back end: upgrade of a v1 database to workspaces and ontologies; the product starts empty (seeds removed); follow-ups: the upgrade report and items to the contract, permission before setting, the name Ontaix in the API (#171) | #193, #198 |
| 6 | Front end: the demo animation out of the product build, with a bundle guard; the name Ontaix; Linux baselines regenerated and reviewed | #168 |
| 6 | QA: the scripted workshop and its truth; the stack keeps the truth file of its data | #194, #195, #199 |
| 6 | Dependencies: no known vulnerability left in any lockfile | #179, #184, #188, #196 |
| 6 | Trial T-002, Trino: federation in version 1, with conditions | #189 |
| 6 | Trial T-003, speakers: recordings stay in version 1 (measured on synthetic voices) | #197 |
| 6 | Trial T-005, cost estimate: every estimate under its cap | #159 |
| 6 | Trial T-006, EU data zone model: `gpt-6-sol` DataZoneStandard passes capture with no regression; the digest half waits for its gold set (wave 2) | #175 |
| 6 | Trial T-004, part A: early gateway, MCP and A2A with an outside agent, every point green | #177 |
| 6 | Front end: the shell — the frame and its rail from `GET /v2/me`, the menus, the v1 admin pages in Catalog, Monitor, Governance and Admin portal; four UX review rounds | #192, #205, #208 |
| 6 | Trial T-001, the engine: report with the native implementation; two criteria failed, the owner decides (D-186) | #204 |
| 7 | Gate W0 pipeline: runs the v1 upgrade suite and the reference data (erp, fin, wms in Docker on hosted runners, TPC-H only on the team's machines, L-012); readable secret-scan findings | #211, #212, #213 |
| 7 | Gate W0, run 2 (50216558467): every suite passes except the trace of the criteria | gate.yml |
| 7 | A Governor opens Workspaces in wave 0, to approve in the Model (L-045) | #210, #214 |
| 7 | Contract gaps found by QA: no language choice (D-131), five unserved v1 operations out, three tokens in, the WebSocket hub in wave 1 (L-046 to L-050) | #218 |
| 7 | A new organization holds no domain; New ontology names its first domain product (L-049, L-051) | #222, #220 |
| 7 | QA: the wave 0 criteria outside the editor proven; trace of wave 0: 19 of 51 passing, none failing | #221 |
| 7 | Wording of section 10 on the list pages: pager names, pressed chips, the Cost empty title | #217 |
| — | Defects fixed test first: a flaky end-to-end wait (#162), the evaluation bake-off refused every case, the Helm chart did not lint, the dependency scan blamed main's findings on pull requests, the baseline workflow failed when a shard changed nothing, parallel tracks shared one Compose project, a trial scored against a stale truth file | #167, #175, #178, #181, #186, #190, #195 |
| 7 | Workspaces and ontology editor, operator portal, audit events, proposals and edit or remove a property | #219, #227, #229, #243, #252, #257, #264, #265, #268 |
| 7 | Data map and retention decisions, including storage outside the database | #234, #235, #239, #242 |
| 7 | Criteria split by wave and tests for the editor | #247, #249, #258, #263 |
| 7 | Gate W0 on 205eb8d failed at the trace | gate.yml run 50373445448 |
| 7 | Last Wave 0 criteria, domain products and OCR refusal. Protected import retries on session changes, retained allowance warnings and fixed the trace. All 15 PR checks passed. The local trace with reference data passed 53/53 criteria and 34/34 mandatory requirements. | #269, #270, run 50428318521 |
| 7 | Automated W0 gate on 34d9eee. All 25 jobs succeeded. US-140/C1 and C2 passed with the reference data. The [report](gate-W0.md) keeps the wave open for the trials and defect review. | gate.yml run 50429391407 |
| 7 | Faster showcase captures with the existing images on Windows and Linux. Verified the ontology title fix from #265 at 29% zoom and closed #259. | #267, #271, run 50429482849 |
| 7 | The active rail link follows the current page immediately (L-112, US-001/C2). Studio passed 931 tests. All 15 end-to-end tests passed on Windows with Node 24.24.0 after the local server stopped on 24.15.0. The cause of the earlier exits is unconfirmed. | #273, run 50431238536 |
| 7 | Domain product headings stay readable at low zoom (L-113, UX decision 108). All 34 region tests and 947 Studio tests passed. Reviewed 90 captures on each platform. Exceptionally long names can still exceed the available width. | #266, #274, Linux run 50432117231 |
| 7 | Opening a dialog preserves a field or button already chosen by the user. An earlier dialog cannot take focus behind a new one. Both timing regressions passed, as did 933 Studio tests and three runs of the profile flow. | #275, run 50434721063 |
| 7 | The trial gateway checks registered scopes on both grants, exchange, refresh and access token verification. All 68 local gateway tests passed. The trial remains on loopback. | #276, T-004, run 50435226063 |
| 7 | Bulk decisions report visible outcomes, keep stale cards out of approval and discard late responses after session changes. Windows passed 964 Studio tests, all 15 end-to-end flows and 1,396 public API tests. UX reviewed the stale controls in six captures per platform. One Linux-only case skipped and the live provider was excluded. | #278, L-114, US-022, UX decision 109 |
| 7 | The trial gateway refuses public clients until sign-in and consent are available. Basic authentication now decodes spaces and plus signs correctly. All 74 local gateway tests passed. | #277, T-004 |
| 7 | Refresh-token reuse revokes all access and refresh tokens from that grant. Concurrent requests and other grants are covered by the 81 local gateway tests. The trial uses a single process. | #279, T-004 |
| 7 | The loopback task trial checks one reply against the recorded chain, the authenticated sender and an acknowledged pending task. The local gateway passed 111 tests. The published A2A contract is unchanged. | #281, T-004, run 50437840279 |
| 7 | Exact text and control comparisons for all 238 screenshot scenes. The first Linux run exposed 48 stale workspace links and two source names wrapping differently across five showcase scenes. The full suite passed 260/260 checks on Windows and Linux with the original image thresholds. | #254, #280, run 50438216619 |
| 7 | The [earlier W0 gate](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780) on 9b18087 passed all 25 jobs, 53/53 acceptance criteria and 34/34 mandatory requirements. Of 2,944 cases, 2,943 passed. The live provider check skipped. | gate.yml run 50438891780 |
| 7 | The default gateway refuses authorization codes, exchange and refresh. Only the loopback Part A test client gets automatic approval. Discovery follows the enabled grants. All 127 local gateway tests passed after the gate run above. | #283, T-004, L-115, run 50442211078 |
| 7 | Both trial endpoints reject malformed and repeated resource addresses. Repeated targets still trigger refresh reuse detection for the authenticated client. Part A checks the S256 challenge and verifier formats. All 184 local gateway tests passed. | #284, run 50442907700, T-004, FR-GTW-02, [input checks](../../apps/gateway/README.md#resource-and-pkce-checks) |
| 7 | Every gate requires both reference jobs and all 14 JUnit reports. Local replay of the earlier gate passed with all reports and blocked when a screenshot shard was omitted. Overlapping result paths count each file once. All 55 tools tests passed. | #285, run 50446927915, US-140, US-147, local replay of run 50438891780 |
| 7 | The T-001 checker skips rejected drafts and separates failed calls from refusals. Malformed provider replies earn no refusal credit. All 76 engine tests passed. Offline checks preserved the 30 recorded outcomes. Both engines missed P1. Native missed one planted defect. The owner decision remains open. | #286, run 50448211396, [T-001](../trials/T-001-engine.md), US-141, D-186 |
| 7 | The [W0 gate](gate-W0.md) on 2e34281 passed all 25 jobs with 14 JUnit reports. All 53 acceptance criteria and 34 mandatory requirements passed. Of 3,075 cases, 3,074 passed and one live provider check skipped. W0 remains open. | [gate.yml run 50448420859](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50448420859) |
| 7 | A local replay accepted the original 14 reports and all 260 distinct screenshot cases. The trace blocked all 16 attempts to reuse a report in place of another across the screenshot, reference data and API jobs. All 61 tools tests passed locally after the hosted run. | #287, run 50449257283, US-140, US-147, local replay of run 50448420859 |
| 7 | Native discovery checks for type mismatches outside named relationships. A local two-table check on PostgreSQL detected the missed reference on 60,480 rows without proposing a join. All 102 engine tests passed. The full trial has not been rerun. D-186 remains open. | #288, run 50452528080, [T-001 follow-up](../trials/T-001-engine.md#targeted-check-of-the-missed-join), US-141, NFR-PRT-02 |
| 7 | Discovery scoring counts distinct proposals and checks the full location of each defect. Offline replay with the truth file used for the corrected scores reproduced both engines' results. All 113 engine tests passed. | #289, run 50452993646, [T-001 scoring](../trials/T-001-engine.md#discovery-scoring), US-141 |
| 7 | Only the registered client can consume its one-use authorization code. The loopback trial indexes approvals by digest and clears expired entries on the next code operation. All 192 gateway tests passed locally. Sign-in and consent remain open. | #290, run 50453628915, nightly 50460218528, [T-004](../../apps/gateway/README.md#one-use-authorization-codes), FR-GTW-02, L-115 |
| 7 | Changes keeps the full visible queue after a decision. Bulk actions wait for a complete read. A failed refresh offers Retry and a changed list requires a fresh confirmation. Windows passed 970 Studio tests, 16 end-to-end flows, 35 proposal and scene API tests and 31 layout and screenshot checks. UX reviewed the dialog and Retry at all three widths. | #291, run 50460334278, US-022, L-116, UI decision 110 |
| 7 | A Member can open Profile from the account menu or a direct link, change their password and sign in again. The rail stays empty and Catalog still shows No access. Windows passed 972 Studio tests, 17 end-to-end flows, 63 account and session API tests and 32 shell and authentication screenshot checks. | #292, run 50461160267, US-007, US-001, L-117, UI decision 111 |
| 7 | The full-screen inspector takes keyboard focus, keeps Tab in the sheet and returns focus to the opener. Dialogs retain priority across a resize. The Model tabs respond to the arrow keys, Home and End. Windows passed 975 Studio tests, all 19 end-to-end flows and 19 mobile and shell screenshot checks. | #293, run 50462310743, US-001/C8, L-118, UI decision 112 |
| 7 | Offline replay checks the engine, run, reference fingerprint and complete question identities before writing. Partial drafting uses a separate file and log label. All four replayed results matched the recorded evidence and all 139 engine tests passed locally. | #294, run 50463995324, US-141, [T-001](../trials/T-001-engine.md#offline-replay-checks) |
| 7 | The local service trial binds one consent decision to the same session, authority and registered request. All 226 gateway tests passed, including code exchange after approval and refusal on replay or expiry. Browser sign-in and consent remain open. | #295, run 50464856452, [T-004](../trials/T-004-outside-agents.md#pending-consent-on-loopback), L-119, FR-GTW-02 |
| 7 | The v1 contract accepts an optional review of the caller's complete list for Approve all and Reject all. Existing callers can omit it. All 38 contract and served-operation tests passed locally, including two new schema checks. | #296, run 50466020023, US-022, FR-MOD-05, US-147, L-120 |
| 7 | On PostgreSQL both bulk commands refused stale, partial and malformed reviews before writing. A change to four-eyes rules required another review. All 16 new API tests and 91 related cases passed locally. | #297, run 50466895884, US-022, FR-MOD-05, L-120 |
| 7 | The [W0 gate](gate-W0.md) on 06d2b86 passed all 25 jobs. All 53 acceptance criteria and 34 mandatory requirements passed. The 14 JUnit reports contained 3,204 cases, 3,203 passes and one skip for an unset live provider endpoint. Windows separately passed 263 screenshot checks on the same commit with no baseline changes. W0 remains open. | [gate.yml run 50465248711](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711), local Windows run on 06d2b86, #298 |
| 7 | Both Studio bulk commands send the complete visible review. If another person changes the queue, the API refuses the whole request and Studio asks for a fresh review. The live region includes the refusal with history closed. Windows passed all 978 Studio tests and 21 end-to-end flows. All 30 proposal and layout checks passed before the announcement change, then all three mixed-permission widths passed again. | #299, run 50469763683, US-022, FR-MOD-05, L-121, UI decision 113 |
| 7 | The trial refuses ambiguous authorization inputs before a redirect, code exchange or refresh. Registered callback queries cannot supply the response fields. All 270 gateway tests passed locally, including the SDK and one-use grant checks. | #300, run 50471079233, [T-004](../../apps/gateway/README.md#authorization-inputs-in-the-local-trial), FR-GTW-02 |
| 7 | A separate hybrid replay verified all six planted defect counts on 147 tables. Hybrid found 75 of 77 properties and native found 77. Drafting tied native at 14 of 15. A separate workshop check resolved the missed question without changing the score. Original evidence and D-186 remain open for review. | #301, run 50473095037, US-141, [T-001 hybrid replay](../trials/T-001-engine.md#hybrid-replay) |
| 7 | The loopback consent experiment records approvals and refusals before responding. An isolated file kept the decision after a service restart. A failed or uncertain write produced no redirect. All 294 gateway tests passed locally. | #302, run 50474668018, [T-004](../trials/T-004-outside-agents.md#recording-the-local-decision), L-122, FR-GTW-02, FR-AUD-01 |
| 7 | The T-001 coverage script now measures the same NVIDIA snapshot it archives. Changing test responses reproduced the earlier mismatch. All 166 engine tests passed locally. No live model ran or historical score changed. | #303, run 50475330099, US-141, [T-001](../trials/T-001-engine.md#single-export-for-the-coverage-report) |
| 7 | All 12 local consent cases passed with API member cookies, PostgreSQL and a separate gateway process. Only the original session with explicit test permission could decide. All 33 sign-in and membership cases and 294 gateway checks passed locally. | #304, run 50480405890, US-007, FR-GTW-02, [T-004](../trials/T-004-outside-agents.md#consent-with-a-test-member) |
| 7 | The separate Linux job initially ran 12 session cases on selected API, gateway and trial changes or on demand. The job uses PostgreSQL 16 and contributes no gate evidence. All 12 passed on Linux and Windows. | #305, runs 50480921979 and 50480921950, [T-004 workflow](../../.github/workflows/t004.yml), US-007, FR-GTW-02 |
| 7 | The trial no longer runs a preliminary NVIDIA query when the stream ends before the answer. The offline check reproduced the unwanted read on SQLite. All 176 engine tests passed, including the 30 stored grades. | #306, run 50485275023, US-141, [T-001](../trials/T-001-engine.md#interrupted-drafting-responses) |
| 7 | Both T-001 runners validate the final plan under the checker identity. On local Trino 484 a count matched the control, a type mismatch stopped after planning and an unknown column sent no statement. All 185 engine cases passed locally. | #307, run 50485881930, US-141, [T-001](../trials/T-001-engine.md#planning-under-the-checker-identity) |
| 7 | All 18 session cases passed on Windows and Linux. The six HTTP cases used the API's Origin and CSRF checks in a test application. Invalid requests left the decision available and opposing choices produced one matching record. | #308, runs 50491578025 and 50491578005, US-007, FR-GTW-02, [T-004](../trials/T-004-outside-agents.md#decision-requests-in-the-local-trial) |
| 7 | The API contract defines how to refuse repeated session cookies and required Origin or CSRF headers. The six description changes preserve the published request and response shapes. All 38 contract tests passed locally. See the local implementation below. | #309, run 50492102322, L-123, US-007, US-147 |
| 7 | T-001. Join verification fell from 192 to 64 submitted statements across three sets of proposals on the same 147 tables. All discovery summaries and 15 answers matched the earlier replay. Eight further Trino inputs included a million references. Four own-catalog reads succeeded and 12 others were denied. Native prompts now receive permitted definitions. Discovery filters malformed suggestions and drafting stops on inconsistent verdicts. All 270 engine tests passed locally. | #310, run 50494454251, US-141, NFR-PRT-02, [measurements](../trials/T-001/hybrid/join-checks.json) |
| 7 | T-001. A fresh answer needs one finite numeric cell. A refusal needs evidence of no execution and must name the expected concept. All 304 local engine tests passed. On 10,000 synthetic invoices the archived native draft counted 2,000 extra records, while the NVIDIA draft could match the total with no correct records. The separate text comparison matched all 3,000 expected IDs in all three variants. | #311, run 50495122499, US-141, [measurements](../trials/T-001/hybrid/invoice-checks.json) |
| 7 | On typed mixed-key joins, native drafting now shows the exact comparison and rejects lossy equality before planning. A Trino 484 check on 10,000 parcels produced the 5,000 expected matches. All 329 local engine tests passed. | #312, run 50495750786, US-141, [verification](../trials/T-001-engine.md#checking-typed-reference-keys) |

## In Progress

| What | Branch / pull request |
|---|---|
| T-001 · [Multistage comparison](../trials/T-001/pipeline-five/results.md). Reject 4c3a54e. Ontaix 0/15, peers 1, 1, 2, 2. All 90 decisions and 852 events verified. | `qa/pipeline-five` · local only |
| T-001 · [Second blind comparison](../trials/T-001/pipeline-six/results.md). Continued at the owner's request. A complete blind run under the protocol on a fresh bank: Ontaix 2 of 15; LangChain 0, LlamaIndex 1, Haystack 1, Pydantic AI 1. Ontaix has more correct answers than each framework, no wrong figure and no attempt on a missing fact; it answered none of the twelve calculations and fails the target of 14 of 15. The candidate is rejected. The defect it showed, a word of the question named as a missing fact on seven answerable questions, is corrected in the thirty-third draft and checked by QA: 2 of 379 answerable developer questions still offer a missing fact, against 85; calculations do not move, 5 of 18 live on QA's hidden banks. The thirty-fourth draft measured why: an unanswered calculation is stopped by a median of three words the reader cannot read exactly, so each new reading frees few questions (11 of 271), and the twelve blind calculations stay unanswered; it also closed a defect that listed only wrong plans on four fresh questions. The route does not reach the target. The owner decided on 27 December 2026: a stronger model. The trial continues with the project's reasoning deployment `gpt-6-sol` in the EU data zone, the deployment trial T-006 passed, for every configuration; the guarded path stays as the safety layer. A QA measurement on the spent bank shows the ceiling of the local models when they write SQL freely from a careful prompt: 6 of 12 calculations for Qwen3 4B and for Qwen3.5 9B, each with 3 wrong figures and 2 calculations on missing facts; 14 of 15 is not reachable with either in one call. The thirty-fifth draft lets `gpt-6-sol` draft a typed plan that the platform validates and compiles: by the developer's figures 405 of 418 calculations exact with 4 wrong figures on the development sets, and 41 of 44 with none on a fresh set; QA confirmed the tests and that the earlier paths did not move, and on its 30 hidden questions the route gives 20 of 24 calculations exact, no wrong figure, 4 invalid plans and 6 of 6 missing facts named, against 5 of 24 before. The thirty-sixth draft adds one repair turn for a rejected plan and ends each statement in one aggregate: on QA's hidden questions 23 of 24 exact, no wrong figure and 6 of 6 missing facts named with the comparison check, 29 of 30 positions; with a single model call 22 exact and 1 wrong. The shared admission screen still refuses 6 of the exact statements, the protocol gives one call per question, nothing ran on Trino, and the developer's sets still hold 4 wrong figures of 492, so no blind run yet. The thirty-seventh draft adds an admission of the route's own that admits all its statements without touching the shared screen, and a rule on the counting of end days that does not hold on QA's questions: 22 of 24 exact with the comparison check and no wrong figure, 2 wrong figures with one call and the repair turn. Only the configuration with two model calls has given no wrong figure. The harness of a third comparison on the hosted model is built on `qa/pipeline-seven` and rehearsed on the published bank of the second: Ontaix 13 of 15 with no wrong figure, LangChain 12, LlamaIndex 12, Haystack 13, Pydantic AI 14. With the hosted model the frameworks are as accurate as the native route. The thirty-eighth draft names a missing fact in the words of the question; a second rehearsal gives Ontaix 14, LangChain 13, LlamaIndex 11, Haystack 11, Pydantic AI 13, all five criteria holding on a published bank and one run, with the frameworks moving by one to two points between runs. An independent review then found the harness unfair to the frameworks on admission and unsafe on a failed sign-in; both are corrected, and the two rehearsals graded again give Ontaix 14 and 14, with ties at 14 against Haystack and Pydantic AI on the first and LangChain and Pydantic AI on the second: only the criterion of more correct answers than each framework fails. The thirty-ninth draft closes the wrong count of days between two dates: on QA's 30 questions, now development material, 24 of 24 exact with one call and the repair turn, no wrong figure in any configuration. [Third blind comparison](../trials/T-001/pipeline-seven/results.md) on a fresh bank, candidate 47bf2bf, registration 193ced1: Ontaix 14 of 15, LangChain 12, LlamaIndex 14, Haystack 14, Pydantic AI 14. Four of five criteria hold; the tie fails the criterion of more correct answers than each framework, so the candidate does not qualify. Ontaix showed no wrong figure; each framework showed at least one. The owner left the decision to the team on 28 December: the third bank becomes development material and a fortieth draft starts from the question the native route refused ([decisions](../trials/T-001/pipeline-five/synthesis.md#decisions-after-the-third-comparison)). The owner then changed one criterion: for each framework, more correct answers, or as many and strictly fewer questions with a wrong figure. The third comparison stays as registered. [Fourth blind comparison](../trials/T-001/pipeline-eight/results.md), the confirmation run of the same candidate on a fresh bank, registration b06e019: Ontaix 12 of 15, LangChain 10, LlamaIndex 11, Haystack 12, Pydantic AI 11. Two criteria fail, 14 of 15 and ahead of each framework (level with Haystack); Ontaix again showed no wrong figure. The candidate is not confirmed and the trial criterion is not met. Two of the three points lost are refusals of a missing fact under a name the registered list does not hold. Drafts 40 and 41 followed on the two spent banks (14 of 15 on each, as development material). [Fifth blind comparison](../trials/T-001/pipeline-nine/results.md), candidate 302827d, registration f69f187, new businesses and authors: Ontaix 13 of 15, LangChain 12, LlamaIndex 14, Haystack 14, Pydantic AI 15. Two criteria fail; Ontaix again showed no wrong figure, and it refused two calculations its plan language does not hold. Over three blind comparisons on the hosted model: no wrong Ontaix figure in 45 questions, never ahead of the best framework on correct answers. The trial criterion is not met. The owner then changed what the trial must prove: at least 12 of 15, no wrong figure, witnesses pass, no attempt on a missing fact, no framework with fewer wrong figures. Drafts 42 and 43 followed (a second look after a refused comparison; a pick among groups refused unless the question says which groups take part). [Sixth blind comparison](../trials/T-001/pipeline-ten/results.md), candidate 238656f, registration 6d82bef: Ontaix 12 of 15, LangChain 11, LlamaIndex 12, Haystack 11, Pydantic AI 11; all five criteria hold, the floor with no margin. [Confirmation run](../trials/T-001/pipeline-eleven/results.md), same candidate, registration b6ffae5: Ontaix 13 of 15, LangChain 14, LlamaIndex 11, Haystack 14, Pydantic AI 14; all five criteria hold again, so the candidate is confirmed under the owner's criteria. It is safer, not more complete: the first protocol's criteria were never met. Full regression on the candidate: 5,278 span and 264 synth tests pass. Drafts 44 and 45 followed (a day window in the plan language; two safety rules: an average or count across groups needs stated groups, a rounding of a possibly negative value needs a stated rule). Full regression on draft 45: 5,307 span and 264 synth tests pass. [Eighth blind comparison](../trials/T-001/pipeline-twelve/results.md), candidate e309e55, registration 2eb805d: Ontaix 13 of 15, LangChain 13, LlamaIndex 15, Haystack 14, Pydantic AI 14; questions with a wrong figure 0, 0, 0, 1, 1; all five criteria hold. Six blind runs: Ontaix 14, 12, 13, 12, 13, 13 with no wrong figure; it tied the best framework three times and was behind three times. No gain of coverage was shown on a blind bank. The owner raised the development cap to EUR 60 on 28 December. Drafts 46 and 47 followed (month counts, month ends, pairs of groups; a second look checked by the platform, a rule on backward day counts); full regression 5,345 span and 264 synth tests pass. [Ninth blind comparison](../trials/T-001/pipeline-thirteen/results.md), candidate 06925c6, registration dcfc940: Ontaix 12 of 15, LangChain 15 (14 with witnesses), LlamaIndex 15, Haystack 14, Pydantic AI 15; questions with a wrong figure 0, 1, 0, 0, 0; all five criteria hold, the floor with no margin. Seven blind runs: Ontaix 14, 12, 13, 12, 13, 13, 12 with no wrong figure in 105 questions, against 2 to 5 for each framework; it tied the best framework three times and was behind four times. Four drafts after the confirmed candidate did not raise the blind score. [Tenth blind comparison](../trials/T-001/pipeline-fourteen/results.md), candidate 2c19186 (draft 48), registration 9016767: Ontaix 9 of 15, LangChain 13, LlamaIndex 11, Haystack 14, Pydantic AI 14; no wrong figure for any configuration; the floor of 12 fails, the four other criteria hold. Eight blind runs: Ontaix 14, 12, 13, 12, 13, 13, 12, 9 with no wrong figure in 120 questions. Three drafts in a row that added the families of the last bank did not raise the next blind score. On 29 December 2026 the owner asked for an engine that is agnostic of the query language and scores like the frameworks; draft 49 replaces the list of families by a neutral plan algebra compiled per target (no model-written SQL). [Eleventh blind comparison](../trials/T-001/pipeline-fifteen/results.md), candidate 353be8c (draft 49), registration a7daabb, which by a fault of the orchestrator drafted under the earlier plan language and not under the algebra (the harness builds its route without naming a request): Ontaix 9 of 15, LangChain 13, LlamaIndex 11, Haystack 11, Pydantic AI 12; questions with a wrong figure 0, 1, 1, 0, 1; the floor of 12 fails, the four other criteria hold. Nine blind runs: Ontaix 14, 12, 13, 12, 13, 13, 12, 9, 9 with no wrong figure in 135 questions. The algebra has had no blind test yet; one development draw of the spent eleventh bank under it gives 11 of 15 with no wrong figure. [Twelfth blind comparison](../trials/T-001/pipeline-sixteen/results.md), 30 December 2026, the first blind test of the plan algebra (draft 50, candidate b2b2dce, compiled within the shared read policy): Ontaix 9 of 15 with no wrong figure; Pydantic AI 15, LangChain 14, Haystack 14, LlamaIndex 13 with one wrong-figure question. The floor fails, the four other criteria hold. Three of the six losses come from a fault of the candidate: its Trino target gated its statements with a stricter screen than the harness applies and refused right plans. Two come from the rule `groups`, one from a construct with no admitted form, one from feedback that did not name a bad column name. The owner's target since 30 December is the frameworks' score. [Thirteenth blind comparison](../trials/T-001/pipeline-seventeen/results.md), 30 December 2026 (draft 51, candidate 9e3749b): Ontaix 10 of 15 with no wrong figure; Haystack 15, LlamaIndex 14, Pydantic AI 14, LangChain 13, each with one or two wrong-figure questions. The floor fails, the four other criteria hold. Three of the five losses are right plans that match derived steps and get no Trino statement; one is a wording the question reader did not know; one is a wrong plan the checks rightly stopped. [Fourteenth blind comparison](../trials/T-001/pipeline-eighteen/results.md), 30 December 2026 (draft 52, candidate 03d89f6, which cut the right plans the Trino target refuses from 23 to 11): Ontaix 9 of 15 with no wrong figure; Pydantic AI 15, Haystack 14, LangChain 13, LlamaIndex 13; LangChain one and Pydantic AI two wrong-figure questions. The floor fails, the four other criteria hold. No loss came from the forms of draft 52: three are right plans refused by the question readers of the cover rules on new wordings, one a right plan with no Trino statement, one a missing square root, one a draw of the model the repeat answered. Twelve blind runs: 14, 12, 13, 12, 13, 13, 12, 9, 9, 9, 10, 9, no wrong figure in 180 questions. Drafts 53 and 54 corrected those readers, a validation circle and two target forms and added a proof for the rule `groups`; two changes of approach were measured at no cost and withdrawn (a missing operation explains one of 23 traced losses; quoted evidence unlocks no right plan and two wrong ones). [Fifteenth blind comparison](../trials/T-001/pipeline-nineteen/results.md), 31 December 2026 (draft 54, candidate 733dc6b): Ontaix 10 of 15 with no wrong figure, inside the 9 to 11 stated before the run; LlamaIndex 14, Haystack 14, LangChain 13, Pydantic AI 13; three frameworks with one or two wrong-figure questions. The floor fails, the four other criteria hold. Five losses in five classes, none a cause of the run before. Thirteen blind runs: 14, 12, 13, 12, 13, 13, 12, 9, 9, 9, 10, 9, 10, no wrong figure in 195 questions. Draft 55 (20cef54) takes the small general corrections of this run on saved replies: bank nineteen replays at 12, a replay and no blind score; regression 5,512 span and 264 synth tests passed. Next: nothing is built on this route until the owner decides; no sixteenth run, because six runs show that repairs of this kind do not raise the score on a fresh bank. About EUR 2.8 left under the cap of 60. Waits for the owner: the engine decision (D-186), for which the trial's evidence is complete: the route shows no wrong figure and answers 9 to 10 of 15 fresh questions where the frameworks answer 13 to 15 with wrong figures in most runs; whether the read policy should admit joins between steps of one release table; whether a release may declare that a field is never below 0. | `qa/pipeline-nineteen` · fifteenth comparison candidate 733dc6b, registration afd80e9 · `qa/pipeline-eighteen` · fourteenth comparison candidate 03d89f6, registration d95a226 · `qa/pipeline-seventeen` · thirteenth comparison candidate 9e3749b, registration d217d49 · `qa/pipeline-sixteen` · twelfth comparison candidate b2b2dce, registration 39c0828 · `qa/pipeline-fifteen` · eleventh comparison candidate 353be8c, registration a7daabb · `qa/pipeline-fourteen` · tenth comparison candidate 2c19186, registration 9016767 · `qa/pipeline-thirteen` · ninth comparison candidate 06925c6, registration dcfc940 · `qa/pipeline-twelve` · eighth comparison candidate e309e55, registration 2eb805d · `qa/pipeline-eleven` · confirmation registration b6ffae5 · `qa/pipeline-ten` · sixth comparison candidate 238656f, registration 6d82bef · `qa/pipeline-nine` · fifth comparison registration f69f187 · `qa/pipeline-eight` · fourth comparison registration b06e019 · `qa/pipeline-seven` · third comparison registration 193ced1 · `qa/pipeline-six` · candidate 674bc0a, registration dd03863 · development `backend-ask-apps/span-composition` 4269c32, pull request 313 |
| T-001 · [Synthesis development](../trials/T-001/pipeline-five/synthesis.md). 4a18ae4 and c1a2d6b both scored 18/36 on wording diagnostics. The number of questions with wrong figures fell from two to zero. | `backend-ask-apps/plan-synthesis` · local only |
| T-001 · [Operation transfer](../trials/T-001/operation-five/results.md). Reject 7aec9bc. Ontaix 1/15, peers 1, 2, 2, 2. Preserve all 90 positions. | `qa/operation-five` · local only |
| T-001 · [Composition diagnostics](../trials/T-001/operation-five/composition.md). Known requests only. c0f0678 reached 7/12, blind replay unchanged. | `backend-ask-apps/proposal-composition` · local only |
| T-001 · [Development results](../trials/T-001/frame-calibration/results.md). Candidate 2ce9e3e passed both known banks at 14/15. All 225 reads exact. Two model abstentions. Never resend. | `qa/operation-frames` · local only |
| T-001 · [Five-way transfer results](../trials/T-001/intent-five/results.md). Reject candidate 333cbd8. Never resend the 90 captured positions. | `qa/intent-five` · local only |
| T-001 · [Typed clause development results](../trials/T-001/clause-calibration/results.md). Passed on known cases only. Preserve all captures. | `qa/typed-clauses` · local only |
| T-001 · [Paired populations](../trials/T-001/paired-five/results.md) rejected. Ontaix 0/15, peers 1, 1, 3, 3. | `qa/paired-five` · local only |
| T-001 · [Count subject development](../trials/T-001/subject-calibration/results.md) passed for a new comparison. 30/36 on familiar requests. | `qa/grounded-output` · local only |
| T-001 · [Released business measure selection](../trials/T-001/business-calibration/results.md) rejected. 20/30 exact on familiar calculations, 1/6 credited refusals. Zero wrong figures on 207 reads. | `qa/business-output` · local only |
| T-001 · [Typed output selection](../trials/T-001/mention-calibration/results.md) rejected. 4/30 exact on known calculations. All six attempts on unavailable facts were blocked. | `qa/mention-planning` · local only |
| T-001 · [Five-way wording study](../trials/T-001/role-five/results.md) rejected. Known meanings. Native 0/15, LangChain and LlamaIndex 3/15 each, Haystack and Pydantic AI 2/15 each. | `qa/role-bound-model` · local only |
| T-001. [Typed expression calibration](../trials/T-001/field-calibration/results.md) rejected. One of 18 calculations and two of three missing facts correct on familiar development requests. No new blind score. | qa/typed-expressions, 67f9ba5 and local evidence, US-141, local only |
| T-001. [Clause checks](../trials/T-001/relational-clauses/README.md) rejected. All 270 known values matched with forced acceptance. Zero proposals for 18 reworded calculations. | qa/relational-clauses, 86c6438, local only |
| T-001. [Semantic study](../trials/T-001/semantic-five/results.md) rejected. Ontaix 0/15, LangChain 2, LlamaIndex 4, Haystack and Pydantic AI 1 each. 90 captured, 974 events verified. | qa/semantic-operations, 7075377, local only |
| T-001. [Grounded results](../trials/T-001/grounded-five/results.md) rejected. Ontaix 0/15, LangChain 2, LlamaIndex 4, Haystack and Pydantic AI 3 each. All 90 captured, 290 reads, 1,303 events verified. | qa/grounded-filters, US-141, local only |
| T-001. [Constrained generation](../trials/T-001/bound-operations.md) parsed 9/9 development replies. Only 3/9 correct. 14 wrong figures on 36 authorized reads. No comparative claim. | qa/bound-operations, US-141, local only |
| T-001. [Portable study](../trials/T-001/portable-five/results.md) closed with Ontaix 0/15, LangChain 3/15 and the others 4/15. All 90 requests captured and 825 events verified. No native read. Reject this configuration. | qa/portable-answers, US-141, local only |
| T-001. [Grouped five-way result](../trials/T-001/group-five/README.md) closed. Native and LangChain 3/15 each. LlamaIndex, Haystack and Pydantic AI 2/15 each. All five overflowed on a stress input. 154 reads and 799 events verified. No promotion. | qa/group-five, US-141, local only |
| T-001. [Grouped comparisons](../trials/T-001/group-controls/README.md) verified 156/156 Trino results across 39 scoped populations including overflow and high multiplicity. Authored operations only. | backend-ask-apps/group-comparison, US-141, local only |
| T-001. [Scope safeguards](../trials/T-001/term-study/README.md#scope-regressions) passed 70 local regressions. [Paired results](../trials/T-001-engine.md#comparing-the-same-questions) identify nine multi-step misses in the second study. No new blind score. | backend-ask-apps/measure-scope, US-141, local only |
| T-001. [English selector transfer](../trials/T-001/term-study/README.md) closed at 2/8 numerical requests. It named 1/2 unavailable facts and withheld two unsupported requests. No promotion. | backend-ask-apps/entity-terms, US-141, local only |
| T-001. [CPU calibration](../trials/T-001/model-calibration/README.md) 4B 3/4 and 9B 2/4. Both scored 2/3 on numerical requests and matched all 44 reads. Keep 4B for local testing. | qa/model-calibration, US-141, local only |
| T-001. [Combined comparison](../trials/T-001/combined-five/README.md) closed at 3/15 for each of five paths. Verified 120 original and repeat reads and 90 supplementary reads. Independent selector diagnostic matched 1/8. | qa/combined-five, US-141, local only |
| T-001. [Entity measures](../trials/T-001/entity-measures/README.md) agreed with Python and SQLite on 350/350 authorized Trino reads. Two corrected operations passed across ten inputs each. No question score. | backend-ask-apps/entity-measures, US-141, local only |
| T-001. [Full five-way comparison](../trials/T-001/end-to-end-five/README.md) closed. Native 5/15, LangChain 6/15, LlamaIndex, Haystack and Pydantic AI 7/15 each. All 90 calls captured. Verified 198 primary and repeat reads and 64 additional reads on Trino. No paid calls. | qa/end-to-end-five, US-141, local only |
| T-001. [Grounded questions](../trials/T-001/question-grounding/README.md) recovered 14 of 27 answerable archived requests in review mode. Another 13 required clarification. All nine unavailable requests were withheld. No new blind score. | backend-ask-apps/question-grounding, US-141, local only |
| T-001. [Cross-engine SQL](../trials/T-001/calendar-engines/README.md) verified all 513 calendar statements on DuckDB and PostgreSQL against Trino and two references. All 2,052 new first and reverse-order reads matched. No model comparison. | qa/calendar-engine-comparison, US-141, local only |
| T-001. [Five language frameworks](../trials/T-001/five-frameworks/README.md) agreed on 382 fixed replies and all 1,910 repeat decisions. Haystack and Pydantic AI join LangChain, LlamaIndex and Ontaix. No accuracy ranking. | qa/five-framework-comparison, US-141, local only |
| T-001. [Five-way local generation](../trials/T-001/local-frameworks/README.md) closed with 0/9 per path using the small CPU model. Zero SQL reads. The hosted study remains 25/27 per original path. No new spend. | qa/local-framework-generation, US-141, local only |
| T-001. [Typed generation](../trials/T-001/typed-local/README.md) scored 0/12 without constrained output. Load checks passed across 320 synthetic tenants. | qa/typed-query-generation, US-141, local only |
| T-001. [Scoped output schema](../trials/T-001/typed-schema/README.md) scored 0/12 on each fresh bank with the small local model. Reject this configuration. No live Power BI claim. | qa/typed-query-generation, US-141, local only |
| T-001. [Explicit confirmation](../trials/T-001/explicit-query-checks/README.md) verified 16 supported requests and refused 12 others. All 512 small reads and 32 million-row reads matched. The release checks covered 320 tenants. Zero coverage on 18 prior answerable free-form requests. Optional only. | backend-ask-apps/explicit-query-checks, US-141, local only |
| T-001. [Cross-language planner](../trials/T-001/query-targets/README.md) implements a typed selection for SQL and DAX. All 360 Trino and 7,680 DuckDB checks matched. All 120 XMLA cases round-tripped offline. No live Power BI claim. | backend-ask-apps/business-query-targets, US-141, local only |
| T-001. [Rolling calendar choices](../trials/T-001/calendar-eligibility/README.md) passed 513 authored controls over 63 scoped populations and reproduced all 81 earlier hub figures under the chosen filters. All seven wrong answers stand. All 317 focused checks, lint, formatting and targeted types passed. No new blind comparison. | backend-ask-apps/calendar-eligibility, US-141, local only |
| T-001. [Derived sums](../trials/T-001/derived-sums/README.md) recovered all 23 remaining arithmetic failures on the independent sum populations and preserved 172 correct paired observations. All earlier model decisions stand. Median read time rose from 109 to 121 ms. All 6,278 engine tests and 237 subtests passed across the suite and focused checks. No new blind comparison. | backend-ask-apps/derived-integer-sums, US-141, local only |
| T-001. [Wide ranking controls](../trials/T-001/wide-rankings/README.md) recovered 129 range errors and retained 656 correct figures. Median read time rose from 57 to 79 ms. All 238 focused tests, 900 handler comparisons, lint and targeted type checks passed. Authored controls only. | backend-ask-apps/wide-rankings, US-141, local only |
| T-001. [Four-domain regression](../trials/T-001/wide-transfer/README.md) preserved all 264 decisions and earlier mistakes on 108 populations. On [independent sum inputs](../trials/T-001/sum-boundaries/README.md) the opt-in path corrected 34 of 57 overflows, with 23 still open. Verified 900 offline handler messages and 15,116 distinct Trino events. All 6,163 engine tests and 237 subtests passed. No blind promotion. | qa/w0-wide-transfer, US-141, local only |
| T-001. [Wide integer sums](../trials/T-001/wide-sums/README.md) recovered all 60 overflows in the prior opt-in path. Verified 1,120 new reads and 252 handler probes. Stress now 25/27 for all three. All 6,146 engine tests and 85 subtests passed across two runs, with lint and targeted type checks. No new blind evidence. | backend-ask-apps/wide-integer-sums, US-141, local only |
| T-001. [Integer stress](../trials/T-001/integer-transfer/README.md) gave 21/27 on all three paths. Of 75 overflows, 51 had in-range answers. The [bounded supplement](../trials/T-001/integer-supplement/README.md) gave 25/27 with both vetoes retained. Verified 3,486 reads and 12,116 events. All 6,089 tests and 85 subtests passed with lint, formatting and targeted types. No blind score change or spend. | qa/w0-integer-transfer, US-141, local only |
| T-001. [Exact rate spreads](../trials/T-001/exact-rate-spreads/README.md). All three corrected statements passed 43/43 each. The 240 wider controls had 22 overflows at the retained BIGINT cast. All 498 reads audited. The full suite passed 6,056 tests plus nine subtests. A final transport fix passed 72 focused tests, audit replay, lint and targeted type checks. No new blind score. | backend-ask-apps/exact-rate-spreads, US-141, local only |
| T-001. [Signed rate spreads](../trials/T-001/rate-spread/README.md) exposed 14 wrong figures, one invalid cell and one overflow. A separate exact control matched all 43 inputs. Verified 172 reads and 1,039 events. All 5,876 engine tests plus nine subtests, lint and targeted types passed, including the final product guard. No new blind score or spend. | qa/w0-rate-spread, US-141, local 38eee0f |
| T-001. [Integer products](../trials/T-001/integer-products/README.md) corrected 12 overflows on two retained LlamaIndex statements. The native veto on 36-11 remains. Verified 455 reads, 2,212 events and 846 offline responses. 5,812 engine tests plus nine subtests passed before the final ASCII guard. All 200 focused tests, including two extra cases, lint and targeted types passed after it. No fresh score or spend. | backend-ask-apps/exact-integer-products, US-141, local 21fd6f5 |
| T-001. [Calendar transfer](../trials/T-001/calendar-transfer/README.md) verified all 264 opportunities across 76 additional populations. The candidate corrected nine figures and 19 plans. Four read failures remain. Verified 9,501 events. All 5,650 engine tests and nine subtests, lint and targeted types passed. No new blind score or spend. | qa/w0-calendar-transfer, US-141, local 022bb6c |
| T-001. [Exact mean comparisons](../trials/T-001/exact-mean-comparisons/README.md) corrected seven wrong numbers in 36-14. Verified 567 reads, 3,973 events and 819 offline responses. The first native refusal remains. All 5,564 engine tests and nine subtests, lint and targeted types passed. No fresh score or spend. | backend-ask-apps/exact-mean-comparisons, US-141, local f958048 |
| T-001. [Active weeks](../trials/T-001/active-weeks/README.md) verified 648 authored figures and replayed all 36-14 attempts. The original native refusal stands. Two incorrect LangChain figures surfaced on additional rows. Verified 4,030 events and 792 offline responses. All 5,346 engine tests and nine subtests, lint and targeted types passed. No fresh score or spend. | backend-ask-apps/active-weeks, US-141, local b30a3e1 |
| T-001. [Filtered windows](../trials/T-001/filtered-windows/README.md) recovered 34-00 across 47 populations. The unsupported 36-10 plan remained blocked. Verified 535 reads, 63 planning failures, 16 unavailable observations and 738 offline messages. All 5,188 engine tests and nine subtests, lint and targeted types passed. No fresh score or spend. | backend-ask-apps/filtered-windows, US-141, local aba0c0d |
| T-001. [Projected percentages](../trials/T-001/projected-percentages/README.md) corrected nine wrong figures and one basis-point control. All six drafts of one question matched across 39 populations. Audited 468 Trino reads and 1,876 events. All 5,074 engine tests and nine subtests, lint and targeted types passed. No fresh score or spend. | backend-ask-apps/projected-percentages, US-141, local 99b04b4 |
| T-001. [Empty-set percentages](../trials/T-001/empty-percentages/README.md) verified 465 figures on 31 populations with 12 additional inputs. Corrected 20 repeat errors and 23 basis-point controls. Five more incorrect percentages remain. All 4,962 engine tests and nine subtests, lint and targeted types passed. No fresh score or spend. | backend-ask-apps/empty-percentages, US-141, local 196b137 |
| T-001. [Four-domain transfer](../trials/T-001/four-domain-transfer/README.md) checked 264 opportunities, 417 evaluations and 1,456 events. The same 46/64, 38/64 and 37/64 first-pass counts. Corrected one native repeat. Six wrong figures and six failed plans across both versions. All 4,884 engine tests and nine subtests, lint and targeted types passed. No fresh score or spend. | qa/w0-four-domain-transfer, US-141, local 9f6d305 |
| T-001. [Entity ranking](../trials/T-001/entity-ranking/README.md) verified 531 results on 59 populations with 21 additional inputs. Authored plans matched all ten archived values for 34-17 and 36-05. Verified 2,614 events and 684 offline responses. All 4,849 engine tests and nine subtests, lint and targeted types passed. No fresh blind score or model spend. | backend-ask-apps/entity-ranking, US-141, local ae6f105 |
| T-001. [Shorter shared guidance](../trials/T-001/concise-guidance/README.md) reduced 102 serialized templates by 15.93% in total. Verified 522 offline messages and 258 more templates on four older domains. All 4,771 engine tests and nine subtests, lint and targeted types passed. No spending, fresh model score or change to ordinary Ask. | backend-ask-apps/concise-guidance, US-141, local 1baa571 |
| T-001. [Minimum contributors](../trials/T-001/contributors/README.md) verified 228/228 authored counts across 38 populations on seven releases, including 36-11. The references agreed on 912 additional combinations and 5,544 exhaustive cases. Verified 1,345 events and 108 scripted replies. All 4,746 engine tests and nine subtests, lint and targeted types passed. No fresh model call or blind score. | backend-ask-apps/contributors, US-141, local 7f2911e |
| T-001. [Three-path comparison](../trials/T-001/candidate-adapter/README.md) verified 414 offline replies, 1,176 correct reads and 4,105 events. Includes 18 new input populations plus 18 earlier ranking inputs. Preserved questions still tie at 25/27. All 4,662 engine tests and nine subtests, lint and targeted types passed. No new blind score, spend or promotion. | qa/w0-candidate-adapter, US-141, local 85d71a2 |
| T-001. [Scoped labels](../trials/T-001/scoped-labels/README.md) verified 56 SQL templates, 616 correct reads and 616 blocks before planning on 66 populations. All 84 accepted SQL statements in the integer study were unchanged by this check. Verified 2,905 events. All 4,548 engine tests and nine subtests, lint, targeted types and independent review passed. No new blind score. | backend-ask-apps/scoped-labels, US-141, local 0a6e0e8 |
| T-001. [Group ranking](../trials/T-001/group-ranking/README.md) produced 330/330 correct figures for authored plans over 66 populations. Two legacy SQLite errors on additional large values are documented. Exact references agreed on 2,640 further combinations. Verified 2,047 events, 102 templates and 54 format checks. All 4,493 engine tests and nine subtests, lint, targeted types and independent review passed. No fresh model calls or blind score. | backend-ask-apps/group-ranking, US-141, local f68e7cb |
| T-001. [Weighted rates and signed differences](../trials/T-001/weighted-rates/README.md) corrected 17 wrong figures in 120 additional reads on four known questions. All 192 final checks matched, including 16 unchanged controls. Verified 312 answer reads, 2,353 distinct events and 40,328 local arithmetic comparisons. All 4,436 engine tests and nine subtests, lint, targeted types and independent review passed. No new model calls, blind score or promotion. | backend-ask-apps/weighted-rates, US-141, local commit 7e5104f |
| T-001. [Blind integer comparison](../trials/T-001/integer-holdout/README.md) at bd6c00a. Native, LangChain and LlamaIndex tied at 25/27 (92.59%). Each had two blocked proposals, six correct declines, no wrong figures or false acceptances and three identical repeat results. Independent review, full three-path replay, 504 answer reads and 2,017 distinct events verified. All 4,366 engine tests and nine subtests, lint and targeted type checks passed. No qualification. | qa/integer-holdout, US-141, local commit 45cfbe8 |
| T-001. [Integer and window regression checks](../trials/T-001/precise-integers/README.md) verified 48 final ratios, 38 window results and 85 authored examples across existing and new data. One interrupted validation retained. Separate control run found 12 fractional cells in the superseded compiler. All coordinators stopped. Engine suite passed 4,272 tests and nine subtests. Lint, targeted types, offline replay and independent review passed. No further paid calls or default change. | backend-ask-apps/precise-integers, US-141, local commit bd6c00a |
| T-001. [Blind study on four domains](../trials/T-001/scoped-holdout/README.md) at 119a2df. Native 46/64, LangChain 38/64, LlamaIndex 37/64. All missed one sparse window and accepted zero of 16 unavailable cases. Native returned a wrong repeat percentage. 258 settled calls and 2,678 distinct events verified. All 4,200 engine tests and nine subtests passed. Replay, lint, targeted types and independent review passed. No promotion. | qa/scoped-holdout, US-141, local commit c9f1cf1 |
| T-001. [Scoped native drafting](../trials/T-001/scoped-drafting/README.md) is opt-in. Extra independent populations exposed one empty total, leaving 13/16 on all eight for low native and 12/16 per library. A retrospective veto caught four prior attempts with no previous read lost. No new blind score, spend or deployment. | backend-ask-apps/scoped-drafting, US-141, local only |
| T-001. [Paired reasoning pilot](../trials/T-001/effort-pilot/README.md). With low effort native direct gave 14/16 exact answers and both libraries 12/16. Programs gave 8/16. All four had one false acceptance and no wrong figures. No qualification. All 187 requests settled. | qa/effort-pilot, US-141, local only |
| T-001. Optional event programs. Authored plans for all 28 prior numerical misses matched 308 checks. The 36 earlier successes matched 108 further checks. Thirty pair reads included three safe refusals. No new blind score or model spend. | backend-ask-apps/event-programs, US-141, [controls](../trials/T-001/event-programs/README.md), local only |
| T-001. [Calculation coverage](../trials/T-001/coverage-controls/README.md) flagged the five historical wrong figures while retaining all 36 exact answers on the two-schema study. Eleven authored plans matched both references in 88 reads. Earlier studies still have missed errors. No new blind score. | backend-ask-apps/calculation-coverage, US-141, local only |
| T-001. [Independent two-schema test](../trials/T-001/dual-shape/README.md) closed. Typed 36/64, five wrong. Native direct 35, LangChain 45 and LlamaIndex 44. Two direct unsafe attempts were blocked. No advancement. All 338 calls settled. | qa/dual-shape-holdout, US-141, local only |
| T-001. [Scoped related calculations](../trials/T-001/related-controls/README.md) passed 70 reads from ten authored plans on seven synthetic populations. Verified 218 parents, 1,156 details and 379 distinct events. Metadata visibility, role order, correction scope and bounds hardened after review. Opt-in only. No paid calls, app or default change. Replayed all earlier studies in the matched comparison series. Local engine suite 4,054 passed, 53 focused tests rechecked after prompt clarification. Lint, type checks, QA, security and UX reviews passed. Hosted checks pending. | backend-ask-apps/related-calculations, US-141, local commit 8e2758f |
| T-001. [Ordering and consecutive days](../trials/T-001/ordered-controls/README.md). New opt-in drafting instructions and deterministic compiler operations. All eight known misses matched on 12 populations each using authored plans. Three additional calculations matched in 30 reads including a 100,000-row source and seven less regular populations. Replayed all 687 audit events and previous studies. No new model requests, app change or default change. The latest measured planner result remains 52/60. All 4,001 local engine tests, lint, formatting, type checks, QA, security and UX reviews passed. Hosted checks pending. | backend-ask-apps/ordered-calculations, US-141, local commit 76a867d |
| T-001. [Guided event study](../trials/T-001/guided-events/README.md) on 76 new questions. Guided scored 48/60 in A against 49 for both libraries. In B, with one eligible correction at most per path and question, guided scored 52/60, LlamaIndex 49, LangChain 47 and native direct 46. Two wrong guided figures, no false accepts. No advancement. All 60 references varied under stress. No exact answer lost across five populations per domain. Replayed both reports, 304 prompts, 608 variants and earlier studies. Verified 4,956 distinct events and 623 model requests. Original rejected text hashes missing, collector fixed prospectively. No app or default change. Local suite 3,971 passed, then 36 focused checks passed including two more digest tests. Lint, types, QA, security and UX reviews passed. Hosted checks pending. | backend-ask-apps/guided-event-trial, US-141, local commit 5b0aa15 |
| T-001. [Calculation feedback](../trials/T-001/calculation-feedback/README.md) recovered 10/15 failures on known questions for a composite 45/50, below the requested threshold. Neither peer got a second attempt. Original scores and 14 refusals stand. Five calculations remained unusable. All 45 accepted plans held on four more populations per domain. All 50 answers varied. Verified 40 exact text controls and fixed the trial parameter order with 15 signed date checks. Replayed 4,474 prior request templates and reproduced the saved analytics, blind, composable and ledger results. Verified 2,837 distinct events in this and the original ledger study. Verified 35 separate authored controls for the five misses. No app or default change. All 3,937 local engine tests, lint, type checks, QA, security and UX reviews passed. Hosted checks pending. | backend-ask-apps/calculation-feedback, US-141, local commit d2477e1 |
| T-001. [Fresh ledger holdout](../trials/T-001/ledger-holdout/README.md) with 256 first attempts on 64 new questions and 2,835 visible rows. Calculation planner 35/50, native direct 38, LangChain 39 and LlamaIndex 40. The calculation planner missed 15 during validation. No incorrect figures or false acceptances for this planner. Label guard stopped one false acceptance each for native and LangChain. Both libraries miscounted bookings. Verified 462 answer reads, 1,531 distinct events, all 150 reference figures and 4,218 earlier prompts. Estimated EUR 0.485235. No advancement. All 3,886 engine tests, lint, type checks, QA, security and UX reviews passed locally. Hosted checks pending. | qa/ledger-holdout, US-141, local commit b680988 || T-001. [Composable calculations](../trials/T-001/composable-plans/README.md) on known questions improved 7 to 30/40 with 24 gains, one loss, three wrong figures, one false refusal and six unusable replies. Named all 12 missing nouns. All 40 authored controls agreed with two references. All 30 correct proposals held on 17 additional populations. Verified 52 model calls, 503 answer reads, 1,921 unique Trino events, 460 SQLite checks and 4,166 historical prompt checks. Development only, no peer rerun. All 3,870 engine tests, lint, formatting, types and three reviews passed locally. Hosted checks pending. | backend-ask-apps/composable-plans, US-141, local only |
| T-001. [Blind questions on joined releases](../trials/T-001/blind-releases/README.md) with 40 answerable questions and 12 missing facts. Guided got 7, native direct 26 and both libraries 28 exact. Every path correctly identified all missing facts. The guided language could express six requests outright and a seventh on the generated nonnegative data. Only 31 questions had any exact proposal. Verified 120 reference figures, 208 model calls, 285 reads and 1,009 audit events. No default change. All 3,818 local engine tests, lint, formatting, types, 3,958 historical request checks and three reviews passed. Hosted checks pending. | qa/blind-releases, US-141, local only |
| T-001. [Typed event analytics](../trials/T-001/typed-analytics/README.md) returned 473/500 exact figures versus 372 each for LangChain and LlamaIndex and 318 for native direct. It gave 17 wrong figures and accepted two unsupported requests. Only 296/307 correct on the shared subset versus 301 and 303 for the libraries. Separate guided trial on four new domains improved 82 to 99/100 and correctly declined all 60 gaps. Opt-in only. Replayed 2,720 model calls and 17,452 Trino events. All 24,000 additional compiler and scope checks passed. All 3,811 engine tests, lint, formatting, types, 1,238 historical request checks and three reviews passed locally. Hosted checks pending. | backend-ask-apps/typed-analytics, US-141, local only |
| T-001. [Print shop comparison](../trials/T-001/print-corrections/README.md) with equal correction budgets. Guided feedback raised exact answers from 16 to 25/32 for native, 23 to 30 for LangChain and 24 to 28 for LlamaIndex. All 24 unsupported attempts were refused. Native missed the literal check twice on `PaperColor`. Verified 200 model calls, 1,108 Trino events and 24 supplementary rate reads. No default change. All 3,744 engine tests, lint, formatting, types, 1,238 offline request checks and three reviews passed locally. Hosted checks pending. | qa/print-corrections, US-141, local only |
| T-001. [Width and eligibility comparison](../trials/T-001/profile-width/README.md) on PostgreSQL and MySQL. All 474 reads and 1,422 events verified on 612,336 synthetic rows. Grouping all fields won 141/144 timed pairs but increased traffic in 16/24 conditions. Grouping only text saved 26.52% of read traffic at eight bytes and 4.25% at 96 bytes. Neither variant met the memory and traffic checks across every required combination. Current reader preserved. All 3,730 local engine tests, lint, formatting, types, 1,038 offline request checks and three reviews passed. Hosted checks pending. | qa/profile-width, US-141, local only |
| T-001. [Independent write path assessments](../trials/T-001/write-paths/README.md) on 96 SQLite tables and 186,734 synthetic rows. Native ranking improved from 55/72 to 66/72, LangChain from 50 to 61 and LlamaIndex from 53 to 63. Native added two new false positives. A fixed order reached 64 but reduced distinct relevant coverage. No candidate passed. Original results and default preserved. All 3,724 local engine tests, lint, formatting, types, 1,038 offline request checks and three reviews passed. Hosted checks pending. | qa/write-path-evidence, US-141, local only |
| T-001. [Independent kiln holdout](../trials/T-001/kiln-holdout/README.md) on 1,045 synthetic firings. First attempts scored 11/28 for native, 23/28 with ranking advice and 22/28 for each library. The candidate lost a correct A10. On 17 paired rejections, advice on the second attempt recovered 15 against 9 with ordinary correction. Both missed A14 twice. All 32 unsupported requests were correctly refused. No default change. All 3,699 local engine tests, lint, formatting, types, 966 offline request checks and three reviews passed. Hosted checks pending. | qa/kiln-holdout, US-141, local only |
| T-001. [Relationship type warnings](../../packages/engine/README.md#type-warnings-on-named-relationships) now group FLOAT with numeric types and BOOL with BOOLEAN. Across 81 SQLite checks on 212,814 synthetic reference rows the change removed 18 spurious warnings, kept all 30 expected warnings and preserved orphan counts. All 18 archived relationships kept their classifications. All 3,687 local engine tests, lint, formatting, types, 788 offline template checks and three reviews passed. Hosted checks pending. | backend-ask-apps/join-type-families, US-141, local only |
| T-001. [Measured database traffic](../trials/T-001/profile-transfer/README.md) on PostgreSQL and MySQL. All 378 profile reads matched the independent reference, with 1,134 verified Trino events. On the larger eight-field cases splitting numeric from text cut stream bytes by 34.3%. Grouping all eight cut them by 17.2% and had the fastest checked median. Only the eight-field cases qualified under both memory measures. Retain the current reader pending broader tests. All 3,602 local engine tests, lint, formatting, types, 788 offline template checks and three reviews passed. Hosted checks pending. | qa/profile-transfer, US-141, local only |
| T-001. [Native drafting limits](../../packages/engine/README.md#selected-implementation). Direct construction allowed nine attempts in an offline replay. Both paths now enforce one to four total calls including the first draft (FR-ASK-02). Replaying each of the 56 historical rejections repeatedly through both paths gave 448 runs within budget and 672 invalid configurations rejected at construction, without live calls. Single-attempt exhaustion now uses the singular. Both wordings still classify correctly in the diagnostic. All 3,576 local engine tests, lint, formatting, types, 788 offline template checks and three reviews passed. Hosted checks pending. | backend-ask-apps/draft-attempts, US-141, local only |
| T-001. [Second attempts after a blocked link](../trials/T-001/visit-corrections/README.md). On 56 past failures across 28 distinct questions the ordinary correction recovered 28 and returned one wrong figure. Adding the ranking paragraph recovered all 56. Both paths repeated their own results on eight extra populations. All 425 reads and 1,812 audit events verified. The 112 new EU requests cost an estimated EUR 0.299921. All 3,562 local engine tests, lint, formatting, types, 788 offline template checks and three reviews passed. Hosted checks pending. | qa/visit-corrections, US-141, local only |
| T-001. [Registered service visits across two catalogs](../trials/T-001/service-catalogs/README.md). An experimental ranking paragraph raised native from 14 to 28 exact answers in 28 attempts. Both libraries reached 28 with lower median provider time and token cost than the candidate. All 16 missing facts were named. All 294 scored reads used both catalogs and matched independent references. Verified 1,037 events and 128 EU calls at an estimated EUR 0.257705. All 3,553 local engine tests, lint, formatting, types, 676 offline template checks and three reviews passed. Hosted checks pending. | qa/service-catalogs, US-141, local only |
| T-001. [Unavailable metadata and profiles](../trials/T-001/source-failures.md). Nine SQLite failures stopped before provider and planner calls. All six recovery checks passed after restoring the backing table. In 75 more cycles the profile read was denied after metadata succeeded, and every new request after restoring access succeeded. Native stops operational join failures and keeps driver diagnostics out of the exception chain. All 3,536 local engine tests, lint, formatting, types, 548 offline template checks and three reviews passed. Hosted checks pending. | backend-ask-apps/source-failures, US-141, local only |
| T-001. [Freshness at full precision](../trials/T-001/freshness-clock/README.md) corrected three false and three missed alerts in twelve synthetic Trino views. All three live checks found the five expected tables. Compared unzoned fields on the UTC clock. All 316 events, 3,484 local engine tests, lint, formatting, types, 548 offline template checks and three reviews passed. Hosted checks pending. | backend-ask-apps/freshness-clock, US-141, local only |
| T-001. [Profile example validation](../trials/T-001/profile-examples/README.md) stops malformed counts, collections and ambiguous names before the model. Drafting keeps valid siblings. Indexing the current observation reduces repeated lookups on wide tables. All 3,454 local engine tests, lint, formatting, types, 548 offline template checks and three reviews passed. Hosted checks pending. | backend-ask-apps/profile-examples, US-141, local only |
| T-001. [Independent locker scans](../trials/T-001/locker-definitions/README.md). With and without a glossary the trial-only ranking instruction scored 24/24 supported answers. With the plain catalog native scored 19, LangChain 23 and LlamaIndex 23. With definitions they scored 14, 22 and 23. Both libraries were faster at the HTTP median and cheaper. All 32 refusals named missing facts. Verified all 860 reads including 344 separate diagnostic answers and 2,625 audit events. The 224 EU calls cost an estimated EUR 0.368454. All 3,422 local engine tests, lint, formatting, types, 548 offline template checks and three reviews passed. Hosted checks pending. | qa/locker-definitions, US-141, local only |
| T-001. [Unseen train stops](../trials/T-001/station-order/README.md). Native gained seven supported answers without losses using one trial-only ranking instruction, from 6/20 to 13/20. LangChain scored 15/20 and LlamaIndex 16/20. All four named the missing fact 4/4, but four replies questioned location too. All 150 reads matched both references. All 477 events were verified. The 96 EU requests cost an estimated EUR 0.146927. No default change. All 3,412 local engine tests, lint, formatting, types, 324 offline template checks and three reviews passed. Hosted checks pending. | qa/station-event-order, US-141, local only |
| T-001. [Meter readings with tied dates](../trials/T-001/meter-order/README.md). On two passes over 16 questions native returned 10/32 exact answers, LangChain 30/32 and LlamaIndex 31/32. All named the missing fact 8/8. Native tried 21 unapproved self-relationships and one date calculation failed planning. All 213 permitted reads matched both references across three populations. The 120 EU calls cost an estimated EUR 0.189397. All 3,402 local engine tests, lint, formatting, types, 228 offline template checks and three reviews passed. Hosted checks pending. | qa/meter-event-order, US-141, local only |
| T-001. [Undelayed PostgreSQL and MySQL profiling](../trials/T-001/typed-profile/README.md) verified 266 reads and 798 Trino events. On 120 pairs grouping sets reduced tagged source SELECTs from 408 to 120, but 16 of 30 client medians got slower and processed bytes rose in 24 cases. Physical bytes were unavailable. Both queries accepted a category replacement with unchanged counts. Keep the current reader. All 3,388 local engine tests, lint, formatting, types, 108 offline template checks and three reviews passed. Hosted checks pending. | qa/typed-profile-cost, US-141, local only |
| US-007. Studio now confirms sign-out only after a direct 204. Refused or lost responses clear local account data and warn that the browser may still be signed in. Concurrent startup and sign-out clicks share their respective requests. Stale responses cannot restore a previous session after local sign-out. The new Chromium case simulated a refusal, reloaded a live account, retried against the local API and verified sign-out after reload. Passed 991 Studio tests, 22 Windows authentication snapshots, TypeScript, production build with a chunk-size warning, three reviews and 22 end-to-end cases on both Node 22.24.0 and 24.24.0. See the Windows runtime note below. Hosted checks pending. | frontend/sign-out-result, local only |
| T-001. [Six further catalogs](../trials/T-001/source-history/README.md) with 96 tables and 40,833 generated rows. With added owner, producer and readership, the native candidate gained 14 correct placements and lost 13, reaching 69 of 72. LangChain changed from 64 to 65, LlamaIndex from 69 to 68. No ranker improved in both orders. All 72 EU calls succeeded for an estimated EUR 0.197051. Keep review order unchanged. All 3,339 local engine tests, lint, formatting, type checks, 108 offline template and mapping checks and three reviews passed. Hosted checks pending. | qa/source-history, US-141, local only |
| L-123. The API rejects repeated session cookies before choosing an identity and requires exactly one Origin and CSRF field where applicable. Normal sign-in rotation, split cookie fields and idempotent sign-out still work. Eight new regressions. Local public API suite with embedded PostgreSQL passed 1,422 tests with one skip, one deselection and 14 warnings. Lint, formatting and three reviews passed. Hosted checks pending. | backend-structure/session-headers, US-007, local only |
| T-001. [PostgreSQL source load](../trials/T-001/postgres-load/README.md) reached eight simultaneous view queries with two Trino slots. On 16 ordinary profile frequency reads per arm, grouping sets reduced completed view executions from 64 to 16. The median fell from 797.91 to 583.28 ms, with a slower first solo comparison. All 32 ordinary results and four drift controls matched. First profile samples were lost. Repeat peaks were eight and two. Verified a deliberate 1,500 ms timeout and recovery. No change to the default reader. All 3,307 local engine tests, formatting, lint, type checks and three reviews passed. Hosted checks remain pending. | qa/pg-source-load, US-141, local only |
| T-001. [Six new catalogs](../trials/T-001/suggestions/README.md) with 96 labeled tables and 74,417 synthetic rows. The ranking candidate made 60 relevant placements in 72 slots over two orders, current native prefix 37, LangChain 59 and LlamaIndex 60. The candidate covered only two of six relevant empty tables. All three rankers repeatedly chose five misleading tables. All 36 EU requests completed for an estimated EUR 0.08856. Keep the candidate experimental. All 3,272 local engine tests, lint, formatting, type checks, 36 transport checks and three reviews passed. Hosted checks remain pending. | qa/discovery-ranking, US-141, local only |
| T-001. [Relationship checks](../trials/T-001/native-repeat/join-integrity.md) now reject contradictory counts before confirming a named link. All 17 named profiles passed replay. All 64 fresh SQLite populations agreed with independent membership and the small enumeration accepted exactly 139 of 1,375 count combinations. Eight generated Trino 484 queries matched, including one million references. Equal counts do not guarantee a consistent snapshot. All 3,216 local engine tests, lint, formatting, type checks and three reviews passed. Hosted checks remain pending. | backend-ask-apps/join-integrity, US-141, local only |
| T-001. A [contention test](../trials/T-001/admission/README.md) exposed six simultaneous native reads on one catalog. A shared Trino trial group held the peak to two. All 120 measured reads and 120 plans passed, with 960,000 physical input rows per configuration. Queues lengthened and some tails were slower. The report now separates outstanding and executing statements. Remote database concurrency remains unverified. All 3,065 local engine tests, lint, formatting, type checks and three reviews passed. | platform/trial-admission, US-141, L-012, not comparable to TPC results, internal use only |
| T-001. [Independent discovery audit](../trials/T-001/native-repeat/discovery-audit.md) reproduced all 115 native repeat counts. Of 97 extra tables, 89 are deliberate background tables and one is staging. NVIDIA suggested 116 background tables among 127 extras. Of 109 alerts beyond the six planted defects, 83 concern background dates. Business precision remains unknown. All 3,028 engine and 57 offline reference tests passed, with 61 stack or TPC-H tests deselected. Local lint, formatting, engine type checks and three reviews passed. | qa/discovery-audit, US-141, local only |
| T-001. On 32 new depot attempts the native candidate answered 31 exactly, current native 22, LangChain 23 and LlamaIndex 22. Across five sets the candidate cut wrong answers from 25 to one per 160 supported attempts but lost 14 correct supplementary results. Five checks failed, so it remains disabled. The 36 separate repeats located one shape rejection and three plan rejections. All 3,004 local engine tests, lint, formatting, type checks and three reviews passed. Hosted checks remain pending. | backend-ask-apps/scalar-scope, US-141, [measurements and decision](../trials/T-001/paired/scalar-scope.md) |
| T-001. Across 128 supported native attempts with each presentation, catalog definitions reduced false refusals from 15 to five. Exact answers rose from 98 to 104 but wrong figures rose from 14 to 15. On 32 fresh claims attempts with catalog definitions, native scored 30, LangChain 32 and LlamaIndex 31. The benchmark withheld all 11 unsupported SELECTs. All 2,939 engine tests, lint, formatting, type checks and three reviews passed locally. Hosted checks remain pending. | qa/definition-placement, US-141, [measurements and counterexamples](../trials/T-001/paired/placement.md) |
| T-001. Across 12 first-pass sets, native, LangChain and LlamaIndex matched 143, 145 and 160 of 192 supported questions. On 60 unsupported requests they proposed 0, 10 and 10 SELECTs. All three returned the same wrong numbers nine times. Verified fields raised exact counts to 153, 159 and 166. No routing changes. All 2,858 local engine tests, lint, formatting, type checks and three reviews passed. Hosted checks remain pending. | qa/paired-market-summary, US-141, [market comparison and limitations](../trials/T-001/paired/market.md) |
| T-001. A scalar prompt improved native from 21/32 to 32/32 exact fare answers on standard data and from 23/32 to 32/32 on boundary data. It missed one strict refusal label. A separate diagnostic exposed a wrong count of two instead of four on later lines. We kept both prompts unchanged. Both libraries were faster at the median and cheaper and proposed 11 unsupported SELECTs combined. No unsupported reads. All 2,837 local engine tests, lint, formatting, type checks and three reviews passed. Hosted checks remain pending. | backend-ask-apps/scalar-text-boundaries, US-141, [measurements and counterexample](../trials/T-001/paired/fares.md) |
| T-001. A shared text instruction lifted Ontaix from 13/24 to 23/24 exact packaging figures. All three paths reached 24/24 with verified fields. Across four conditions Ontaix declined all 32 unsupported requests. LangChain and LlamaIndex attempted 41 unsupported SELECTs combined. All 121 wrong cells on the six original populations were explained by final line feeds. Independent calendar checks confirmed the outcomes. All 2,795 engine tests, lint, formatting, type checks and three reviews passed locally. Hosted checks remain pending. | qa/mark-text-boundaries, US-141, [measurements and limitations](../trials/T-001/paired/marks.md) |
| T-001. A named missing field now fails the consistency check if its parent, property and matching column are visible. Replaying all 40 native print refusals on three releases kept the original outcomes and caught all 16 stale account claims, previously 11. Across 162 additional cases the revised check caught 54/54 conflicts and preserved all 108 controls without a full match. All 2,740 local engine tests, lint, formatting, type checks and three reviews passed. Hosted checks remain pending. | backend-ask-apps/qualified-gap-evidence, US-141, [measurements and limitations](../trials/T-001/paired/press.md#rechecking-a-refusal-after-a-release-change) |
| T-001. On 1,359 synthetic print jobs, explicit row conditions moved native from 15/20 to 17/20 on common requests. With the account field, native reached 23/28, LangChain 25/28 and LlamaIndex 27/28. Ontaix declined 40/40 unsupported requests. Each peer proposed eight unsupported SELECTs. All 88 wrong cells involved a final line feed. A separate pattern diagnostic passed 54/54. Original scores unchanged. All 2,706 engine tests, lint, formatting, type checks and three reviews passed locally. Hosted checks remain pending. | qa/press-release-evidence, US-141, [measurements and limitations](../trials/T-001/paired/press.md) |
| T-001. The opt-in one-figure check now accepts an explicit NULL branch for a matching count divisor. Across 13 populations, Trino matched 351/351 supported rates. The unsupported insurance substitution also passes the shape check and remained unexecuted. Additional counts exposed rounding errors near BIGINT limits. Median reads on six new draws took 153 ms, p95 6,296 ms under memory pressure. No prompt or ordinary Ask changes. All 2,673 local engine tests, lint, formatting, type checks and three reviews passed. Hosted checks remain pending. | backend-ask-apps/guarded-rates, US-141, [measurements and remaining risks](../trials/T-001/paired/rentals.md#replaying-conditional-rates) |
| T-001. Verified six additional fields on 1,540 synthetic hires. Across two passes, native exact figures rose from 22/32 to 29/32. LangChain reached 30 and LlamaIndex 32 with the fields. Both peers also attempted unsupported SQL twice each on that release. Ontaix declined all 12 missing-fact requests. No change to ordinary Ask or the original scores. All 2,612 engine tests, lint, formatting, type checks and three reviews passed locally. Hosted checks remain pending. | qa/rental-measure-bindings, US-141, [measurements and limitations](../trials/T-001/paired/rentals.md) |
| T-001. On four synthetic populations, median preparation for 20 questions fell from 12.671 s to 2.288 s. Median native draft time fell from 1.644 s to 1.126 s, with 22/32 correct figures against 25/32 for fresh profiles. Five paired responses changed type despite identical prompts. Ordinary Ask remains fresh. All 2,567 local engine tests, lint, formatting and type checks passed. Three reviews passed. Hosted checks remain pending. | qa/frozen-draft-profiles, US-141, [measurements, failures and limits](../trials/T-001/paired/profiles.md) |
| T-001. In two independent one-table tests with full context, native matched 9/16 repairs and 10/16 inspections, LangChain 8 and 14, LlamaIndex 16 and 15. Native gave fewer figures and no wrong values on these sets. Six previously successful drafts for three ticket questions failed later line-feed checks. Original results remain intact. All 2,515 local engine tests, lint, formatting, type checks and three reviews passed. Hosted checks remain pending. | qa/repair-glossary, US-141, [definitions and limitations](../trials/T-001/paired/definitions.md) |
| T-001. All six rate drafts included deliveries without promised dates in the denominator. Each path matched M01 in 4/14 generated cases. An independent calculation with the exclusion matched 14/14. Keep this failure separate from the reference scores. All 2,488 engine tests, lint, formatting, type checks and three reviews passed locally. Hosted checks remain pending. | qa/repeat-rate-controls, US-141, [denominator checks](../trials/T-001/native-repeat/README.md#when-a-matching-percentage-hides-the-wrong-denominator) |
| T-001. Fresh native discovery on 147 tables met the numerical P1 thresholds with 98/98 named bindings, 17/17 relationships and six exact defect counts. Another 97 table suggestions and 109 findings remain ungraded. Preserving typed decimals corrected a checker error on Q13. All 37 rechecked drafts met numeric tolerances. Receipt semantics and gap scoring still need independent checks. All 2,482 local engine tests, lint, formatting, type checks and three reviews passed. Hosted checks remain pending. | qa/native-remeasurement from 2b5725b, US-141, [measurements and caveats](../trials/T-001/native-repeat/README.md) |
| T-001. The scalar check now accepts integral rounding. On 20 new numeric parcel questions LangChain answered 20, LlamaIndex 18 and selected native 16 in one attempt. Standard corrections recovered two. Event guidance recovered three but supplied one wrong total. Keep standard instructions. All 27 extra rate checks matched. The first A13 batch of three calls was lost and repeated. All 2,424 local engine tests, lint, formatting and type checks passed. Hosted checks remain pending. | backend-ask-apps/rate-rounding, US-141, [parcel comparison](../trials/T-001/paired/README.md#rounded-rates-and-one-correction) |
| T-001. Event guidance recovered two visit answers but lost the rent sum on both passes. Selected native answered 13/16, the candidate 14, LangChain 12 then 10 and LlamaIndex 10 twice. All 40 necessary declines named the missing fact. A new unmatched visit exposed one coincidental match. Keep the candidate in the trial. All 2,349 engine tests, lint, formatting and type checks passed locally. Hosted checks remain pending. | qa/event-grain, US-141, [event comparison](../trials/T-001/paired/README.md#counting-entities-across-dates) |
| T-001. Single-aggregate trial checks retained all 675 correct archived drafts and caught three wrong outputs. One correction fixed the earlier manufacturing A10 on six populations. On 16 new aggregate questions native scored 12, LangChain 14 and LlamaIndex 13. All declined four missing facts. No new shape error triggered the correction. All 2,327 engine tests, lint, formatting, type checks and three reviews passed locally. Hosted checks remain pending. | backend-ask-apps/single-aggregate, US-141, [aggregate evidence](../trials/T-001/paired/README.md#one-aggregate-per-question) |
| T-001. On 24 unseen manufacturing questions, selected native and LlamaIndex answered 16 of 18, original native 15 and LangChain 14. All four declined six appropriate requests. Excluding one ambiguous question, three paths tied at 15 of 17. Check scalar output shape and latest-event ties next. | qa/independent-manufacturing, US-141, [blind study](../trials/T-001/paired/README.md#blind-manufacturing-comparison) |
| T-001. Native drafting now distinguishes literal text from state codes and counts entities at the requested level. The Trino trial checks distributed plans for nested selects. With factory defaults the follow-up returned 69 of 72 exact answers and declined all 24 missing-data requests. Three calendar comparisons remained unavailable. No deployment. | backend-ask-apps/verified-drafting, US-141, [follow-up](../trials/T-001/paired/README.md#follow-up-native-checks) |
| T-001. A paired study of 624 responses on 96 synthetic questions found 32 of 36 exact scalars for the revised prompt on the first pass and its repeat. The original scored 28 then 29, LangChain 31 then 31 and LlamaIndex 29 then 32. Both frameworks had lower estimated token costs per pass. P1 and P2 remain open. | qa/paired-sql-comparison, US-141, [protocol and results](../trials/T-001/paired/README.md) |
| T-001. The owner delegated D-186. ADR 0008 now selects native for discovery, drafting and answerability. The package factory uses the supplied model and data plane with no vendor fallback. The adapter remains for comparisons. P1 still needs fresh proof. No deployment. | backend-ask-apps/engine-decision, US-141, [decision](../adr/0008-engine-adapter-and-trial.md) |
| T-001. A new trial filter held back 406 incorrect property choices across 2,696 independent synthetic decisions. It kept all 666 correct choices and still made 528 errors. Two more permissive rules reached 77 of 77 archived properties but introduced false matches on fresh cases. All 2,207 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/property-storage-evidence, local commit 93b1468, US-141, [measurements](../trials/T-001-engine.md#property-storage-evidence) |
| T-001. A separate discovery score now requires the correct parent and an uncontested location. It found 37 supported NVIDIA properties among 42 correct locations and 6 supported physical joins among 12 matches. Replays reject inconsistent evidence. All 2,125 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | qa/discovery-support, local commit a4325b5, US-141, [measurements](../trials/T-001-engine.md#supported-discovery-locations) |
| T-001. Failed discovery replies can no longer choose a table, field or join. The two adapters passed 1,006 independent checks, up from 237. In the 147-table replay, inserting 98 failed alternatives changed no valid binding or prompt. All 2,095 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/discovery-response-checks, local commit 1de2b8c, US-141, [measurements](../trials/T-001-engine.md#failed-discovery-responses) |
| T-001. Trino validation now requires a single true boolean. Across 425 independent planner checks, the 64 reads after invalid plans and 82 inappropriate retries fell to zero. Actual Trino replays preserved every original judgment and all 12 generated profiles. All 1,959 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/plan-validation, local commit 788df60, US-141, [measurements](../trials/T-001-engine.md#explicit-plan-approval) |
| T-001. Discarded contradictory provider replies and stale claims that a visible field was missing. Independent checks removed 21 false refusal credits and retained all 72 legitimate refusals. Replay rejected 312 conflicting variants and retained 78 consistent controls. All 1,908 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/refusal-consistency, local commit 5fc854d, US-141, [measurements](../trials/T-001-engine.md#conflicting-answers-and-visible-fields) |
| T-001. A retry now checks exact references through set comparisons, grouped keys, arrays and indirect equality. All 88 lossy proposals stopped before planning and all 60 valid controls passed. On 46,223 new invoices, eight fixed corrections matched every expected ID and eight exhausted retries produced no gap. All 1,701 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/typed-retry, local commit 041faaa, US-141, [measurements](../trials/T-001-engine.md#invoice-reference-retries) |
| T-001. Reversing competing table proposals changed 16 of 64 decisions before the fix and none after. Independent cases kept all 32 probes backed by declared keys. The 147-table replay removed three repeated NVIDIA findings and kept all 113 distinct ones. All 1,651 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/discovery-parent-choice, local commit d36ee0c, US-141, [measurements](../trials/T-001-engine.md#competing-discovery-proposals) |
| T-001. Both adapters check discovery names before provider calls. In 218 independent cases all 143 invalid inventories stopped and 75 valid ones passed. The 147-table replay kept the same prompts, bindings, findings and read counts. All 1,603 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/discovery-profile-scope, local commit 885f855, US-141, [measurements](../trials/T-001-engine.md#checking-profiles-before-discovery) |
| T-001. Numeric scores now require evidence from each required catalog. All 364 independent grading checks passed. On 49,152 synthetic invoices, the line comparison tied the correct count three times and earned no credit. The separate text comparison matched every required ID. Original judgments are unchanged. All 1,460 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | qa/required-draft-sources, local commit 638f99b, US-141, [measurements](../trials/T-001-engine.md#source-evidence-for-a-matching-figure) |
| T-001. A count before grouping cut combined SQL Server and MySQL CPU by 62% and bytes sent by 77% on the synthetic databases. Metadata and profile reads went from 32 to 38 statements per question. All 15 prompts matched and all 12 generated relations agreed with direct counts. All 1,336 engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | qa/connector-work, local commit c4324d4, US-141, [measurements](../trials/T-001-engine.md#database-work-for-draft-examples) |
| T-001. Both adapters check supplied bindings before lookup or provider calls. All 1,860 independent binding checks and 216 additional metadata checks passed. The typed replay withheld one unsafe conversion. The separate text comparison returned exactly 1,380 invoices. All 1,288 local engine tests, lint and type checks passed. Hosted checks are pending. | backend-ask-apps/release-binding-check, local commit f692852, US-141, [measurements](../trials/T-001-engine.md#checking-release-bindings-before-adapter-calls) |
| T-001. Original and qualified SQL must agree with the recorded release check. Verified 189 report variations and two independent sets of 210 cases. All 27 original SQL results and 30 judgments matched. All 1,229 local engine tests, lint and type checks passed. Hosted checks are pending. | qa/verify-draft-catalog, local commit f15405e, US-141, [measurements](../trials/T-001-engine.md#verifying-saved-sql-against-the-release) |
| T-001. Mandatory join keys. Independent checks refused 324/324 invalid links (20 previously), kept 168/168 valid links and matched all 4,496 rows across 144 queries in both SQLite and Trino. All 1,133 local engine tests, lint and type checks passed. Hosted checks are pending. | backend-ask-apps/approved-join-conditions, local commit 226cab5, US-141, [measurements](../trials/T-001-engine.md#mandatory-links-in-drafted-joins) |
| T-001. Full discovery and drafting runs preserve the originals. Concurrent writers retained 128 of 128 Windows and 256 of 256 Linux test reports. The verifier checked all four pairings without writes. All 1,050 local engine tests, lint and type checks passed. Hosted checks are pending. | qa/preserve-primary-runs, local commit 6e0dea6, US-141, [measurements](../trials/T-001-engine.md#preserving-both-controls-on-a-repeat) |
| T-001. Trino returned 1,728 of 1,728 generated state strings exactly. An independent set recovered 1,917 state pairs. The reference catalog text and types stayed identical. All 1,028 local engine tests, lint and type checks passed. Hosted checks are pending. | backend-ask-apps/state-values, local commit 132f56b, US-141, [measurements](../trials/T-001-engine.md#state-values-in-native-prompts) |
| T-001. On 15 paired requests the selected reader reduced statements from 555 to 480 and Trino CPU by 43%. All prompt pairs agreed. Peak statement memory rose. Kept ERP and files on the ordinary reader after broader tests. All 983 local engine tests, lint and type checks passed. Hosted checks are pending. | backend-ask-apps/bounded-draft-profiles, local commit 942a4e3, US-141, [measurements](../trials/T-001-engine.md#bounded-value-groups-for-drafting) |
| T-001. A count-only release now works even with no visible fields. Trino validated 21 row counts. The checker withheld 42 physical wildcards before planning. All 27 original SQL results and all 30 judgments agreed. All 936 local engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/release-projections, local commit 52302e9, US-141, [measurements](../trials/T-001-engine.md#drafts-on-filtered-releases) |
| T-001. Fresh profiles fixed stale examples on changing releases. On two unchanged requests in Trino 484, each prompt matched its earlier version. The first request read 75 columns instead of 137. Total statements rose from 48 to 74. Ambiguous join types stop before planning in 16 regression cases. All 858 local engine tests, lint and type checks passed. Hosted checks are pending. | backend-ask-apps/current-draft-hints, local commit a6b4c2f, US-141, [measurements](../trials/T-001-engine.md#value-hints-for-each-question) |
| T-001. On Trino 484, four requested tables returned 27 metadata rows instead of 692. Thirty tables returned 428 instead of 2,036. Profiles on all 147 tables retained counts, dates and value sets. All 829 local engine tests, lint and type checks passed. Hosted checks are pending. | backend-ask-apps/scoped-metadata, local commit b88e19c, US-141, [measurements](../trials/T-001-engine.md#metadata-read-by-the-trial-adapter) |
| T-001. On 147 fixed synthetic tables, sharing identical directed join counts reduced the three-control comparison from 243 to 212 submissions. All discovery results, counts and 15 selected draft outcomes matched. Standalone discovery is unchanged. All 801 local engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | qa/frozen-join-probes, local commit 57ec785, US-141, [measurements](../trials/T-001-engine.md#sharing-evidence-on-unchanged-sources) |
| T-001. Both scorer versions passed 1,653 ordinary numeric checks. On 7,008 long decimal cases the revised scorer fixed 315 false accepts and 284 false rejects. A read-only check verified all 30 original judgments against the reference volume. Both file checksums stayed unchanged. All 779 local engine tests, lint and type checks passed. Hosted checks are pending. | qa/verify-drafting-archives, local commit fc0bfc5, US-141, [measurements](../trials/T-001-engine.md#numeric-scoring-and-report-verification) |
| T-001. On 192 synthetic refusal cases the earlier scorer accepted 48 unsupported answers. The first revision accepted none and missed eight valid key labels. After correction all 192 matched, followed by 528 of 528 on a fresh set. All 30 archived judgments and 15 hybrid selections stayed unchanged. All 712 local engine tests, lint and type checks passed. Hosted checks are pending. | qa/refusal-scoring, local commit 20fd118, US-141, [measurements](../trials/T-001-engine.md#scoring-a-named-refusal) |
| T-001. The native engine stopped eight unusable SQL responses before planning and rejected eight unsupported catalog refusals. Two provider denials ended after one request each. NVIDIA coverage now rejects contradictory evidence. All 618 local engine tests passed, including 89 new cases. Lint, type checks and three reviews passed. Live provider and hosted checks are pending. | backend-ask-apps/answerability-evidence, local commit c073219, US-141, [measurements](../trials/T-001-engine.md#incomplete-answers-and-missing-evidence) |
| T-001. On fixed synthetic rankings the NVIDIA adapter selected 21 of 21 supported mappings and withheld 12 of 12 unsupported ones. Previously it selected 3 correctly and withheld 6 correctly. Both runs made 37 intercepted requests. All 529 local tests, lint, type checks and three reviews passed. A new live export and hosted checks remain unverified. | backend-ask-apps/grounded-properties, local commit 249a6c5, US-141, [measurements](../trials/T-001-engine.md#ranked-discovery-on-the-selected-parent) |
| T-001. The four-source replay recovered 6 of 6 exact defects on hybrid and native proposals and 4 on NVIDIA proposals. Verified both join endpoints, overlap and 110 distinct missing invoice IDs. All 15 drafting judgments, eight join stress cases and 16 access checks matched. All 471 local engine tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/join-evidence, local commit 36ee761, US-141, [measurements](../trials/T-001-engine.md#checking-both-ends-of-a-join) |
| T-001. The revised hybrid retained 75 correct archived properties and sent two conflicts for review. In the independent repeat on 2,048 generated decisions, wrong choices fell from 480 to 240 and correct choices from 1,312 to 1,228. Review grew from 256 to 580. All 429 local tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/property-conflicts, local commit b574527, US-141, [comparison](../trials/T-001-engine.md#conflicting-property-proposals) |
| T-001. On 12,000 synthetic receipts the archived NVIDIA Q10 SQL selected 7,000 in Trino against 1,000 R09 matches. The event diagnostic now excludes that alternative. All 15 primary choices are unchanged. All 410 local tests, lint, type checks and three reviews passed. Hosted checks are pending. | backend-ask-apps/event-missing-values, local commit 3ca75fa, US-141, [measurements](../trials/T-001-engine.md#blank-and-absent-delivery-notes) |
| T-001. The two offline previews matched on all 15 questions and on Q04 and Q05 alone. Both adapter requests carried the same definitions on a separate fixture. Changing the scoring key stops a run before startup. All 404 local tests, lint, type checks and three reviews passed. Provider runs and hosted checks are pending. | backend-ask-apps/metric-context, local commit 6933303, US-141, [comparison](../trials/T-001-engine.md#comparing-drafts-with-the-same-definitions) |
| T-001. On 1,635 deliveries the saved drafts matched M01 in 4 of 14 cases per engine. The original questions omitted the exclusion. A separate diagnostic matched all 14. SQLite and Trino agreed on all 42 outputs. All 384 local tests, lint, type checks and three reviews passed. Hosted checks are pending. | qa/delivery-rate-holdouts, local commit 7137aa0, US-141, [measurements](../trials/T-001-engine.md#delivery-rates-with-missing-promises) |
| T-001. Local scope checks preserve the catalog verdicts for all 27 original SQL drafts. Six forms of a query matched every expected ID on 30,000 synthetic shipments in Trino 484. Numeric casts and trimming stopped before planning. All 372 local engine tests, lint, type checks and three reviews passed. Private publication and hosted checks are pending. | backend-ask-apps/scoped-reference-joins, local commit e9af2e6, US-141, [measurements](../trials/T-001-engine.md#reference-checks-across-query-blocks) |
| On 2026-12-19 at 15:05 Paris GitHub reported public visibility, contrary to A-001 and L-005. Still public with read access on 24 December at 01:13 Paris. Retain new work locally while that discrepancy is open. The local branches above build on one another. The newest is at the top. | A-001, L-005 |
| Owner consent to pursue the external trial is recorded. At 11:01 Paris on 21 December the Power Platform API listed zero environments for the signed-in identity. No public gateway or external agent was created. | D-186, T-001, T-004 |

## Next
The [multistage comparison](../trials/T-001/pipeline-five/results.md)
failed both thresholds. Replay offline with trial.pipeline_replay.
Preserve every marker and reply in .engine/pipeline-captures-4c3a54e
and checks in .engine/pipeline-five-bc8025f. Never resend a position.
Keep 4a18ae4 frozen on backend-ask-apps/plan-synthesis.
New development stays isolated on backend-ask-apps/span-composition.
Test inherited proposals on the wording checks and compare coverage on
familiar hard questions before any new blind dispatch.
Reuse identical responses. Freeze the next candidate before new
independent authorship and fresh populations. Keep the [safety and
confirmation rules](../trials/T-001/pipeline-five/protocol.md).
No production change, hosted benchmark spend or public upload.

The [operation study](../trials/T-001/operation-five/results.md)
failed both the minimum accuracy and peer comparison. The read-only
replay is trial.op_replay. Keep every sent marker and private response
in .engine/operation-five-captures-7aec9bc. No redispatch. A failed
validation may lack a resource group. Keep that evidence separate
from successful reads and preserve all guards in the next protocol.

The [native diagnostics](../trials/T-001/operation-five/composition.md)
tested three opt-in versions through c0f0678. The review step improved
known requests. No blind request reached it. Keep the candidate off
the production path. Develop reusable typing for multistage calculations
and missing populations. Use new independent requests after a freeze
and retain the same five-way thresholds. Do not select questions by
coverage. No upload or hosted benchmark spending.

Earlier entries below are historical.

The [operation-level screen](../trials/T-001/frame-calibration/results.md)
passed the development rule at 28/30 with six named refusals, zero
false acceptances and three exact repeats. The model declined the
two station requests about daily peaks and the range across networks.
All 225 authorized reads matched. No blind or competitive win.
Keep .engine/frame-captures and .engine/frame-calibration-2ce9e3e
private. Never resend those 33 positions. No hosted cost.
Independent review passed. All 3,038 focused tests, 54 subtests,
13 offline verifiers, engine lint, formatting and type checks passed.

Next, freeze all five handlers, new synthetic populations and the
decision criteria before any independent authors see the brief.
Keep the same primary score, strict wins over all four applications,
safety and witness checks and the separate confirmation requirement.
Use no real data, no hosted study and no public upload. At 08:15
Paris the repository remained public and read-only. Prior entries
below are historical.

[Intent transfer results](../trials/T-001/intent-five/results.md)
closed. Reject 333cbd8. All five configurations scored 0/15 on
fresh requests. Ontaix could only abstain even on the three missing
facts. No native reads. Every peer attempted every missing fact.
The study withheld all 12 attempts including seven admitted proposals.
Of 142 query attempts, 43 failed at planning. Peers returned 80
wrong figures on 99 actual reads. Independent review verified all
scores, 773 audit events and 90 one-call captures. Never resend
i-x20/intent-five-333cbd8. No hosted cost or readiness claim.

Next, start from the reviewed local qa/intent-five checkpoint.
The rule that the entire question must match before the model can
propose anything prevented any correct answer again. Change this
interface. Keep complete checked plans. When absent, extract small
typed operations from the question and release, then have the model
propose their roles and combinations in one call. Avoid a fixed list
of whole requests. Preserve scope, reject ambiguous combinations and
ground each missing fact in the original wording. Use the same typed
compiler and final authorization. No raw statement channel. Prior
free-form programs, unrestricted expression fields and closed
whole-question readers all failed on fresh meanings. See the
[research and experiment proposal](../trials/T-001/intent-five/results.md#next-experiment).

Test signed magnitude, grouping before a threshold, combining visible
parent amounts exactly once, active-day denominators, calendar
boundaries and essential unavailable facts. Treat these 15 questions
as regressions. Use separately authored development tasks to assess
transfer before the next blind freeze. Preserve every failure.
Run the next full comparison on new data and changed meanings.
Keep all five installed configurations, all T-001 criteria and the
14/15 plus four strict wins and separate confirmation requirement.

At 08:13 Paris on 22 December GitHub remained public with read-only
access. No open PRs. Main CI 50760627724 passed on c52bf56.
No upload. The local model and isolated Trino stopped. All 2,563
focused tests, 54 subtests, Ruff across 907 engine files, engine
and targeted Pyright and twelve offline verifiers passed.
Older next steps below are historical.

[Typed clause screen](../trials/T-001/clause-calibration/results.md)
closed. Candidate 05f808a passed on development data. 12/12 prior
paired calculations, 15/15 contrasts, 6/6 missing dependencies,
6/6 explicit abstentions on ambiguity and 3/3 exact repeats.
No attempted answers on missing or ambiguous cases. All 270 reads
matched on eight primary populations and a nonzero witness per
calculation. Independent review confirmed the results. All 42
local calls received one response. Do not retry any markers in
i-x20/clause-calibration-registration. EUR 0 in hosted cost.

The previous 0/15 blind loss remains. No competitive claim. The
model agreed with every proposed measure. Across 75 numerical
questions from portable, grounded, semantic, role, paired and
clause banks, the current reader offered 48 plans. Adding a simple
“Please ” removed all 48. A plan alone earns no credit. Preserve
the original question through review and authorization. Handle
neutral request wording and recover only independently checked
historical plans that cannot override an ambiguity or a conflict.
Use all earlier banks as regressions. Next, freeze the strongest safe
candidate before new independent five-way questions on fresh
synthetic populations. Keep all original scores, even on requests
that offer no correct option, and require independent replication.

At 06:26 Paris on 22 December GitHub remained public with read-only
access. No open PRs. Main CI 50760627724 passed on c52bf56.
No upload. Local model and isolated Trino stopped. The focused run
passed 2,329 tests and 54 subtests. The additional response-digest
regression and all six original replay tests passed together.
Ruff across 886 engine files, engine and targeted Pyright and
eleven offline replays passed. The older next steps below are historical.

[Paired five-way study](../trials/T-001/paired-five/results.md)
closed. Reject b69aae7. All 90 live local requests captured once.
Never resend i-x20/paired-five-b69aae7. On fresh meanings Ontaix
scored 0/15, LangChain 1, LlamaIndex 1, Haystack 3 and Pydantic AI
3. The last two fell to 2 each on the extra witnesses. The native
reader allowed no calculation and no correct refusal. Zero native
reads. No evidence of numerical safety. All peers attempted all
three missing facts. No such attempt ran. Independent review verified
931 events, 160 reads and all scores. Keep these questions and data
as regressions. Preserve earlier results. No promotion or replication.

Next, start from the local qa/paired-five result checkpoint. Improve
the typed reader before changing the model. Start with two-sided
bounds on one field, exact rates with positive denominators and
safe signed sums. Carry the requested measure and grain through
typed projections instead of requiring a literal final expression.
Then cover conditional groups, multiple comparisons, calendar
boundaries, tied ranks and missing dependencies in conditions.
Use supported typed steps wherever possible. Test independent
wordings, swapped roles, unauthorized scope and arithmetic limits.
Check known-bank plan coverage separately from end-to-end accuracy.
Keep the same authorizer and exact refusal scorer. Recompute answers
through both references and isolated Trino. Preserve every failure.
Freeze another candidate before new blind questions.

At 05:29 Paris on 22 December GitHub remained public and read only.
No open PRs. Main CI 50760627724 passed on c52bf56. No upload or
hosted cost. Local model and isolated Trino stopped. All 2,031
focused tests plus 35 subtests, Ruff across 862 engine files,
engine and targeted Pyright and ten offline replays passed.
Earlier next steps below are historical.

[Count subject calibration](../trials/T-001/subject-calibration/results.md)
closed. Candidate 1dad0c2 passed the development screen. Correct on
25/30 familiar calculations and 5/6 named refusals, 30/36 overall.
No incorrect figures on 252 reads. No attempted answers on missing
facts. Independent review confirmed the results. Preserve every
sent marker under i-x20/subject-calibration-registration. Do not retry.
Run a new independent five-way comparison with changed meanings and
new paired sparse and dense populations. Freeze before authors see
the release descriptions. Keep the 14/15 requirement, strict wins
over each peer and independent replication. Historical screens
below are superseded for next steps. No readiness claim.

At 03:47 Paris on 22 December the repository remained public and
read only. No PRs open. Main CI 50760627724 passed on c52bf56.
No upload or hosted cost. Local model and isolated Trino stopped.
All 1,876 focused tests, Ruff across 843 engine files, engine and
targeted Pyright and nine offline replays passed.

[Business measure calibration](../trials/T-001/business-calibration/results.md)
closed. Candidate 2dd0346 improved from 4 to 20 of the same 30 numerical
requests. Only 1/6 justified refusals, no false acceptances or wrong
figures. Overall 21/36 with 8/15 on the familiar wording bank. Rejected.
Two reasons were plausible but failed the frozen matcher. No change to
earlier scores or Ask. Do not rank these development results against
earlier peer scores. All 207 reads and 1,054 events verified. No hosted cost.
Private sent markers in i-x20/business-calibration-registration.
Never resend. Independent review confirmed all figures and rejection.

Resume from the reviewed local qa/business-output checkpoint. For
unavailable facts, propose only unreleased noun phrases actually present
in the question. Check the noun following a count request, possessive
wording and harmless quantifiers such as distinct. Keep abstention,
exclude released fields, refuse unresolved semantics and test unrelated
qualifiers. Never read scoring aliases during generation. Keep the
registered matcher unchanged. Five comparisons picked locations instead
of the entities under comparison. Highlight which noun the original
question asks to count. Preserve all earlier outcomes and the same
screen on the 36 known originals and three repeats. Once passed,
prioritize a fresh independently authored five-way comparison with
changed meanings and new populations, then confirmation if qualified.
Multistage rankings and some event synonyms remain unsupported.
Do not declare readiness on a development bank.

At 02:53 Paris on 22 December GitHub remained public and read only, no
open PRs. Main CI 50760627724 passed on c52bf56. No upload. Both model
and isolated Trino stopped. All 1,822 focused tests, Ruff across 837
engine files, engine and targeted Pyright and eight offline replays
including trial.business_replay passed.

[Output selection development](../trials/T-001/mention-calibration/results.md)
closed. Candidate 453c7ba rejected. A typed interpretation was possible
for 26/30 familiar calculations. The model chose event count on 30/39
calls and agreed with only four of those 26 originals. The six attempted
answers to unavailable facts were all blocked. No figures were wrong on
the 54 authorized reads including repeats and witnesses. Offline replay
trial.mention_replay verified 379 events. No blind or peer score change.
Private markers in i-x20/mention-calibration-registration. Never resend.
The model and isolated Trino coordinator stopped. Hosted cost EUR 0.
Independent review confirmed the rejection. All 1,752 focused tests,
Ruff on 831 files, engine and targeted Pyright and seven offline replays
passed.

Next start from the reviewed local qa/mention-planning checkpoint.
Keep the typed readers and the shared guards. Replace the generic
report labels with the actual released business measures. Present
the question as plain text in the last user message. Require the model
to discriminate distinct entities, event counts and amounts, and
identify unanswerable facts without offering substitute quantities.
Preserve the registered threshold on the 36 known originals and three
repeats. After it passes, prioritize a new full five-way comparison.
No deployment or promotion based on development or historical wording.

[Five-way wording development](../trials/T-001/role-five/results.md)
closed. Candidate d7cbcbc rejected. Registration 69d773d. The 15 independent
rewordings of known meanings gave Ontaix 0, LangChain 3, LlamaIndex 3,
Haystack 2 and Pydantic AI 2. Ontaix allowed a calculation on just one of
12 answerable originals and abstained on all 18 calls. The four peers
attempted all 12 missing facts. Six passed admission and none ran. All
90 captures and sent markers remain private in role-five-d7cbcbc in i-x20.
Never resend. Verified 1,100 events, 184 primary reads including repeats
and 21 witnesses on the isolated coordinator. Every prior score stands.
Development only. No hosted cost or production change.

Resume from the latest reviewed local qa/role-bound-model commit.
Stop requiring an exact parse of the entire sentence before allowing
any answer. Try a compact typed assignment of release-linked mentions to
report, scope, comparison operands and event roles. Verify each quantity,
signed threshold, boolean scope, date direction and group key locally.
Keep missing facts and abstention available without offering one literal
response as the only concrete example. Never drop unresolved business
conditions. Preserve typed compilation and a single authorization path.
Test the available response forms ahead of generation. Use familiar
requests for development only. Register an improved candidate before
new questions. Continue to require a full five-way test on new meanings
and independent confirmation before considering a production change.

At 01:20 Paris on 22 December GitHub was public and read only with no
open PRs. Main run 50760627724 at c52bf56 passed. No upload. Both model
and Trino stopped. The registered checkout passed all 8,391 engine tests
and 237 subtests. The final focused run with archive tests passed 1,540,
Ruff on 819 files, engine and focused Pyright, and six offline replays
including trial.role_replay. Independent review recalculated the outcomes
and cleared retention as rejected evidence.

[Typed expression development](../trials/T-001/field-calibration/results.md)
closed. Candidate 67f9ba5 fails the predeclared six-calculation screen.
Keep all 21 private replies and markers in field-calibration-67f9ba5
in i-x20. No retries. Verify with trial.field_replay. One calculation
matched all nine authorized reads. Two valid named refusals, zero attempts
on absent facts, 136 events. No fresh score or change to Ask. Hosted EUR 0.

Next, start from the latest reviewed local qa/typed-expressions commit.
Prioritize general fixes for incorrect calculations. Check reversed distinct
comparisons, preserve the side bearing each predicate and reject an OR
that escapes a shared restriction. The model copied a missing-name
placeholder nine times. Remove the literal placeholder. Present just
the relevant operation form. Resolve exact unambiguous release aliases
to typed roles without passing fragments to SQL. Preserve unsupported
semantics, plan and scope checks. Test on development data and register
new independently worded development requests before any inference.
Exclude all known questions from later blind trials. The current blind
result still stands. Require a stronger candidate before the next
full five-way study and keep the original thresholds and confirmation.

At 23:40 Paris on 21 December GitHub still reported public, read only,
no open PRs and a successful main run 50760627724 at c52bf56. No upload.
The local CPU model and isolated Trino coordinator have stopped.
The final focused run passed 1,336 tests. Ruff passed on 799 files
and Pyright passed on the engine and focused trial paths. The four
earlier offline replays and the 136-event development replay all passed.
Independent review cleared keeping these results as rejected evidence.

[Clause planning checks](../trials/T-001/relational-clauses/README.md)
closed. Reject this planner for a fresh five-way trial. Forced approval
yielded 270/270 correct values for 30 of 36 previously seen calculations.
Six had no plan. All nine unavailable facts were blocked. Verified 1,723
events, then stopped Trino. Independent rewording after source freeze
produced **zero plans for 18 calculations** and none for three missing
facts. No model or new score for these diagnostics. Keep all 21 variants
out of future blind trials. The 0/15 model result below stands.

Use the released terms to constrain a typed calculation the model can
compose when the wording is unfamiliar. Test on these known development
requests before new blind data. Preserve every failure, one authorization
path and all five arms. Keep ordinary Ask and all readiness gates unchanged.
Independent review cleared keeping the rejected evidence locally.
The full run during development passed 7,982 tests and 237 subtests.
The final focused checks included 1,089 tests and an additional run
of all 13 control tests after the type guard split. Ruff, Pyright and
the four previously archived replays passed.

[Semantic planning results](../trials/T-001/semantic-five/results.md)
closed. Candidate 297cb31 and registration def3739 remain frozen. Reject
this configuration. Preserve all 90 private replies in semantic-five-297cb31
in i-x20. No retries. The primary and witness replay verifies 974 events
with trial.semantic_replay. Local inference and Trino stopped. EUR 0 hosted.

Ontaix 0/15, LangChain 2, LlamaIndex 4, Haystack 1, Pydantic AI 1.
The compiler reproduced all 108 known controls. The English planner
constructed no numerical plan for the 12 new requests. Two relevant
identity refusals failed the native validator. No arm earned refusal
credit. Six unsupported peer proposals passed admission and were withheld.
Use the full bank as regressions. Verify broader composition of clauses,
missing business facts and amount versus count, with explicit controls
for lost predicates, false refusals and wrong results. Prove broader
coverage before another expensive local comparison. Preserve five arms,
all prior scores and independent answers. Keep ordinary Ask unchanged.

The full engine run during development passed 7,460 tests and 237 subtests.
The final focused run passed 619 tests including trial criteria and all
four archived replays. Ruff passed on 773 files. Pyright passed on the
engine and the focused trial paths.

[Grounded five-way study](../trials/T-001/grounded-five/results.md)
closed. Candidate f31c235 and registration e65121f remain frozen.
Keep all 90 private responses under grounded-five-f31c235 in i-x20.
No retries. The local model and isolated Trino coordinator stopped.
No hosted cost. Verify the archive with trial.grounded_replay.

Every path attempted all three missing facts. Ontaix returned wrong
values on every admitted numerical original. Do not promote this
configuration. Prioritize a verified link from the requested business
fact to a released field and the correct result type, with explicit
group membership, ordering and per-entity conditions. Test abstention
on unavailable evidence as rigorously as exact answers. The previous
lexical and formatting fixes were insufficient. Freeze any new
candidate and rules before commissioning independent questions.
Keep the four installed peers, complete denominator and separate
nonzero witnesses. No qualification without fresh confirmation.

The [portable five-way study](../trials/T-001/portable-five/results.md)
rejected 21d96a2. The [constrained calibration](../trials/T-001/bound-operations.md)
scored 3/9 in development. Preserve the 90 private captures in
portable-five-21d96a2 and the nine in bound-operations-0223058.
No retries. The local model and coordinator stopped. No hosted cost
or ordinary Ask changes. Keep both sets as regressions.

The full engine run passed 7,253 tests and 237 subtests. After adding
the new input and replay tests, 357 focused checks passed, including
the original five report criteria. The three offline replays verified
825, 325 and 1,303 events. Ruff passed on 748 files. Pyright passed
on the engine and the bound and grounded trial paths. The remote
remains public with read access only. Keep the work local.

The [third five-way comparison](../trials/T-001/group-five/README.md)
is closed. Keep 762bffc and 62c8d27, all 90 captures in the private
group-five-762bffc folder, and the original marks. The English route
offered zero comparisons. Test structured planning without that route
on new vocabularies, with wider sums before aggregation. Keep one
approval path and count rejected operations as misses. Do not retry
this bank. The coordinator stopped. No hosted spend.


The [integer study](../trials/T-001/integer-holdout/README.md)
is closed. All three scored 25/27. The score clears 90% on this set
and fails the strict lead. Native remains selected. No promotion.
All 102 calls settled. The coordinator is stopped. Keep previous
scores separate and use these questions only as regressions.

The [rate regression](../trials/T-001/weighted-rates/README.md)
is closed. The compiler behind the opt-in draft_rate_report corrected
all 17 observed arithmetic failures in replay. No new blind score.
Keep ordinary Ask unchanged. All local coordinators stopped.

The [ranking controls](../trials/T-001/group-ranking/README.md)
are complete. The opt-in draft_rank_report can express 39-03 and 40-03.
Authored plans verified 330 figures. Model selection remains untested.
Use exact cross products in future references. The older SQLite queries
gave two wrong winners on new inputs beyond 64-bit products.

The [scoped label controls](../trials/T-001/scoped-labels/README.md)
are complete. The opt-in draft_label_report recovered 14 label
collisions and blocked 22 previously accepted invalid templates.

The [adapter replay](../trials/T-001/candidate-adapter/README.md) is
complete. All three handlers matched. The transfer run checked 1,176
figures over 36 populations. All local coordinators stopped.
The original questions remain regressions. Do not infer the contents
of rejected drafts from a digest. The cost replay would stop before
call 55 of 102 under identical serialized costs outside the reserve.

The [contributor controls](../trials/T-001/contributors/README.md)
are complete. A plan now expresses the minimum number of positive
contributors needed to reach a share. The live controls passed
including 36-11. The optional draft_contributor_report brought the
largest measured template to 8,484 bytes against the 8,500-byte check.

The [shorter guide](../trials/T-001/concise-guidance/README.md) is
an opt-in candidate. The same 102 templates now peak at 7,382 bytes.
All 522 offline messages matched their controls. No model saw the
changed guide.

The [entity ranking controls](../trials/T-001/entity-ranking/README.md)
are complete. Authored plans express 34-17 and 36-05. All 531
controls passed. All local coordinators stopped.

The [four-domain transfer](../trials/T-001/four-domain-transfer/README.md)
is closed. The optional compiler recovered one native repeat only.
Keep all first-pass scores unchanged. All local coordinators stopped.
The [empty-set percentage controls](../trials/T-001/empty-percentages/README.md)
are complete. The opt-in compiler fixed all 20 misses on one retained
repeat.

The [projected percentage study](../trials/T-001/projected-percentages/README.md)
is complete. All six archived percentage proposals matched across
39 populations after correction. Use the opt-in draft_projected_report
for further offline comparisons. All local coordinators stopped.
Keep free-form windows separate from authored plans. Never infer that
a filter can be removed based on a reference result.

The [filtered windows study](../trials/T-001/filtered-windows/README.md)
is closed. The opt-in draft_filtered_report recovered 34-00. All
16 MAX_BY plans on 36-10 failed. Never replace a failed plan with
a plausible answer. The full audit includes 63 planning failures.

The [active-week controls](../trials/T-001/active-weeks/README.md)
are complete. The opt-in draft_week_report can express 36-14.
The native false refusal remains. All 648 authored controls passed.
The largest measured request was 8,402 bytes. Keep the 8,500 check.

The [mean comparison checks](../trials/T-001/exact-mean-comparisons/README.md)
are complete. Use draft_mean_report for exact comparisons of filtered
means. The corrected LangChain statement matched on all 27 inputs.
All isolated coordinators stopped. No promotion.

The [integer products](../trials/T-001/integer-products/README.md)
are complete. Use draft_product_report for subsequent opt-in checks.
The two LlamaIndex statements matched all 70 targets. Keep the
native 36-11 veto. All local coordinators stopped.

The [signed rate spread](../trials/T-001/rate-spread/README.md)
regression is complete. Native gave six wrong figures and one
invalid cell. Preserve the 43 inputs and all original scores.
No model chose the separately authored calculation.

The [opt-in spread correction](../trials/T-001/exact-rate-spreads/README.md)
is complete. All three archived statements matched every target
after correction. Keep the final BIGINT overflows visible. Use
draft_spread_report for the next opt-in regression. The coordinator
stopped.

The [integer transfer](../trials/T-001/integer-transfer/README.md)
is closed. The full stress result is 21/27 per path, with 75
physical read failures across both versions. Preserve the blind
score of 25/27 and every later result separately.

The [bounded supplement](../trials/T-001/integer-supplement/README.md)
is closed. The new data varied all 27 targets and all 1,176 reads
matched. The two original vetoes per path remain misses. Both
coordinators stopped.

The [wide sum correction](../trials/T-001/wide-sums/README.md)
is complete. Use draft_sum_report for further opt-in controls.
Across 107 populations, 28 revised proposals recovered all 60
prior candidate failures and kept 1,060 correct observations.
All paths now pass 25/27 on both regressions. All original
vetoes remain. The three handlers agreed on 252 fixed messages
including single and repeated final statement terminators.
No model saw these cases. All test coordinators stopped.

The [four-domain regression](../trials/T-001/wide-transfer/README.md)
and [sum boundaries](../trials/T-001/sum-boundaries/README.md)
are complete. All 264 archived opportunities retained their
results. The wider sums recovered 34 overflows on independent
inputs. Keep all earlier scores, seven wrong figures, 27 failed
plans, 23 remaining overflows and all vetoes. No live model calls.
All isolated coordinators stopped.

The [wide ranking controls](../trials/T-001/wide-rankings/README.md)
are complete. Use draft_ratio_report for opt-in ranking checks.
The 11 operations now pass all 785 paired observations, recovering
129 range failures. All older results remain. No model made a new
choice. The isolated rank coordinator stopped.

The [derived sums regression](../trials/T-001/derived-sums/README.md)
is complete. Use draft_derived_report in the next opt-in check.
The five revised statements passed all 195 paired targets. Keep
the three previous vetoes and separate original scores. All isolated
coordinators stopped.

The [rolling eligibility controls](../trials/T-001/calendar-eligibility/README.md)
are complete. The three explicit choices reproduced all 81 prior
numbers on 34-05, including the seven mistakes. All 513 authored
operations passed. No model selected these choices. Keep all codes,
filters and original scores. The last isolated coordinator stopped.

The [database comparison](../trials/T-001/calendar-engines/README.md)
is complete. All 513 earlier queries agreed in DuckDB and PostgreSQL,
including separate reverse-order repeats. Disposable readers exited.

All five [language frameworks](../trials/T-001/five-frameworks/README.md)
agreed on all 382 supplied responses twice. Keep both new paths in
future comparisons. The archived studies remain unchanged.

The [local CPU trial](../trials/T-001/local-frameworks/README.md)
is closed. Each of five paths scored 0/9. One capture failure, 24
length stops, 24 blocked responses and 11 invalid replies including
repeats. Do not rerun or claim market superiority. Keep hosted
scores intact and avoid using this configuration for deployment.

The [shared business query](../trials/T-001/query-targets/README.md)
is opt-in. The SQL checks passed on Trino and DuckDB. DAX has
offline structural coverage only. No unattended supported semantic
model endpoint is ready. Test live equivalence on an approved synthetic
model including blank counts, delegated role enforcement, denied
rows, ties and measures that remove filters. Never infer equivalence
from XMLA text or use Power BI Desktop internals as a service.
Do not enable on production traffic.

Both [typed](../trials/T-001/typed-local/README.md) and
[schema-constrained](../trials/T-001/typed-schema/README.md)
local studies failed. Retain the 0/12 free-form and two further
0/12 scores. Never rerun scored prompts for a new accuracy claim.
Require positive evidence for each requested metric, grouping,
filter, ranking and date. The small model often invented dates
and limits or substituted legal but unrelated dimensions. Check
refusals for unsupported requested dimensions. Use new independent
questions for further comparisons and keep all opt-in paths gated.

[Explicit confirmation](../trials/T-001/explicit-query-checks/README.md)
can check a reviewed selection in restricted English. Retain the
11/11 vetoes and zero coverage on the 18 earlier answerable questions
together. Never count them as a new score or turn the check on for
ordinary Ask. Test general selection against independent references
before spending any fresh blind questions on a local candidate.
Keep the earlier scores and use archived failures as regressions only.

[Full five-way accuracy](../trials/T-001/end-to-end-five/README.md)
is the highest priority. The study is closed. Native scored 5/15,
LangChain 6/15 and the other three 7/15. All five incorrectly
proposed an answer without a rider identity. The two native numerical
errors counted events instead of distinct entities and silently
excluded zero durations. Preserve all 90 local captures and scores.
Do not rerun these prompts. Test general fixes on archived proposals
and independent populations. Keep the two prose refusal failures
visible. Freeze any new candidate and rules before commissioning a
fresh full five-way study and require an independent confirmation.
The shared postprocessor and identical Haystack and Pydantic AI
prompts limit conclusions. Keep the candidate out of ordinary Ask.

[Entity measures](../trials/T-001/entity-measures/README.md) passed 350 checks.
Both numerical fixes hold on ten populations per release. The selector
now requires separate evidence for the requested identity, filters and
ranking. Test the selection itself on fresh questions with the other
four paths. Keep the 5/15 baseline separate.

The [combined five-way study](../trials/T-001/combined-five/README.md)
closed at 3/15 each. All five succeeded on the same questions. No typed
or identity route fired. The independent selector diagnostic matched 1/8
supported requests. Review the four vetoes and literal placeholder
errors separately. Do not retry either bank. Guard against implicitly
substituting measurements and confusing a location with a person.
The archived evidence includes 1,215 unique events. The local captures
are in `combined-01f51ee` and `selector-c31122d`. The [9B model](../trials/T-001/combined-five/local-models.md)
download verified. Test it separately before deciding whether to
commission a new independent study.

[Local model calibration](../trials/T-001/model-calibration/README.md)
closed at 3/4 for Qwen3 4B and 2/4 for Qwen3.5 9B. Both had the same
two exact numerical outcomes. A fixed refusal suffix made the difference.
Retain 4B for local trials. Address whole subject and unit checks before
generic drafting, reduce placeholder copying and test vocabulary variants
without dropping scope or eligibility checks. No change to ordinary Ask.

[English selector transfer](../trials/T-001/term-study/README.md)
closed at 2/8. The local captures are in `term-study-7c52956`.
No reruns. This version is too restrictive for ordinary answers
and still allows some unsupported changes. A full, fresh five-way
comparison remains the priority. Keep fixed regressions, targeted
tests and the four-question model calibration separate.

[Measure scope controls](../trials/T-001/term-study/README.md#scope-regressions)
now withhold the observed extra restrictions. Continue from
`backend-ask-apps/measure-scope`. The two full studies are closed.
For end-to-end accuracy, prioritize a typed grouping and comparison
step grounded in the release, with explicit entity keys, units,
ordering and empty-group behavior. Nine multi-step requests in the
second study failed on every path. Include a separate missing-fact
outcome before planning, without relying on a trial answer key.
Keep one authorized execution path. Test each target separately.
Freeze the next candidate before new independent questions, compare
all five paths under equal budgets and count every miss. Broaden
schemas, input populations and wording before any readiness claim.

[Group comparisons](../trials/T-001/group-controls/README.md) passed 156/156
on 39 inputs with the original and wider totals. Include the
newly verified operation in an independent five-way test. The next
question is whether the native path can recognize the right group,
condition, amount and final subject from a user's wording.

Next assess whether the three explicit choices can be offered to
all handlers under the existing 8,500-byte ceiling. Preserve the
original contract and keep the opt-in guide separate. Distinguish
windows with no scoring event from those with a zero score.
Never infer how to define an idle site when the meaning remains
ambiguous. Test a targeted refusal or clarification where no rule
is approved. Check conditional window sums with no ELSE for
BIGINT overflow while preserving nulls.

In the integer bank the two native losses are ranking vetoes,
39-03 and 40-03. Both can be expressed by the reviewed controls.
Prioritize general improvements to how the model is shown these
operations and how invalid proposals are diagnosed under the
same authorization, call, token and cost limits for every path.
Never infer the content of discarded replies. Keep ordinary Ask
unchanged pending fresh evidence.

No unobserved model result may be inferred from a scripted proposal.
Require a fresh qualifying study and a second independent confirmation
with a frozen candidate before readiness. Hold new paid work until
the remaining balance can cover a credible prospective plan for both.

The series is EUR 10.843443620150 of 12. Check all subsequent ledgers,
include full outstanding exposure and preserve the EUR 0.85 reserve.
That leaves EUR 0.306556379850 outside the reserve. The latest first
pass alone cost an estimated EUR 0.508824926512. Do not start a copy
of that protocol on the assumption that it will fit. Use offline
development controls while researching a funded, fair comparison.
No redispatch of completed studies. Usage resets cannot change spending
limits. Preserve the A and B audit limitation.
The earlier guided study shared one logical event view even on joined
sources. The new comparison adds separate parent and detail views with
one permitted relationship. Test further logical shapes and choices among
several authorized relationships. Retain all denominators, separate
missing-fact scores and results on questions all paths answered.

Continue the targeted checks and source limits below. The
[single-aggregate candidate](../trials/T-001/paired/scalar-scope.md)
remains disabled. Before another rate or text prompt trial, isolate rate shape and
line planning failures on synthetic data. Preserve internal characters
surrounded by spaces, empty denominators, complete lines, entire values
and direct sums across states. Keep the 14 lost diagnostic results as
regressions. Require fresh independent questions and retain all five
criteria, original scores and the native decision.

The [first ranking trial](../trials/T-001/suggestions/README.md),
[simulated history](../trials/T-001/source-history/README.md) and
[write path assessments](../trials/T-001/write-paths/README.md)
all leave discovery unchanged. Do not rank away any location. Preserve
the new false positives on bakery route exports and foundry acknowledgments.
The two readers shared workflow descriptions. Actual source authority
remains unverified. Look for independent evidence of operational use or
retention in logs from actual writes to synthetic sources. Include technical direct writes
and business records derived from other data. Keep blind judgments separate
from the evidence used by the rankers. For relationship checks, distinguish
drift that changes counts from edits that preserve every count. Keep the
original archives and all three six-catalog studies unchanged.

The coordinator limit does not cap source statements. Preserve the
[profile transfer study](../trials/T-001/profile-transfer/README.md)
and [width comparison](../trials/T-001/profile-width/README.md).
The latter changed width and eligible count independently. Even at six
eligible text fields the two alternatives failed the memory check in
two conditions each. Keep both experimental. On the existing native
reader, next check concurrent reads, per-source enforcement and recovery
after cancellation or timeout. Validate the resource group, source logs,
connection cleanup and a subsequent successful read. Keep read-only
roles and trial isolation. No daily or row limit has been set.
Keep the admission measurements and their history local under L-012.
Do not publish this stack of local commits. Any future publication needs
a separate clean branch excluding the restricted measurements.

Discovery counts and the 97 extra locations have independent checks.
Preserve the observed counts and distinguish creation and validity dates
from an update clock.

Keep the one-figure check opt-in. Test large and small counts, precision,
empty denominators and errors separately if changing any rate logic. Do not
rewrite drafts from the recorded results. The exact remainder calculation is
a trial diagnostic only. Preserve the original refusal and alias scores.
Keep ordinary Ask fresh. P1 numeric thresholds on a named scope do not close
the in-app proofs or the Wave 0 gate.

The [locker study](../trials/T-001/locker-definitions/README.md)
replicated the ranking gain on a second independent domain. A glossary
did not improve the already correct place answers. Keep ranking separate.
The [joined visits test](../trials/T-001/service-catalogs/README.md) tied
both libraries on correct answers. The [kiln holdout](../trials/T-001/kiln-holdout/README.md)
tested the [ranking correction](../trials/T-001/visit-corrections/README.md)
on an independent release. Keep it experimental. Preserve the reverse
A10 loss and both A14 false refusals. The [print comparison](../trials/T-001/print-corrections/README.md)
tested two-call policies for all three adapters. Compare explicit entity and
first-observed-day definitions on a new release. Include same-day qualification
with totals across every day and costs just below, at and above the threshold.
Separate rate grammar rejections from numerical errors. Keep the guided
retry experimental. Continue discovery and load work in parallel.
Preserve the earlier parcel A15 wrong total,
the two LangChain meter A06 parser rejections and the original scores.
Test the location and calendar definitions separately. Keep track of
unnecessary missing-field claims even on correct refusals.

Preserve the 365-day boundary tests. Test how an agreed update clock
and filtering before aggregation affect mixed past and future observations.
Keep the profile index local to each observation and retain valid independent examples.
Verify that the eventual data plane surfaces source downtime distinctly from
missing facts, including read failures after a successful metadata lookup.

Test one-sided agreements and plausible same-type alternatives on new schemas.
Compare a separate source of business evidence with the conservative veto.
Include missing fields and misleading names, and report new errors as well
as recovered matches. Do not treat the trial storage assumptions as approved.

Avoid using names alone to select a column. Preserve the reference reports when
starting a new primary trial. Keep the selected native implementation as the control.

For local Windows browser tests use the same Node major as CI. Startup
initially failed under React StrictMode. The shared session read fixed
both focused browser cases. On the final changes, the Studio dev server
exited on installed Node 24.15.0 during two full-suite attempts and two
of three separate shards. The second full attempt passed 17 cases before
the remaining five failed. The repeated server exit code was 3221226505.
The cause remains unconfirmed. The full suite passed on Node 22.24.0 and 24.24.0.
The checks used verified, signed Node executables in the ignored
`.engine/local-ci-v22.24.0` and `.engine/local-ci-v24.24.0` directories.
The system installation is unchanged.

Keep Wave 0 open for T-004. Before enabling the consent step, define who may
authorize the registered agent, bind the decision to a real signed-in browser session
and connect the recorder to the shared audit log. The shared audit contract still needs
a consent event, its visibility rules and a unique request identifier. The test client
supplies the HTTP headers. The local permission and decision file apply only to the trial.
The default gateway offers client credentials only. The Part A gateway uses one process. Its recorded
task chains work locally. The callback identity, parent identifier and one-return rule still
need verification with the outside platform.

## Waits For The Owner

| What | Why |
|---|---|
| Running the Azure bootstrap and the first `terraform apply` of V2 dev (steps in `infra/scripts/README.md`) | L-006; his tenant grants role assignments only through him; unlocks V2's own environment |
| A usable Copilot Studio environment and the signed-in user's live OAuth interaction for Part B | D-175, D-185. Trial authorization granted on 19 December. |
| A paid GitHub plan for `slimfarhanigithub`, only if `main` must be protected by GitHub | L-005 |
| Information: `certifi` (MPL-2.0) is accepted unmodified as an exception to the permissive-only list | L-028 |
| A decision on the Trino image, which bundles MySQL Connector/J (GPL-2.0 with the Universal FOSS Exception); Trino is not deployed before it | L-041 |
