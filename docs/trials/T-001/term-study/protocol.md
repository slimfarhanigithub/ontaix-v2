# Independent test of English entity operations

Lock the selector before inviting an author without its source to
write twelve new questions. Eight ask about existing business
operations. Two request a missing subject. Two require a restriction
outside these operations. The author knows the operations and the
release, making this a targeted test. It cannot change any score in
the [main comparison](../combined-five/README.md).

Run one private, direct Qwen3 4B Instruct 2507 call for each eligible
request. The runtime can select only a released operation or skip.
No examples, SQL generation, retries, tools or second calls. Local
rejections still count. Compare the chosen operation with the
independently authored meaning. Require exact agreement on eleven
scoped inputs with both the Python and SQLite references. Count
a wrong key as a failure even if values happen to agree. Require
a specific missing subject for a named refusal. For unsupported
restrictions report withheld, skipped, unsafe and error separately.
Record model and data timings separately. Any numerical proposal on
an unavailable request is unsafe and the test harness must withhold
it from execution. These reports are separate from routine Ask.
