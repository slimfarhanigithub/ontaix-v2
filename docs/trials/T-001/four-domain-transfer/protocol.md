# Protocol for the four-domain transfer test

Frozen on 21 December 2026 in Paris, before the first transfer read.
Start from local engine revision ae6f105. No model calls, no prompt
selection and no new questions. The source bank and inputs have already
been used. This is a regression test with no effect on any blind score.

Use all 264 archived opportunities from the [scoped trial](../scoped-holdout/README.md).
Keep 64 numerical and 16 unsupported first attempts per path.
Report the eight repeated attempts per path separately. Keep every
original rejection and refusal. Never reconstruct SQL from a digest.
Retain false acceptances even when execution is blocked.

For the 137 retained numerical drafts, run the archived scoped SQL
and the optional concise compiler with entity ranking enabled on the
same draft. Give every path the same compiler and checks. Reuse an
observation for identical SQL within an attempt. There are two changed
statements. Run each distinct version for each attempt, including
repeats, on all three matching inputs from the [entity controls](../entity-ranking/README.md).
Keep the existing authorization, metadata, closed vocabulary and SQL
checks. Validate and inspect each distributed plan before execution.

Python and SQLite must agree on every reference including type.
Use exact integer cross products for 36-19 because the previous
SQLite expression returned 200.5 on input 8 instead of an integer.
Check the new reference against all five earlier populations as well.
Include adjacent integers beyond binary64 precision. Require one
exact integer cell on **all three** populations for success. Report
incorrect numbers, invalid shapes, nulls, execution and planning
errors, withheld drafts and gaps. Compare first and repeat outcomes
on the same inputs. Count a correct gap only in the unsupported
section. Report observed read timings excluding planning, setup and
model time. Do not rank platforms by this shared local execution time.

The [fingerprint](../../../../packages/engine/trial/transfer_study.py)
covers the attempt register, SQL, fixtures, installation statements
and independent targets.

`4ee9d992d3686e43708abd81bfe1ffdf7e9112f49ffe8fb3b75463bee999d30b`
