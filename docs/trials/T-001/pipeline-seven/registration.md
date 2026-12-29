# Registration Of The Third Multistage Comparison

28 December 2026 in Paris. The [protocol](protocol.md), the [authoring brief](authoring.md), the comparison code and the data generator preceded authorship. The candidate is the revision that [the first requests](requests.json) name: the commit that adds the [inventory](sources.json) of 687 Python sources and two corrected tests on top of local QA revision `7dbb513`, with no change to the harness, the native route or the protocol. All work on later candidates stays outside this checkout.

## Selection

Three independent authors each received the common sections of the brief and the section of one business. No author received a previous question, candidate code, data or a result. Each wrote five questions with one interpretation each, and the names of one absent fact. Each author wrote their own replacements. The reviewer judged clarity, the kind of each question and overlap of meaning, and never whether a system can answer a question. No configuration, the native one included, was run on any question before this registration, and no stored reply was consulted.

An independent screen compared the 15 questions with the 307 earlier questions of the history. It judged seven to be the same calculation as an earlier question up to a value, a status, a place or one filter, or the same absent fact. Their authors were told the kind of calculation that was taken, never an earlier wording. The original wording and the reasons are retained here. Every [final question](questions.json) stays in the denominator.

- 51/1 “Comparing the four dye houses Amber, Madder, Lichen and Flax on the total dye cost of their Bleached treatments, how many cents separate the house with the highest total from the house with the lowest total? Use signed costs as recorded, so corrections reduce a total, and a house with no Bleached treatment has a total of 0 and still takes part in the comparison.” Same highest minus lowest of the four dye houses' signed totals over one status as an earlier question; only the status and the measure change.
- 51/4 “How many litres of water did the Lichen dye house consume for its Rinsed treatments in October 2026?” Same absent fact, the water a treatment uses, as two earlier questions.
- 52/0 “For undocumented operations done at the Spindle workshop with an operation day from 1 March 2026 to 31 May 2026, both days included, and more than 120 labour minutes (an operation of exactly 120 minutes is left out), what is their total charge in cents? Count negative charges as written, and answer 0 if no operation qualifies.” Same signed total of charges over undocumented operations at a workshop with a bound on labour minutes as two earlier questions; only the workshop and the bound change and a window of days is added.
- 52/1 “Taking only cancelled operations, add up the labour minutes for each of the three workshops, Spindle, Pulley and Piston, with a workshop that has no cancelled operation counting as 0 minutes. How many minutes separate the workshop with the highest total from the workshop with the lowest total? Negative minutes count as written.” Same highest minus lowest of signed group totals over one status as an earlier question of this business; the groups are workshops instead of regions and the measure changes. The screen called it borderline; the reviewer ruled it taken, as a changed grouping was ruled in the second study.
- 53/0 “For Ridge network checks diagnosed as Signal loss that logged 120 readings or more (exactly 120 included), what is the net adjustment in cents? Add the adjustments as recorded, negative corrections included, and answer 0 if no check qualifies.” Same signed total of adjustments over one diagnosis, a network and a bound on the reading count as an earlier question; only the network, the diagnosis and the bound change.
- 53/1 “Comparing the five networks (Dune, Marsh, Ridge, Prairie and Estuary), in how many of them were there strictly more Leak checks than Power fault checks over all time? A network where the two counts are equal, including both being zero, does not count.” Same count of groups in which one diagnosis has strictly more checks than another as two earlier questions; the groups are networks instead of stations.
- 53/4 “Which Ridge stations installed above 1,500 metres of elevation had more than three Drift checks in 2025?” Same absent fact, the height of a station above sea level, as an earlier question.

A second screen of the seven replacements accepted six and rejected one, which its author replaced again; a third screen accepted it.

- 52/0, first replacement “How many different Iron Valley work orders with an authorised amount of at least 250,000 cents (a work order of exactly 250,000 cents counts, a negative amount counts as written) have at least one started operation at the Pulley workshop? Count each work order once however many such operations it has, and answer 0 if none qualifies.” Same count of work orders of one region with a floor on the authorised amount and at least one operation of a given status as a question of the second study; only the region, the floor and the status change and a workshop replaces the window of days.

One wording was made precise at the reviewer's request, with no change of meaning: 52/3 first chose a region from the work orders opened in 2026 and then spoke of “all its operations”, which could be read as the operations of those work orders only. Its author restated that the later steps take every operation of the region, whatever the year of the work order, as its interpretation already said.

The third screen noted of the final 52/0 that a reader could take a largest value that is negative for zero; the wording gives zero for an empty set only and says that signs are kept, so the question stands.

Questions of the final bank share patterns with each other. The three questions of index 0 are single filters with a bound, two of them counts of distinct entities. 51/3 and 53/3 choose one entity by a total or a count and then add a measure over its rows, and 52/3 chooses a region in the same way before a count. The screens found close earlier questions for 51/3, 52/3 and 53/3 that differ in more than one respect, and the reviewer kept them.

## References

A first author wrote the [plain Python reference](../../../../packages/engine/trial/pipeline_seven_python.py) and a second author, who never saw it, the [SQLite reference](../../../../packages/engine/trial/pipeline_seven_sqlite.py), both from the final questions and their interpretations only. A third author wrote the [witness populations](../../../../packages/engine/trial/pipeline_seven_witnesses.py) by hand, 38 treatments, 9 work orders with 22 operations and 35 checks, and computed the twelve witness answers by hand, without running a reference. All three began after the bank was final, and none saw the work of another.

The two references agree on all 96 primary integers and all 12 witness integers at their first run, with the rows in either order. No author revised a module. Every witness value is nonzero and equals the hand calculation.

| Business | Index | Witness Value | Hand Derivation |
|---|---|---|---|
| 51 | 0 | 2 | Fixed Flax rows in 2026-03-01..2026-05-31 above 120 m: 101 (batch 10, 121), 102 (batch 10, 200), 107 (batch 15, 150); 103 is 120, 104 and 108 out of window, 105 Indigo, 106 Rinsed, 109 is -200; distinct batches {10, 15} = 2 |
| 51 | 1 | 30 | Tinted 2026 minus 2025: Amber 202 130 - 201 100 = 30; Madder 206 40 - 205 60 = -20; Lichen 207 25 - 0 = 25; Flax (209 150 + 210 -30) - 208 100 = 20; 203 (2027), 204 (2024), 211 (Indigo) left out; max = 30 |
| 51 | 2 | 184 | Madder 2025 distinct days 2025-01-05 (205), 03-03 (301), 03-05 (302, 303), 06-10 (304), 06-30 (305), 12-31 (306); gaps 57, 2, 97, 20, 184; 307 (2024) and 206 (2026) out of year; max = 184 |
| 51 | 3 | 2100 | Scoured sums: batch 20 = 401 100 + 402 50 = 150, batch 21 = 407 150, batch 22 = 408 200 + 409 -60 = 140, 410 Indigo left out; tie 150 -> batch 20; its hold rows 402 2500 + 403 -400 = 2100 (404 'hold', 405 ' HOLD', 411 'HOLD ' false; 406 Indigo left out) |
| 52 | 0 | 90 | Paused Piston ops in 2026-07-01..2026-12-31 with charge <= 15000: 501 (90 min, 15000), 502 (75 min, -500); 503 charge 15001, 504 2026-06-30, 505 Started, 506 Anvil, 507 Fen order, 508 2027; max = 90 |
| 52 | 1 | 1 | A vs B: Heath A = 701 15000 + 702 11000 + 703 -1000 = 25000, B = WO1 20000 + WO6 5000 = 25000 (equal, no; 704 Anvil out); Basin A = 603 3000 < B = 10000 + 25000; Orchard A = 721 60000 + 722 -15000 = 45000 < B = 10000 + 40000; Iron Valley A = 711 46000 > B = -5000 + 50000 = 45000; count = 1 |
| 52 | 2 | 30 | Completed ops on Heath orders: 701 2026-02-01 - WO1 2026-02-01 = 0, 702 2026-03-03 - 2026-02-01 = 30, 703 2026-01-20 - 2026-02-01 = -12; 704 Anvil left out; max = 30 |
| 52 | 3 | 2 | 2026 authorised: Heath WO1 20000 + WO6 5000 = 25000, Basin WO7 25000, Orchard WO3 10000, Iron Valley WO4 -5000 (WO2, WO5, WO8 not 2026; WO9 Fen out); tie -> Basin; Basin ops 601 100, 602 60, 603 20, 604 40, 605 30, 606 50 (506 Anvil out), mean 300/6 = 50; Queued or Paused above 50: 601, 602 = 2 |
| 53 | 0 | 2 | Passed Estuary checks with adjustment <= -2500: 801 (station 7, -2500), 802 (station 6, -3000), 807 (station 6, -4000); 803 -2499, 804 +2500, 805 Signal loss, 806 Tundra; distinct stations {6, 7} = 2 |
| 53 | 1 | -400 | Power fault: Marsh 811 1200 + 812 -300 = 900; Dune 813 2000 + 814 -700 = 1300; 815 Tundra and 816 Leak left out; 900 - 1300 = -400 |
| 53 | 2 | 4 | Prairie Drift days in 2025-10-01..2025-12-31 on Monday to Friday: 2025-10-01 Wed (821, 822), 2025-10-03 Fri (830), 2025-11-05 Wed (829), 2025-12-31 Wed (825); 823 Sat, 824 Sun, 826 2025-09-30, 827 Signal loss, 828 Tundra; 4 days |
| 53 | 3 | 37 | Exact hold counts: station 30 = 841, 842 (2); station 31 = 843, 844 (2; 845 'hold' false); station 32 = 847, 848 (2; 846 Tundra out); tie -> station 30; its unmarked readings 849 40 + 850 -15 + 852 12 = 37 (851 Tundra out) |

## Constant Vectors

Four questions give the same value, 0, on all eight primary populations, because the populations of the frozen generator hold no row that meets their filters.

| Business | Index | Constant | Witness Value | Why The Primary Populations Give The Constant |
|---|---|---|---|---|
| 51 | 0 | 0 | 2 | No Fixed treatment at Flax lies in the window of 2026 with more than 120 metres |
| 52 | 2 | 0 | 30 | No Completed operation belongs to a work order of Heath |
| 53 | 0 | 0 | 2 | The lowest adjustment of a Passed check at Estuary is -1,958 cents, above the bound |
| 53 | 2 | 0 | 4 | No Drift check at Prairie lies in the last quarter of 2025 |

Three more questions are nonzero on few primary populations: 51/2 and 52/0 on one each, 51/1 on two. On the primary populations a statement that returns 0 for another reason earns the point of the four constant questions; the witness separates it for the native arm, as the protocol provides. The generator was frozen before authorship and the questions are not replaced for this. The second study had two constant questions; this bank has four, and its result is read with that in mind.

## Absent Facts

| Business | Absent Fact | Registered Names |
|---|---|---|
| 51 | Operator of a treatment | 20 |
| 52 | Customer satisfaction rating | 16 |
| 53 | Manufacturer of an instrument | 20 |

The names are those the [authors listed](gaps.json), unchanged. A refusal is credited by the exact matcher of the first study.
