# Which visits belong to registered units?

20 December 2026 in Paris. T-001, US-141. This protocol precedes receipt
of the independent author's questions and rules. The 3,512-byte ASCII
packet has SHA-256
`61c34aa6b37c5baafa017a61660158056e24adb7ea743ac775026fd0a929001e`.

## Inputs

Use two separate Trino 484 memory catalogs in a network-isolated
coordinator. Release only `memory.ops.visits` and `assets.ops.units`,
joined on unit ID. The visit fields are visit ID, unit ID, service day,
outcome (Passed, Failed, Pending) and fee in cents. A registered unit
has a unit ID and a region (Coast or Hill). The two regions are names
in the questions. Include unregistered visits, registered units without
visits, single-day and multi-day histories, ties at both extremes, zero
fees and outcome changes. Use independent random seeds 21089, 36217,
67343. Vary population sizes, assignments and insertion order. Check
the actual rows and schema of each release against the generator.

A01 to A04 test the outcome on a chosen visit. A05 and A06 sum fees
on chosen visits. A07 and A08 filter eligibility before choosing.
A09 and A10 count across distinct dates. A11 and A12 cover ordinary
aggregates. A13 and A14 include units without matches. U01 and U02 ask
for facts absent from the release. All supported cases require one
integer across both catalogs. Verify answers separately in Python and
SQLite. Check the effect of reversing the day and ID orders separately
and dropping regional and registration constraints.

## Comparison

Keep the native control, the identical [ranking paragraph](../station-order/protocol.md)
on the native candidate, LangChain Classic and LlamaIndex. No correction
turns, examples or stored answers. Both native paths retain the opt-in
scalar check. Each path gets the same catalog and question with the
existing adapter-specific output format. Rotate the first path by question
and repeat the entire sequence in reverse. Run one EU request per attempt
with the same model and [rates](../meter-order/README.md#time-and-usage).
Reserve 5,000 uncached input tokens and 1,200 output tokens each within
a separate EUR 3.10 estimate for 128 requests. No retries. Stop on service
failure. Keep the two passes separate from earlier measurements.

Apply one common release check on every proposed read. Only exact
released names may be used. Withhold all unsupported requests before
planning, even if an adapter proposes SQL. Verify and plan every allowed
read and reconcile statement events, identities and input catalogs.
Use the setup identity only to create synthetic fixtures and the native
read-only identity for data and proposal checks. Send no rows, study
identifiers, reference instructions or model replies to the provider.

## Decision rule

Score one answer per question and pass only if one integer is correct
on all three populations. Keep incorrect numbers, incorrect shapes,
false refusals, technical rejections and unavailable proposals separate.
Count a missing-fact refusal only if it names the missing term. Also
inspect unsupported proposals and extra claims of missing information.
Report exact gains and losses against the control, time to provider
response and to read data, and estimated token cost by path.

Advance the ranking instruction to further testing only if it improves
ordered answers over native in each pass without losing an existing
correct control, introducing any new wrong number or losing a named
refusal. No result here changes production. Two memory catalogs test
cross-catalog SQL and access, not heterogeneous connector performance.
