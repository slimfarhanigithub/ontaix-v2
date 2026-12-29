# How many queries can run at once?

20 December 2026, Paris. T-001 criterion 4, US-141. This is a separate
[contention experiment](protocol.txt) on the trial coordinator.

**L-012 applies to this report and its event and reference files.
These measurements are not comparable to TPC results, internal use only.
Keep the measurements on team-controlled systems. Do not publish them.**

**The original configuration let six native queries run on one synthetic
catalog at once. The revised configuration held the peak to two.** The
same limit now covers a mixture of native, dedicated readers and the
trial checker. The change is confined to the T-001 Trino configuration.
Nothing changed on the reference databases or a deployed system.

The [original selector](original-groups.json) gave each dedicated
`ds-*` group two slots. Native and the checker went to a separate group
with a limit of 100. The [historical report](../load.json) recorded a
peak of one outstanding statement per native run. It omitted the
checker. Serial requests cannot establish enforcement under contention.

The [revised selector](../../../../packages/engine/trial/trino/resource-groups.json)
uses one pool of two slots for every identity and queues at most 50
waiting statements. It needs no claim about which catalog a caller intends
to read. A single query may use several. The trade-off is that even
independent catalogs now share capacity. The previous separate queues
could also hold more requests. We did not test queue saturation.

## Results

Each burst submitted six reads after all six validations finished. We
reversed the order for the second pass. All 20 bursts reached six
outstanding reads. The execution peaks below held on both passes.
Each timing cell shows the original followed by the shared configuration.
Times are coordinator wall milliseconds including queueing, measured
on 12 reads per row. The nearest-rank 95th percentile of 12 is the maximum.

| Readers | Simultaneous reads | Peak on ERP | Peak on finance | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|
| Native on ERP | 6 → 2 | 6 → 2 | — | 4,345 → 1,595 | 6,473 → 2,850 |
| Dedicated ERP | 2 → 2 | 2 → 2 | — | 1,091 → 1,676 | 1,853 → 3,274 |
| Native, dedicated and checker on ERP | 6 → 2 | 6 → 2 | — | 2,300 → 1,568 | 3,467 → 2,361 |
| Separate ERP and finance readers | 4 → 2 | 2 → 2 | 2 → 2 | 1,965 → 1,829 | 2,698 → 2,976 |
| Two federated reads and four single-catalog reads | 6 → 2 | 5 → 2 | 3 → 2 | 2,800 → 2,558 | 3,811 → 5,043 |

Per-catalog maxima can occur at different times. Both catalogs count a
federated read. In every revised burst four reads were still waiting
when the first one finished. Execution of plan checks also peaked at
six originally and two after the change.

| Across 60 measured reads per configuration | Original | Shared |
|---|---:|---:|
| Median queued ms | 0.62 | 663.09 |
| p95 queued ms | 1,286.91 | 2,604.10 |
| Median execution ms | 2,329.80 | 699.26 |
| Longest execution ms | 6,403.26 | 2,486.41 |
| Median wall ms | 2,431.51 | 1,777.76 |
| p95 wall ms | 6,165.56 | 3,857.62 |
| Median client ms | 2,498.62 | 1,800.60 |
| p95 client ms | 6,185.51 | 3,900.08 |
| Physical input rows | 960,000 | 960,000 |
| Wrong totals or failed reads | 0 | 0 |

Waiting rose. On disjoint sources the median queue time rose from
62.24 to 487.25 ms, and the total peak fell from four to two. The
slowest request in a mixed federated burst took 5.04 seconds with
the shared limit, up from 3.81. The 5.04-second request was a
single-catalog checker read. The overall median was lower in this
experiment. We ran the original first, and JVM warmup, Docker scheduling
and a three-CPU allocation can affect these times. This evidence
supports the admission bound. It cannot establish a general speed gain.

## What was measured

- The [driver](../../../../packages/engine/trial/admission_run.py)
  used Trino 484 and two independent [TPC-H connector](https://trino.io/docs/current/connector/tpch.html)
  catalogs named ERP and finance for the trial. Each generated 15,000
  orders using the tiny schema. No client data, credentials, running
  reference database, model or public endpoint was involved.
- These were fixed read-only workloads using the trial identities.
  No model generated the SQL. This isolates admission from drafting.
  It does not compare the computational performance of the native
  engine with NVIDIA or any other vendor.
- Each worker validated its own read using `EXPLAIN (TYPE VALIDATE)`.
  Access rules and user identity stayed the same for validation and
  execution. A listener recorded the completed event before the next
  phase. All 120 measured validations and 120 measured reads completed.
  Two warmup validations and two warmup reads per configuration are
  retained separately. The [archive](events.json) has 248 distinct
  event IDs represented by digests. It records scalar results, input
  catalogs, reader, group, state and times. A separate preliminary
  coordinator checked event delivery and was stopped before the two
  measured runs.
- Each read combined order key remainders modulo four with integers
  from 1 through 768 and summed the resulting residues modulo 31.
  We weighted ERP by one and finance by three. We independently
  checked counts on a fresh isolated coordinator using integer
  division and subtraction. The [four extra events](reference.json)
  show 3,750 orders in each remainder group on each catalog.
  Independent arithmetic gives 172,440,000 for ERP, 517,320,000
  for finance and 689,760,000 for both. All 48 ERP, eight finance
  and four federated reads per configuration matched.
- We counted concurrency across identities from execution start
  through completion, excluding the endpoint. Creation through
  completion measures outstanding statements, including those
  waiting in the queue. [Trino's timer](https://github.com/trinodb/trino/blob/484/core/trino-main/src/main/java/io/trino/execution/QueryStateTimer.java)
  starts that execution interval at planning. It includes more
  than active scans. [Resource group documentation](https://trino.io/docs/current/admin/resource-groups.html)
  describes admission and queue limits. Sources checked 20 December 2026.
- The previous load report used creation time and grouped by run
  and user. We kept [the historical report](../load.json) unchanged.
  The trial recorder now keeps the execution start and resource group.
  The [load report](../../../../packages/engine/trial/load_report.py)
  counts overlap across logged users and separately for every recorded
  input catalog. A missing start means execution timing is unknown.
  Statements with no recorded input catalog still count in the shared
  peak. A first offline summary lost physical row totals during field
  conversion. We reproduced the error, corrected it and verified
  960,000 rows per configuration against the unmodified events.

## Verify and repeat

From `packages/engine` run `python -m trial.admission_replay` and
`python -m pytest tests/test_admission.py`. They check the digests,
the planned call order, the observed resource groups, the times,
all input and output counts and the independent expectations.
The sealed archive is checked offline. It cannot recreate wall time.

Repeat live measurements only on machines the team controls. Never
generate this data on hosted CI runners. Use one fresh isolated
coordinator at a time and the image IDs and configuration text stored
in the archive.
We used no external network, no published port and no health checks.
The driver used the coordinator's loopback in a second disposable
container. Trino had three CPUs, 3,000 MiB memory and a 1,850 MiB heap
limit. The driver had one CPU and 256 MiB. Mount only the two generated
catalog definitions, the isolated coordinator and listener properties,
the trial file access rules, the resource group properties and one of
the two group files as read-only configuration. The listener is on
loopback port 19813. The coordinator is on loopback port 8080.
Start the Python driver once after readiness for each configuration.
Keep each run's JSON lines separate and preserve the original evidence.

These are coordinator query limits. One query may issue multiple
statements to an external connector. The study does not demonstrate
the number of simultaneous database statements or source-side timeout
enforcement. No measured query reached 20 seconds. Row and daily limits
remain unspecified. Production controls and the Wave 0 gate remain open.
