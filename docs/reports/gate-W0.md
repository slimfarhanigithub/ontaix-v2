# Wave 0 gate · Foundations · 19 December 2026

**Automated checks passed. Wave 0 remains open.** [Run 50465248711](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711) on [06d2b86](https://github.com/slimfarhanigithub/ontaix-v2/commit/06d2b8697a654743387ed3c915dd77696203331c) finished in 7 min 15 s. All 25 jobs succeeded. The [verdict](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155715890598) covers the automated checks. At the time of this run the engine decision and external trial were open. The [19 December addendum](#decision-update-19-december-2026) records the outcome of the engine decision and consent to pursue the external trial.

The [previous gate on 2e34281](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50448420859)
also passed. This candidate includes #287 through #295. The trace now checks for copied
reports as well as missing reports. All 263 screenshot cases were distinct across the four shards.

## Evidence from the run

| Check | Result |
|---|---|
| [Gate trace](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155715820019) and [report](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/artifacts/17300567382) | 53/53 acceptance criteria and 34/34 mandatory requirements passed. The 14 JUnit files record 3,204 cases, 3,203 passes, one skip and no failures. Counts include repeat runs of tests such as the upgrade. |
| [Upgrade](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713762315) and reference data [from the seed](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713762031) and [in databases](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713762356) | 10 upgrade tests, 52 generation and truth checks, 59 checks against ERP, finance and warehouse data. TPC-H stays local under L-012. |
| [Studio](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868382) and [end to end](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868375) | 975 Studio tests and 19 flows against the API passed. All 263 tests in the screenshot suite passed across shards [1](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868528), [2](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868500), [3](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868485), [4](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868522). |
| [API](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868393), [gateway](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868391), [connectors](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868511), [engine](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868458) and [tools](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868396) | 1,397 API tests passed. The live provider check skipped because the endpoint was unset. Gateway 226, connectors 2, engine 139 and tools 61 passed. |
| [Dependency scan](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713805174), [secrets](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713805114), [API image](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868379) and [chart](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713868386) | Passed. The [nightly suite job](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50465248711/job/155713805140) had no entry scripts for proofs, evaluations, authorization or resilience. The [W0 workflow](../../.github/workflows/gate.yml) does not require those suites. No dynamic scan result was recorded. |

## Windows verification

The Windows run on 06d2b86 finished at 09:54 Paris time on 19 December. All 263 checks
passed in 27 min 55 s of test time with Node 24.24.0, Chromium and one worker. The 253 Studio
checks and ten showcase scenes matched the hosted cases by file and test name. The suite
added checks at three widths for mixed permissions and recovery from a failed refresh.
It left the 238 images per platform and 238 shared text baselines unchanged.
The Windows results are separate from the hosted totals.

## Trial decisions

### Engine evidence at the hosted gate

[T-001](../trials/T-001-engine.md) failed discovery and drafting. Neither engine met P1.

| Measure | NVIDIA | Native |
|---|---|---|
| Concept bindings | 15/21 | 21/21 |
| Property bindings | 42/77 | 77/77 |
| Correct binding proposals | 57/98 | 98/98 |
| Joins | 12/17 | 17/17 |
| Planted defects found | 0/6 | 5/6 |
| Answerable questions correct | 12/13 | 12/13 |
| Unanswerable questions refused | 0/2 | 2/2 |
| Overall drafting score | 12/15 | 14/15 |

Native received a named discovery scope and the engines used different reasoning settings.
The [offline replay](../trials/T-001-engine.md#offline-replay-checks) reproduced all four corrected
results and all 30 stored answers (#286, #289, #294). A [separate PostgreSQL check](../trials/T-001-engine.md#targeted-check-of-the-missed-join)
found the missed type mismatch on 60,480 rows (#288). The full trial has not been rerun.
The team recommended native with the adapter retained and a comparison on 60 questions in W3.
The report offered the owner all three options under D-186.

### Outside agents still need a live trial

[T-004](../trials/T-004-outside-agents.md) part A exercised MCP reads and A2A tasks on loopback.
The default gateway offers client credentials only. The test fixture alone approves codes
automatically (#283). The candidate checks scopes, client authentication, refresh token reuse,
resources, PKCE and one-use codes (#276, #277, #279, #284, #290). The task callback still
needs verification on the outside platform (#281).

The [consent experiment](../trials/T-004-outside-agents.md#pending-consent-on-loopback) used
controlled sessions and authority in one process (#295). The hosted run did not exercise
browser sign-in, an authorization policy or explicit consent on a public endpoint.
The trial has yet to exercise `ask` or `request_action` under D-175.

### Decision update, 19 December 2026

The owner delegated the engine choice after the T-001 recommendation.
[ADR 0008](../adr/0008-engine-adapter-and-trial.md) selects native for discovery,
drafting and answerability. The original measurements and P1 failure stand.
This update records a decision after the hosted run. The totals above cover only
the candidate tested by that run.

The owner also authorized pursuing **T-004 Part B**. A live test still needs
an accessible Copilot Studio environment and signed-in user, a protected HTTPS
route, a policy defining who can authorize the agent, an explicit browser decision
on the individual request and a durable shared audit record. The local fixture's
automatic approval must remain isolated. Verify MCP and tasks in both directions
on the real platform before closing this trial. **Wave 0 remains open.**

### Other trials and contracts

- [T-002](../trials/T-002-trino.md) supports federation subject to the licensing decision. Fabric remains untested. [T-003](../trials/T-003-speakers.md) used synthetic voices. [T-006](../trials/T-006-eu-model.md) passed capture. Digest evaluation waits for W2.
- The W1 contracts and their tests are recorded in [#164](https://github.com/slimfarhanigithub/ontaix-v2/pull/164), [#165](https://github.com/slimfarhanigithub/ontaix-v2/pull/165), [#173](https://github.com/slimfarhanigithub/ontaix-v2/pull/173), [#185](https://github.com/slimfarhanigithub/ontaix-v2/pull/185). See [#269](https://github.com/slimfarhanigithub/ontaix-v2/pull/269) for the B-08 image review. The UX reviewer approved six Windows and six Linux images for the new import states.

## Studio and issue review

- The active rail link (#273), low-zoom phone headings (#266, #274), button checks (#254, #280), dialog focus (#275) and bulk-decision results (#278) remain covered.
- The [queue test](../../tests/e2e/proposal-queue.spec.ts) followed 42 proposals through a single rejection, a confirmation for the remaining 41 and an empty list (#291). End-to-end tests also covered Profile for a member with no area (#292) and keyboard focus in the full-screen inspector (#293).
- On 19 December at 09:29 Paris time, the [W0 issue list](https://github.com/slimfarhanigithub/ontaix-v2/issues?q=is%3Aissue%20is%3Aopen%20label%3Awave%3AW0) contained ten stories. The six open issues outside the story list were assigned to W1 (#215, #225, #248, #250) and W7 (#226, #237). The WebSocket hub (#215) follows L-050. [#265](https://github.com/slimfarhanigithub/ontaix-v2/pull/265) addressed #259 and [#271](https://github.com/slimfarhanigithub/ontaix-v2/pull/271) addressed slow captures.
- **Open on this candidate.** Another session could add, replace or edit a proposal after the list was reviewed and before a bulk decision. The [contract](https://github.com/slimfarhanigithub/ontaix-v2/pull/296) and [API check](https://github.com/slimfarhanigithub/ontaix-v2/pull/297) landed after the hosted gate. The API still accepts v1 commands without a body. Studio must send the review to use the new check. See [current status](status.md) for the follow-up.

## Cost, pace and next steps

[T-005](../trials/T-005-cost.md) reported no V2 Azure spend on 17 December. Trial reports record EUR 5.57 for T-001 and EUR 16.50 for T-006. T-003 estimates EUR 1.21 for speech. Current total spend is unverified. Monthly estimates are EUR 450 for dev, EUR 0 for test, EUR 645 for model, speech and OCR use, and EUR 1,015 for production infrastructure. The automated gate passed on day three. No wave has closed to calibrate a forecast. The [34-week plan](../06-delivery-plan.md) from 17 December points to August 2027 for version 1.

Resolve the trial decisions and review any further code changes against the gate before W1. [Try the local stack](../../deploy/compose/README.md).
