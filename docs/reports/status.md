# Status

Updated 2026-12-19, afternoon (Paris).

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
| 7 | The API contract defines how to refuse repeated session cookies and required Origin or CSRF headers. The six description changes preserve the published request and response shapes. All 38 contract tests passed locally. API implementation remains open. | #309, run 50492102322, L-123, US-007, US-147 |
| 7 | T-001. Join verification fell from 192 to 64 submitted statements across three sets of proposals on the same 147 tables. All discovery summaries and 15 answers matched the earlier replay. Eight further Trino inputs included a million references. Four own-catalog reads succeeded and 12 others were denied. Native prompts now receive permitted definitions. Discovery filters malformed suggestions and drafting stops on inconsistent verdicts. All 270 engine tests passed locally. | #310, run 50494454251, US-141, NFR-PRT-02, [measurements](../trials/T-001/hybrid/join-checks.json) |
| 7 | T-001. A fresh answer needs one finite numeric cell. A refusal needs evidence of no execution and must name the expected concept. All 304 local engine tests passed. On 10,000 synthetic invoices the archived native draft counted 2,000 extra records, while the NVIDIA draft could match the total with no correct records. The separate text comparison matched all 3,000 expected IDs in all three variants. | #311, run 50495122499, US-141, [measurements](../trials/T-001/hybrid/invoice-checks.json) |
| 7 | On typed mixed-key joins, native drafting now shows the exact comparison and rejects lossy equality before planning. A Trino 484 check on 10,000 parcels produced the 5,000 expected matches. All 329 local engine tests passed. | #312, run 50495750786, US-141, [verification](../trials/T-001-engine.md#checking-typed-reference-keys) |

## In Progress

| What | Branch / pull request |
|---|---|
| T-001. Fresh profiles fixed stale examples on changing releases. On two unchanged requests in Trino 484, each prompt matched its earlier version. The first request read 75 columns instead of 137. Total statements rose from 48 to 74. Ambiguous join types stop before planning in 16 regression cases. All 858 local engine tests, lint and type checks passed. Hosted checks are pending. | backend-ask-apps/current-draft-hints, US-141, [measurements](../trials/T-001-engine.md#value-hints-for-each-question) |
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
| On 2026-12-19 at 15:05 Paris GitHub reported public visibility, contrary to A-001 and L-005. Still public at 17:52 Paris. Retain new work locally while that discrepancy is open. The local branches above build on one another. The newest is at the top. | A-001, L-005 |
| Wave 0 trial decisions and the external sign-in and consent step remain open. No public trial or cloud deployment has started. | D-186, T-001, T-004 |

## Next

Reduce the cost of fresh profiles without reusing values between callers or
releases. In the [local comparison](../trials/T-001-engine.md#grouping-the-profile-reads),
groups of four lowered median client time but used 32% more CPU. Check other
workloads and connector costs before adopting a default.

Compare fresh drafts with the same reviewed glossary and verify each on unseen
inputs. Evaluate independent evidence for one-sided or disputed properties. Avoid
using names alone to select a column. Preserve the reference reports when starting
a new primary trial. Leave D-186 open for the owner.

Apply L-123 to the API's sign-in, sign-out, session, member and admin paths. Verify
repeated values, split cookie fields, normal session rotation and sign-out.

Keep Wave 0 open for D-186 and T-004. Before enabling the consent step, define who may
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
| The engine after trial T-001: keep and fix, discovery only, or the native implementation (advice: native) | D-186; two criteria failed (`docs/trials/T-001-engine.md`); gate W0 waits for it |
| Running the Azure bootstrap and the first `terraform apply` of V2 dev (steps in `infra/scripts/README.md`) | L-006; his tenant grants role assignments only through him; unlocks V2's own environment |
| For trial T-004 part B: the name of a Microsoft Copilot Studio environment, his own sign-in at run time, and approval of a short-lived public address for the early gateway | D-175, D-185 |
| A paid GitHub plan for `slimfarhanigithub`, only if `main` must be protected by GitHub | L-005 |
| Information: `certifi` (MPL-2.0) is accepted unmodified as an exception to the permissive-only list | L-028 |
| A decision on the Trino image, which bundles MySQL Connector/J (GPL-2.0 with the Universal FOSS Exception); Trino is not deployed before it | L-041 |
