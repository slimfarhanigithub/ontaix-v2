# When a relationship can be confirmed

20 December 2026, Paris. Wave 0, US-141, T-001. Local verification of
native discovery and the hybrid trial. The selected engine and the scores
in the [original repeat](README.md) are unchanged.

**A contradictory measurement could confirm a relationship.** In one
regression a column had three filled rows and two different reference
values. The check reported both values missing and one matching row.
Those facts cannot all hold for a stable text key. The previous code
accepted the match. Other reproductions included a target with too few
rows, changed source counts, fractional counts truncated to integers and
untrusted text from a type label or driver reaching a result or error.

## What happens now

- Check the shape of the Trino reply before conversion. Require one row
  containing three nonnegative integers and two recognized scalar type
  labels. A Boolean or a numeric string cannot stand in for a count.
- Compare both types with the profiled columns. Reject conflicting
  explicit widths and skip unsupported types before querying. Use the
  catalog spelling in findings when a reader reports a compatible alias.
- The reference count must equal the number of filled rows in the source
  profile. A missing key requires at least one unmatched row and vice versa.
  Repeated references can point to one target. Duplicate target keys must
  never multiply the source rows.
- When text conversion preserves equality, subtract the number of distinct
  missing keys from the number of distinct reference values. The difference
  must fit the matching row count and must be positive exactly when any
  rows match. It must also fit the number of filled target rows. For a
  target with equality-preserving conversion, the tighter limit is the
  number of distinct target keys.
- A named relationship with inconsistent evidence stops discovery. An
  inconsistent optional measurement produces a logged warning and no
  suggestion. A valid partial match on an optional probe cannot support
  a type mismatch finding. Provider outages stop both paths with a
  generic error. Valid empty or
  disjoint measurements can still establish zero matches. One valid match
  confirms overlap only. It cannot prove the business meaning of a link.

The [reader](../../../../packages/engine/ontaix_engine/native/inventory.py)
uses the existing profiles and one aggregate per checked relationship.
The checks add no model requests or data reads. A row inserted between the
profile and the probe was detected in a database regression. Edits that
preserve counts can still escape detection. These are separate reads with
no guarantee of a common snapshot.

## Independent count checks

The [regressions](../../../../packages/engine/tests/test_join_integrity.py)
enumerate possible row combinations for up to four filled text references
and four integer targets. Exactly 139 of 1,375 candidate count combinations
could be produced. All 139 passed and the other 1,236 were rejected.
This exhaustive result applies to those small count ranges.

On 64 new synthetic populations the SQLGlot translation of the Trino
aggregate ran in SQLite. An independent calculation used direct string
membership in the set of non-null target keys. All 64 triples agreed.
There were 7,802 reference rows, 208 nulls, 2,240 matches and 5,354
unmatched references. The sum of distinct missing keys per population
was 1,461. Of the 64 populations, 60 contained duplicate non-null targets.
All 64 included partial matches. Separate tests cover empty, disjoint
and complete matches. SQLite reports a null storage class in the absence
of a value. The simulator supplies the declared type in that case.

The [source audit](discovery-audit.md) supplied the count checks for 18
links. All 17 named relationships also passed the full profile comparison.
The remaining goods receipt reference has no archived source column
profile. Only its aggregate and type labels were checked here.

## Generated joins on Trino 484

The [trial runner](../../../../packages/engine/trial/check_join_profiles.py)
generates both sides in SQL. Each statement ran once on an isolated local
server with networking disabled, under the read-only trial identity. The
client verified a successful completion event with the exact SQL, identity
and no catalog inputs for each statement. We replayed each five-field
response through the same runner, checked the exact raw type labels and
compared it with counts from the input generator. All eight agreed.

| Input | Filled | Unmatched | Distinct missing | Client ms |
|---|---:|---:|---:|---:|
| Empty | 0 | 0 | 0 | 1,730.34 |
| Empty with changed types | 0 | 0 | 0 | 203.13 |
| Only nulls | 0 | 0 | 0 | 218.05 |
| Empty target | 3 | 3 | 2 | 456.00 |
| Disjoint | 3 | 3 | 2 | 236.26 |
| Duplicate target | 4 | 1 | 1 | 197.54 |
| Integer to integer | 3 | 1 | 1 | 147.35 |
| One million references | 1,000,000 | 100,000 | 1,000 | 2,133.75 |

The million-row case repeats 10,000 keys 100 times. The target contains
two copies of the first 9,000 keys. The first empty query includes cold
startup effects. These single client timings run from statement submission
to the final response. They exclude the subsequent audit check and replay.
They do not estimate production latency or compare drafting engines.

Trino documents the aggregate [arbitrary](https://trino.io/docs/current/functions/aggregate.html)
and [typeof](https://trino.io/docs/current/functions/conversion.html)
used by this probe. Three more live controls checked how text conversion
changes distinct counts. Fixed-width strings and decimals each retained
two distinct values across three inputs. **One instant produced two
different strings** when written as noon UTC and 13:00 Europe/Paris on
10 January 2026. Trino renders [timestamps with time zones](https://trino.io/docs/current/language/types.html)
using the stored zone. The guard avoids subtracting distinct text keys from
distinct timestamps.

## Reproduction

From `packages/engine` run `python -m pytest tests/test_join_integrity.py
tests/test_trial_join.py tests/test_join_evidence.py` in the engine
environment. The eight generated queries can be repeated against an
isolated local trial instance with `python -m trial.check_join_profiles
--port 18081`. The timing and cast controls above were separate local
measurements. No external model or business data was used.
