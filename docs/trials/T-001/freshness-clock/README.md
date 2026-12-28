# Which tables are at least 365 days behind?

20 December 2026, Paris. T-001 discovery, US-141.

**A correct total hid six mistakes.** Before the fix native reported five
tables. Only two belonged on the list. It lost time zone offsets and
fractions of a second by reading just the first 19 characters of each
timestamp. It could also raise an error with an explicit UTC cutoff.
The corrected engine identified all five expected tables in each of
three live passes on the same twelve synthetic views.

## Reference calculation

Use 1 January 2026 at 00:00 UTC as the observation cutoff. The newest
eligible value is exactly then. Subtracting 365 full days gives
1 January 2025 at 00:00 UTC. Values at or before that boundary qualify.
The following expectations come directly from the view literals.
Each view contains a single value.

| View | Time relative to the boundary or cutoff | Previous alert | Expected and observed after fix |
|---|---|---|---|
| early_offset | 23:00 at -02:00 the night before is one hour after the boundary | Yes | No |
| boundary | 05:45 at +05:45 is exactly at the boundary | No | Yes |
| late_offset | 01:00 at +03:00 is two hours before | No | Yes |
| paris_winter | 01:00 in Paris is exactly at the boundary | No | Yes |
| picosecond_after | One picosecond after | Yes | No |
| picosecond_before | One picosecond before | Yes | Yes |
| wall | Just under one second after, without a zone | Yes | No |
| day | Calendar date of the boundary | Yes | Yes |
| future | One picosecond past the observation cutoff | No | No |
| current_stamp | Exactly at the cutoff | No | No |
| first_fold | 26 October 2025 at 00:30 UTC | No | No |
| second_fold | 26 October 2025 at 01:30 UTC | No | No |

Each positive case is 365 completed days behind. The future value is
excluded. A separate two-table regression checks this because the
cutoff itself is present in the twelve-view test.

## What changed

[Trino 484 timestamp types](https://trino.io/docs/current/language/types.html)
permit up to twelve fractional digits. On the autumn clock change both
October values printed identically as 02:30 in Europe/Paris. For zoned
maxima only, the trial reader now calls
[at_timezone](https://trino.io/docs/current/functions/datetime.html)
before converting the result to text. That preserves both distinct UTC
times and the fractional digits.

Native inventory validation and discovery now use the same parser.
It counts integer picoseconds, checks offsets before comparing, and
rejects named local times that are ambiguous or do not exist. An explicit
offset resolves the repeated hour. The default cutoff is UTC. For the
comparison, calendar dates start at midnight and unzoned fields and
cutoffs use the UTC clock. This convention cannot establish a source's
local time zone. Sources that need local calendar semantics require a
declared interpretation.

Python [datetime](https://docs.python.org/3/library/datetime.html) distinguishes
offset-aware and naive values. Following the [zoneinfo guidance](https://docs.python.org/3/library/zoneinfo.html),
the engine now directly requires [tzdata](https://pypi.org/project/tzdata/).
With system zone lookup disabled, a minimal wheel install without the
Trino extra correctly measured a one-picosecond difference between a Paris winter
timestamp and a UTC timestamp. Sources checked 20 December 2026.

The rule still ignores a column whose maximum is in the future. It cannot
recover earlier dates from that column or tell whether a value records a
creation, an expiry or a real update. See the [earlier audit](../native-repeat/discovery-audit.md#a-date-can-be-old-without-the-data-being-stale).
No original trial figures changed.

## Live checks and replay

All four runs used one isolated Trino 484 memory catalog, no host mount,
external network, published port or model call. Setup created the schema
and views. The native reader checked the repeated hour, inspected metadata
and read the twelve profiles. Every read and view body passed validation
and a distributed plan check. The audit matched all 79 events per pass.

| Observation in order | Cutoff form | False alerts | Missed | Profile median / maximum ms |
|---|---|---:|---:|---:|
| [Prior code at ad23cce](before.json) | Unzoned | 3 | 3 | 48.34 / 106.22 |
| [First correction](after.json) | Unzoned | 0 | 0 | 49.62 / 134.39 |
| [Explicit clock](clock.json) | UTC | 0 | 0 | 92.30 / 281.47 |
| [Final verification](confirmed.json) | UTC | 0 | 0 | 41.33 / 78.53 |

Times cover twelve SELECTs per pass, each from HTTP submission to final
response including planning. They exclude the two preceding checks and
the wait for the audit event. Fixed order, a shared coordinator and tiny
views make a performance conclusion unwarranted.

From `packages/engine`, run `python -m pytest -q tests/test_freshness_clock.py`
in the locked development environment. The offline checks pin all four
observations, verify statement digests, identities, inputs and 316 distinct
event identifiers, and replay the corrected reader and discovery against
the three sets of captured results. They retain the prior output separately.
In 600 generated pairs the tests vary offsets, fractions and day distances
against an independent elapsed-day calculation. Separate cases vary the
number of fractional digits.
