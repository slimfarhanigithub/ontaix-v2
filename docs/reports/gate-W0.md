# Wave 0 gate · Foundations · 19 December 2026

**Automated checks passed. Wave 0 remains open.** [Run 50438891780](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780) on [9b18087](https://github.com/slimfarhanigithub/ontaix-v2/commit/9b180875d461a5c4abec606b99a623338adeb0a5) finished in 8 min 17 s. All 25 jobs succeeded. The [verdict](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155632591197) covers the automated checks. The engine decision and external trial remain open.

The [earlier run on 34d9eee](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50429391407) also passed. This report uses the candidate after the Studio, gateway and screenshot fixes.

## Evidence from the run

| Check | Result |
|---|---|
| [Gate trace](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155632511624) and [report](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/artifacts/17289442998) | 53/53 acceptance criteria and 34/34 mandatory requirements passed. The 14 JUnit files record 2,944 cases, 2,943 passes, one skip and no failures. Counts include repeat runs of tests such as the upgrade. |
| [Upgrade](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630125913) and reference data [from the seed](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630125977) and [in databases](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630125942) | 10 upgrade tests, 52 generation and truth checks, 59 checks against ERP, finance and warehouse data. TPC-H stays local under L-012. |
| [Studio](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219698) and [end to end](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219779) | 964 Studio tests and 15 flows against the API passed. All 260 tests in the screenshot suite passed across shards [1](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219717), [2](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219751), [3](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219773), [4](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219760). |
| [API](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219789), [gateway](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219857), [connectors](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219821), [engine](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219800) and [tools](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219650) | 1,397 API tests passed. The live provider check skipped because the endpoint was unset. Gateway 111, connectors 2, engine 32 and tools 41 passed. |
| [Dependency scan](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630162173), [secrets](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630162203), [API image](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219817) and [chart](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630219697) | Passed. The [nightly suite job](https://github.com/slimfarhanigithub/ontaix-v2/actions/runs/50438891780/job/155630162131) had no entry scripts for proofs, evaluations, authorization or resilience. The [W0 workflow](../../.github/workflows/gate.yml) does not require those suites. No dynamic scan result was recorded. |

## Windows verification

The same tracked files passed all 260 screenshot-suite checks locally on Windows with Node
24.24.0 and Chromium. The run took 26 min 26 s with one worker and wrote no reference changes.
It covered 250 Studio checks and ten showcase scenes. These results are separate from the
hosted totals above.

## Decisions and outstanding work

- [T-001](../trials/T-001-engine.md) failed discovery and drafting. NVIDIA found 15 of 21 concept bindings and the native implementation found all 21. Both answered 12 of 13 answerable questions correctly. Only the native implementation refused both unanswerable questions, scoring 14/15 overall against 12/15. The owner chooses whether to keep and fix NVIDIA, limit it to discovery or use the native implementation (D-186). The team recommends native with the adapter retained.
- [T-004](../trials/T-004-outside-agents.md) passed part A. Follow-up work on the loopback gateway covered registered scopes (#276), confidential clients and Basic authentication (#277), refresh token reuse (#279), and a provisional single-use callback tied to an acknowledged task (#281). It runs in one process. The gateway still needs browser sign-in and consent. Copilot Studio interoperability remains unverified. Part B still needs the owner's Copilot Studio environment, his sign-in and approval for a temporary public address.
- [T-002](../trials/T-002-trino.md) supports federation subject to the licensing decision. Fabric remains untested. [T-003](../trials/T-003-speakers.md) used synthetic voices. [T-006](../trials/T-006-eu-model.md) passed capture. Digest evaluation waits for W2.
- The W1 contracts and their tests are recorded in [#164](https://github.com/slimfarhanigithub/ontaix-v2/pull/164), [#165](https://github.com/slimfarhanigithub/ontaix-v2/pull/165), [#173](https://github.com/slimfarhanigithub/ontaix-v2/pull/173), [#185](https://github.com/slimfarhanigithub/ontaix-v2/pull/185). See [#269](https://github.com/slimfarhanigithub/ontaix-v2/pull/269) for the B-08 image review. The UX reviewer approved six Windows and six Linux images for the new import states.
- The active rail link (#273), low-zoom phone headings (#266, #274) and missed button changes (#254, #280) have passed review and regression tests. The screenshot suite checks labels and controls alongside each image. The tested candidate also includes the dialog focus (#275) and bulk-decision fixes (#278).
- The WebSocket hub (#215) is scheduled for W1 under L-050. [#265](https://github.com/slimfarhanigithub/ontaix-v2/pull/265) addressed #259 and [#271](https://github.com/slimfarhanigithub/ontaix-v2/pull/271) addressed slow captures.

## Cost, pace and next steps

[T-005](../trials/T-005-cost.md) reported no V2 Azure spend on 17 December. Trial reports record EUR 5.57 for T-001 and EUR 16.50 for T-006. T-003 estimates EUR 1.21 for speech. Current total spend is unverified. Monthly estimates are EUR 450 for dev, EUR 0 for test, EUR 645 for model, speech and OCR use, and EUR 1,015 for production infrastructure. The automated gate passed on day three. No wave has closed to calibrate a forecast. The [34-week plan](../06-delivery-plan.md) from 17 December points to August 2027 for version 1.

Resolve the trial decisions and review any further code changes against the gate before W1. [Try the local stack](../../deploy/compose/README.md).
