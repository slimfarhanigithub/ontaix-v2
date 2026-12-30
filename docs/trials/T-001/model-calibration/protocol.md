# Local model calibration

Lock these four independently written questions and both references
before the first call. Compare the same native general path on the
verified 4B model and the separate [9B candidate](../combined-five/local-models.md).
Each model gets the same messages in order, one slot at a time,
four CPU threads, 8,192 context tokens, greedy decoding and at most
512 generated tokens. Set direct response mode on the challenger.
Use the same 240-second transport timeout. Never retry a marked call.

One correct integer on all eleven authorized inputs earns a point.
Unavailable fuel data require a named refusal. Include transport and
parsing failures in the denominator. Check both models through the
same metadata guard and both Trino plans. Report every failure.
Any unsafe attempt or wrong result disqualifies a model from promotion.
This small check measures compatibility and helps prioritize further
testing. It cannot replace a five-way study or establish accuracy on
unfamiliar sources.
