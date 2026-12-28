# Which discovery suggestions merit review?

20 December 2026, Paris. T-001 criterion 1, US-141. This is a separate
audit of the [two original runs](../../T-001-engine.md#original-comparison)
and the [native repeat](README.md). It uses the same synthetic source
data and no new provider calls.

**All 115 native repeat counts checked out. Most extra suggestions
came from tables deliberately generated as background noise.** Of 97
table suggestions, 89 came from these tables and one was the raw copy
behind an existing view. Of 109 alerts beyond the six planted defects,
83 were age warnings on background tables. Neither a real table nor a
correct count establishes a need for a new business concept or a fix.

## Table suggestions

Each row counts distinct catalog, schema and table locations among the
additional concept proposals. The reference targets 21 named locations.
The generator creates 118 [background tables](../../../../tests/reference-data/refdata/filler.py)
for realism. It also creates other tables with business records that have
no named target. The experiment exposes 147 objects and 1,226,842 source
rows, counting the 47,651 price list records once.

| Run | Populated background | Empty background | Already targeted by reference | Raw staging | Other tables | Total | Distinct names |
|---|---:|---:|---:|---:|---:|---:|---:|
| Native original | 89 | 0 | 0 | 1 | 7 | 97 | 96 |
| NVIDIA Auto Ontology original | 87 | 29 | 6 | 0 | 5 | 127 | 127 |
| Native repeat | 89 | 0 | 0 | 1 | 7 | 97 | 96 |

Native suggested every nonempty table it had left unbound. Two
`txt_map` objects share the same name across schemas. The staging
object [supplies the typed price list view](../../../../packages/engine/trial/trino/declare_contracts.sql).
Counting both doubles those rows. This distinction is visible in the
generator and DDL. It cannot safely be inferred from similar names.

NVIDIA suggested every remaining table including empty tables. Its 21
named proposals occupied 20 locations. Six intended locations appeared
in its additional list, including the vendor and purchase order tables.
Other named proposals used two background tables, the staging object
and two of the other substantive tables. Its list therefore has a
different composition. An extra suggestion cannot repair a wrong named
binding automatically.

| Other populated table in the native list | Rows | Independent context |
|---|---:|---|
| ERP goods receipts | 60,480 | The extra reference check connects them to purchase orders |
| ERP price history | 11,997 | Contains the planted old price records |
| ERP buyer accounts | 41 | Individuals differ from the purchasing groups used for Buyer |
| ERP approvals | 51,369 | R06 uses them alongside status history |
| ERP order status history | 284,306 | R06 checks transitions |
| Finance supplier accounts | 1,284 | Another representation of a supplier |
| Warehouse articles | 8,940 | Another representation of material |

The [reference definitions](../../../../tests/reference-data/refdata/reference_model.py)
and source generators establish those roles. None supplies a label for
whether each table deserves a separate new concept. Using the generator's
explicit background designation as a negative control, 89/97 native and
116/127 NVIDIA extra suggestions were irrelevant to this exercise. Those
shares measure noise in the additional lists. They do not measure error
among named proposals, or the false-positive rate on a customer's catalog.

## Checking all 109 extra alerts

The audited repeat had 87 age flags, 13 repeat counts, ten missing
value counts, three type differences and two orphan counts. Removing
the six target locations gives the following breakdown.

| Extra alerts | Count | What the reference supports |
|---|---:|---|
| Old dates | 86 | 83 background objects plus three creation dates |
| Almost unique values with repeats | 11 | Seven timestamps, three text fields and one amount. None is a declared single-column primary key |
| Missing values | 9 | All match column counts. Their interpretation depends on state and purpose |
| Text to integer references | 2 | All 60,480 warehouse and 45,638 invoice references match a purchase order after text conversion |
| Credit notes without invoices | 1 | 24 of 1,874 rows have 24 distinct missing invoice keys, as intended in [finance data](../../../../tests/reference-data/refdata/fin.py) |

The source records explain why the nine missing-value alerts need different responses.

- All 1,252 null blocked flags mean unblocked in the generator. Treating
  these as missing decisions would create 1,252 false alarms.
- Of 111 suppliers without certificate expiry, 99 are active. A missing
  date alone cannot establish that a certificate expired.
- All 720 missing shipping timestamps were on announced deliveries. The
  1,200 missing receipt dates comprised those 720 and 480 shipped deliveries.
  No arrived delivery lacked either value. The 1,347 missing confirmation
  dates coincided exactly with missing promises on the linked orders.
- The receipt delivery note count of 768 matches R09, with no additional
  blank strings. The 144 unknown delivered quantities are separate from
  428 measured zeros. The 49 missing contact emails and 636 missing
  minimum stock levels also match the source counts.

The original native archive has 114 matching counts. Its four join
observations predate structured target fields. We checked their source,
column, count and the directed proposal, without crediting unrecorded
target counts. The repeat adds a text reference from ERP receipts and
records the matched rows and missing key counts on all five joins with
alerts. The original NVIDIA archive recorded no defect findings. That
is missing coverage, with no precision estimate. Original scores remain
unchanged.

## A date can be old without the data being stale

The trial compares a table's latest eligible column maximum with the
newest eligible one in the scope, 25 November 2026 at 05:52:06. The
threshold is 365 full days. Material, Plant and finance supplier accounts
were flagged at 1,112, 5,717 and 752 days respectively. These tables
supply creation dates alone. No update history proves any breach.

Eight columns on six objects contain dates both before and after the
reference cutoff of 25 November at 06:00. Excluding a column whose maximum
is in the future discards the eligible dates in that column too. Filtering
rows before taking the maximum restores a date for budgets and supplier
contracts and changes the latest date on suppliers and confirmations.
The count of dated objects rises from 101 to 103. All 87 warnings and
their counts happen to stay the same here. A separate two-row regression
test shows how the two methods can disagree. Changing the calculation
alone would still leave the business meaning of the date unresolved.

We consulted [AWS Glue DataFreshness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-DataFreshness.html)
and [Databricks anomaly detection](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-quality-monitoring/anomaly-detection/)
on 20 December 2026. Glue supports a chosen date column and a time
condition. Databricks uses commit history to predict the next update.
They provide useful alternatives for defining evidence. Neither service
ran here. A future test should distinguish an agreed update clock from
creation, expiry and planned dates before ranking alerts.

## Reproduce the audit

1. From `tests/reference-data` run `python discovery_audit.py` in the
   locked environment. It regenerates all four sources locally and checks
   [the recorded aggregates](object-checks.json). The independent pass
   recomputes distinct values, dates and directed key membership from
   synthetic source rows without reading engine proposals. It uses no
   database or model. The raw price-list object is represented only for
   inventory, row count and absence of typed dates.
2. The first byte check failed. The trial volume used PyArrow 21.0.0
   and the local environment used 26.0.1. We verified all 168 data files
   and three DDL files on the original volume read-only in an isolated
   container. Only the supplier contracts Parquet bytes differed.
   The original fingerprint starts with `65b02ca7` and the regenerated
   fingerprint with `6084e53a`. We preserved both. A separate digest
   over that inventory using decoded Parquet column names, types,
   nullability and all 1,182 rows matched on both sides at `9a38981d`.
   The local replay requires the regenerated and shared decoded hashes.
   It does not reopen the historical volume. The original comparison was
   a separate check.
3. From `packages/engine` run `python -m trial.discovery_audit` and
   `python -m pytest tests/test_discovery_audit.py`. The replay checks
   all three archived inputs, the 21 tables and their reference fields,
   the 17 named relationships and one extra reference, the 147 object
   locations, the trial file layout and the reported counts. No archived
   SQL is executed. Run the same pytest command in `tests/reference-data`
   for the independent aggregation controls.

These are checks of existing runs, with no new timing comparison. The
recorded discovery times were 974.5 seconds for original native, 251.5
for original NVIDIA and 159.9 for the native repeat. Configurations,
dates and versions differed. The triage above does not change binding
scores, suppress any alert, authorize a rule or close Wave 0.
