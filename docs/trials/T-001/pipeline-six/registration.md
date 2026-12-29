# Registration Of The Second Multistage Comparison

26 December 2026 in Paris. The [protocol](protocol.md), the [authoring brief](authoring.md), the comparison code and the data generator preceded authorship. Local QA revision `674bc0a` locked the candidate, including development revision `7443783`, the shared evaluation code and an inventory of 660 Python sources. All work on later candidates stays outside this checkout.

## Selection

Three independent authors each received the common sections of the brief and the section of one business. No author received a previous question, candidate code, data or a result. Each wrote five questions with one interpretation each, and the names of one absent fact. Each author wrote their own replacements. The reviewer judged clarity, the kind of each question and overlap of meaning, and never whether a system can answer a question. No candidate coverage was measured on any question before this registration.

An independent screen compared the 15 questions with the 292 earlier questions of the history. It judged seven to be the same calculation as an earlier question up to a value, a status, a place or one filter. Their authors were told the kind of calculation that was taken, never an earlier wording. The original wording and the reasons are retained here. Every [final question](questions.json) stays in the denominator.

- 51/0 “What did we spend on dye, in cents, for rinse treatments at Lichen and Flax that covered 250 metres of fabric or more? Rows of exactly 250 metres count, negative corrections count as written, and if there are none the answer is 0.” Same signed total of dye cost over one status, two dye houses and a floor of metres as two earlier questions; only the status, the houses and the floor change.
- 51/1 “Looking at the four dye houses one by one, at how many of them were there more fixing treatments than tinting treatments? A house where the two counts are equal, or where neither happened, does not count.” Same count of groups in which one status has strictly more rows than another, a missing count being zero, as an earlier question on fabric batches.
- 52/0 “How many labour minutes did we book on completed operations in the Pulley workshop between 1 March 2026 and 31 May 2026, both days included? Corrections are negative and count as written. If there are none, the answer is 0.” Same total of labour minutes on Completed operations at Pulley as two earlier questions; only a window of days is added.
- 53/0 “I'm sizing up the costly drift cases on the coast side. Taking Dune and Marsh together, how many readings in total sit on Drift checks whose adjustment was 2,500 cents or more? A check at exactly 2,500 cents is in. Add the reading counts as they are written, negative corrections included, and give me 0 if no check qualifies.” Same signed total of reading counts over two networks, a diagnosis and a bound on the adjustment as two earlier questions.
- 53/1 “On Ridge, which stations are losing signal more often than they pass? Count the stations that have strictly more Signal loss checks than Passed checks, looking only at their Ridge checks. A station with at least one Signal loss check and no Passed check counts; a station where the two numbers are equal does not. I just need the number of such stations.” Same count of stations with strictly more checks of a diagnosis than Passed checks as an earlier question; only a network is added.
- 53/2 “How long has Estuary been dealing with power faults? Take the day of the earliest Power fault check there and the day of the latest one, and tell me how many days lie from the first to the second: the later date minus the earlier date, so two checks on consecutive days give 1. If every Power fault check in Estuary fell on one single day, or there was none at all, the answer is 0.” Same number of days from the earliest to the latest check of one diagnosis in one network as an earlier question on Ridge and Leak.
- 53/4 “For the mountain review I need the number of Drift checks on Prairie that were done at stations sitting above 1,500 metres. Can you give me that count?” Same absent fact, the height of a station above sea level, asked as a count under a threshold, as an earlier question.

A second screen of the seven replacements accepted six and rejected one, which its author replaced again; a third screen accepted it.

- 53/1, first replacement “How uneven is drift across our networks? For each of the five networks, Dune, Marsh, Ridge, Prairie and Estuary, total the readings on its Drift checks, negative corrections counted as written and a network with no Drift check standing at 0. What is the gap between the network with the biggest total and the network with the smallest total, biggest minus smallest?” Same highest minus lowest of the five networks' totals of reading counts as an earlier question; only a diagnosis is added.

One wording was made precise at the reviewer's request, with no change of meaning: the replacement of 52/0 first read “an authorised amount of at least 1,000.00” without a unit, and its author restated it as “at least 100,000 cents”, the value of its interpretation.

Two questions of the final bank share one pattern with each other, a group chosen by a total and a count inside it (51/3 and 52/3), and the screen found it in no earlier question. The replacement of 51/1 is a range of group totals, a shape that earlier banks hold for other businesses only.

## References

A first author wrote the [plain Python reference](../../../../packages/engine/trial/pipeline_six_python.py) and a second author, who never saw it, the [SQLite reference](../../../../packages/engine/trial/pipeline_six_sqlite.py), both from the questions and their interpretations only. A third author wrote the [witness populations](../../../../packages/engine/trial/pipeline_six_witnesses.py) by hand and computed the twelve witness answers by hand, without running a reference. After the replacements each of the three updated their own work without seeing the others'.

The two references agree on all 96 primary integers and all 12 witness integers, with the rows in either order. Every witness value is nonzero and equals the hand calculation.

| Business | Index | Witness Value | Hand Derivation |
|---|---|---|---|
| 51 | 0 | 450 | Madder S rows with cost < 10000: id 35 (450 m, -500), id 36 (300 m, 9999), id 37 (-900 m, 100); max 450; id 28 (20000) and id 34 (exactly 10000, 700 m) are out |
| 51 | 1 | 750 | X metres per house: Amber 50+50 = 100, Madder 900-150 = 750, Lichen none = 0, Flax -80+200 = 120; Indigo 1200 is outside; 750 - 0 = 750 |
| 51 | 2 | 3 | Amber B days in 2026-04-01..2026-06-30 on a weekend: 04-04 Sat (twice, counted once), 04-05 Sun, 06-28 Sun = 3; 04-01 Wed, 03-29 and 07-04 are out; 04-11 row is S |
| 51 | 3 | 2 | Batch totals: 20 = 30000+20000+0 = 50000, 21 = 60000-10000 = 50000, 22 = 45000 (Indigo row out), 18 = 19799; tie gives batch 20; hold rows of 20: ids 27 and 28 (not ' HOLD') = 2 |
| 52 | 0 | 2 | Heath WOs opened 2026-07-01..2026-12-31 with >= 100000 and a K op: 109 (07-01, 100000, two K) and 110 (12-31, 250000) = 2; 111 06-30, 112 2027-01-01, 113 99999, 114 no K, 117 K only in Lathe, 118 negative are out |
| 52 | 1 | -2 | Undocumented ops: Basin ids 209, 210, 212 = 3; Orchard ids 216-220 = 5 (221 newline and 222 text are documented, 223 Lathe is out); 3 - 5 = -2 |
| 52 | 2 | 7 | C ops with day gap > 30: WO 103 ids 201 (31), 202, 204, 205, 207 = 5 (203 is 30, 208 Lathe out); WO 101 id 214 (31) = 1 (213 is 30, 215 is -37); WO 104 id 225 (31) = 1; 226 is 1, 234 is 9; total 7 |
| 52 | 3 | 2 | Region totals: Basin 40000+20000 = 60000, Iron Valley 60000, Heath 2014999-1954999 = 60000, Orchard 15000, Fenland out; three-way tie gives Basin; Basin A undocumented ops ids 209, 210 = 2 |
| 53 | 0 | 3 | Ridge E rows with readings < 15: 2026-03-01 (14 and 3, one day), 03-03 (-4), 03-04 (0) = 3 days; 03-02 has exactly 15; D, Tundra and Dune rows are out |
| 53 | 1 | 2 | Prairie non-V distinct days per station: 80 = {04-01, 04-02} = 2 (three rows), 81 = {04-03, 04-04} = 2 (V days out), 82 = {04-07, 04-08} = 2 (Tundra out), 50 = 1; max 2 |
| 53 | 2 | 4 | Marsh W days: 2024-02-28, 02-29 (two rows), 03-01, 03-02 is a run of 4 (03-03 is Tundra, 02-27 is L); 2025-12-31..2026-01-02 is 3; 2026-05-10 is 1; longest 4 |
| 53 | 3 | 1600 | Marsh exact HOLD per day: 05-10 has 2, 05-12 has 2, 05-11 has 1 ('HOLD ' is not exact); earliest top day 2026-05-10; non-V release rows that day: 1000 - 300 + 200 + 700 = 1600 (V 5000 and Tundra 9000 out) |

## Constant Vectors

Two questions give the same value on all eight primary populations: 51/2 and 52/0 are 0 on each, because the populations of the frozen generator hold no row in the windows of 2026 that these questions name. Their witness values are 3 and 2. On the primary populations a statement that returns 0 for another reason earns the point of these two questions; the witness separates it for the native arm, as the protocol provides. The generator was frozen before authorship and the questions are not replaced for this.

## Absent Facts

| Business | Absent Fact | Registered Names |
|---|---|---|
| 51 | Dye bath temperature | 18 |
| 52 | Serviced machine | 15 |
| 53 | Duration of a check | 21 |

The names are those the [authors listed](gaps.json), unchanged. A refusal is credited by the exact matcher of the first study.
