# Registration Of The Fifth Multistage Comparison

28 December 2026 in Paris. The [protocol](protocol.md), the [authoring brief](authoring.md), the comparison code and the data generator preceded authorship: they are commit `eb3c01b`. The candidate is the native route of development revision `302827d`, which the [first requests](requests.json) name. The frozen revision is `d8ed3a1`: it adds the [inventory](sources.json) of 708 Python sources to `eb3c01b`, with no change to the harness, the native route, the generator or the protocol. In the frozen revision every file of the native route and of `ontaix_engine` is the file of `302827d`; only the modules and tests of the studies differ. The registration adds only the files the brief names.

## Selection

Three independent authors, none of whom wrote for an earlier study, each received the common sections of the brief and the section of one business. No author received a previous question, candidate code, data or a result. Before writing, the three question authors were told, in general words and with no earlier wording, the kinds of calculation and of absent fact that the screens of the third and fourth studies had found taken, so that fewer questions would need a replacement. Each wrote five questions with one interpretation each, and the names of one absent fact. Each author wrote their own replacements. The reviewer judged clarity, the kind of each question and overlap of meaning, and never whether a system can answer a question. No question was replaced because of what a system can answer. No configuration, the native one included, was run on any question before this registration, and no stored reply was consulted.

An independent screen compared the 15 questions with the 337 earlier questions of the history: the 322 of the fourth study's history and the 15 questions of the fourth bank. It judged four to be the same calculation as an earlier question up to a value, a status, a place or one filter, or the same absent fact. Their authors were told the kind of calculation that was taken, never an earlier wording. The original wordings and the reasons are retained here. Every [final question](questions.json) stays in the denominator.

- 57/4 “What was the average wash temperature, in degrees Celsius, of the Washed loads at Cobble in the last month on record?” Same absent fact, a temperature of the work, as three earlier questions.
- 58/1 “How many removal jobs cost more in trips than they were quoted? For each job, add up the trip cost of all its trips, at any depot and with any status, with corrections counted as written, and compare that total with the job's own quote. Count the jobs whose trip total is strictly greater than their quote. A job with no trip has a trip total of 0, so it counts only if its quote is negative. Each job counts at most once.” Same count of parents whose signed total over their detail rows is strictly greater than their own signed amount, a parent without rows totalling 0, as an earlier question.
- 59/0 “Looking only at alterations in stage Sewn or Fitted that have a positive seam count, keep those whose fee is at least 300 cents per seam, meaning the fee in cents is greater than or equal to 300 times the seam count (exactly 300 cents per seam counts). What is the total number of seams on the alterations kept, across all five ateliers? If none is kept, the answer is 0.” Same total of a quantity over rows kept by a rate per unit, rows of no positive quantity left out, as three earlier questions; only the statuses, the places and one side of the rate band change.
- 59/3 “First, for each garment, find the latest day on which it had any alteration, of any stage, at any atelier. Then, taking only the Fitted alterations that fall on their own garment's latest day, what is their total fee in cents, with negative fees subtracted as written? If there are none, the answer is 0.” Same latest day of each entity over all its rows, then a total of a measure over the rows of that day, as two earlier questions; only one status filter is added.

The first screen called two questions borderline, and the reviewer kept them because each differs from its nearest earlier question in two respects. 57/0: the note filter becomes a status filter and a place filter is added. 57/2: the grain and the calendar test both differ.

One wording was made precise at the reviewer's request, with no change of meaning: 57/1 first took “every load of the washer at Alder, Briar, Cobble and Dunmore”, which could be read as one set per laundry. Its author restated that the loads of a washer at all four laundries form one set, as its interpretation already said.

When the reviewer asked for the replacements of 59/0 and 59/3, he also named three calculations of other authors of this bank as kinds to avoid, an excess above a threshold, a ratio of totals rounded down and the N highest parents, so that the bank would not repeat itself. No earlier bank had taken them.

A second screen compared the four replacements with the history. It judged 57/4, 58/1 and 59/3 distinct, and 59/0 borderline; the reviewer kept 59/0, which differs from its nearest earlier question by a status filter and by an upper bound, two respects. The screen doubted whether 59/3 defines an unnoted alteration by the note, as its question does, or by the verified condition, as its interpretation does. The doubt does not arise: the brief defines that condition as exactly the note being absent, and the harness checks every row of every population against the definition.

## References

A first author wrote the [plain Python reference](../../../../packages/engine/trial/pipeline_nine_python.py) and a second author, who never saw it, the [SQLite reference](../../../../packages/engine/trial/pipeline_nine_sqlite.py), both from the final questions and their interpretations only. A third author wrote the [witness populations](../../../../packages/engine/trial/pipeline_nine_witnesses.py) by hand, 20 loads, 13 jobs with 13 trips and 23 alterations, and computed the twelve witness answers by hand, without running a reference. All three began after the bank was final, and none saw the work of another.

The two references agree on all 96 primary integers and all 12 witness integers at their first run, with the rows in either order. No author revised a module. Every witness value is nonzero and equals the hand calculation.

| Business | Index | Witness Value | Hand Derivation |
|---|---|---|---|
| 57 | 0 | 4000 | W at Alder or Briar above 4000: load 1 (5000-4000=1000) + load 13 (6000-4000=2000) + load 14 (5000-4000=1000) = 4000; load 9 at exactly 4000, load 10 at 3000, load 12 (Elmwood) and load 19 (Cobble) excluded |
| 57 | 1 | 3 | washer 2 single load 4000 > 0 yes; washer 4 max 6000 > 5000-2000+0+0=3000 yes; washer 5 max 4500 > 100 yes; washer 1 max 5000 vs 8550 no; washer 3 tie 3000 vs 3000 no (load 12 Elmwood excluded); washer 6 single -50 no; count 3 |
| 57 | 2 | 5 | W or P on day 1 to 15: (1,2024-01) load 1 day 15; (3,2025-01) load 11; (4,2024-03) loads 13 and 14 once; (5,2024-05) load 19; (6,2024-06) load 20 day 15; loads 2 (day 16), 9 (day 29), 10 (day 31) and 12 (Elmwood) excluded; 5 pairs |
| 57 | 3 | 3 | washer 1 first D 2024-02-01 (load 3): R load 5 on 2024-02-02 counts, load 4 same day and load 8 before do not, load 7 Elmwood excluded = 1; washer 4 first D 2024-03-20: R loads 16 and 17 on 2024-04-01 = 2; washer 5 has no D; 1+2 = 3 |
| 58 | 0 | -17 | Quarry U with 1 to 40 boxes: trip 1 (10 boxes, -1005) and trip 2 (40 boxes, 200); trips 3 (41), 4 (0), 6 (-2) out, trip 5 Moss; floor(-805/50) = floor(-16.1) = -17 |
| 58 | 1 | 2 | quotes Eastgate 50000+10000+7000=67000, Millbrook 30000+9000+5000=44000, Southfield 30000+9000+5000=44000, Westcliff -2000+20000+5000=23000 give E1 M2 S3 W4; boxes Eastgate 10+0+30-2+12=50, Millbrook 40+5+5=50 (trip 7 Fenwick excluded), Westcliff 35+10=45, Southfield 41 give E1 M2 W3 S4; Eastgate and Millbrook match = 2 |
| 58 | 2 | 2 | U boxes by month: 2024-01 10+35=45, 2024-02 0, 2024-03 40, 2024-04 41+0=41, 2024-05 5, 2024-06 -2 (trip 7 Fenwick excluded); rises in 2024-03 (40 > 0) and 2024-04 (41 > 40) = 2 |
| 58 | 3 | 71 | top ten jobs 1,2,3,5,7,8,9,10,11,12 (job 13 tied at 5000 is eleventh, job 6 Northholm excluded); non-held trips: job 1 trip 1 (10) + trip 4 (0), trip 9 held; job 2 trip 5 (5), trip 2 held; job 3 trip 3 (41); job 7 trip 6 (-2); job 10 trip 10 (12); job 11 trip 11 (5); trip 7 Fenwick excluded; 10+0+5+41-2+12+5 = 71 |
| 59 | 0 | 2 | W sums per garment: g1 3000+2000=5000 yes, g2 21000-1000=20000 yes, g3 25000 no, g4 4999 no, g7 6000-1500=4500 no, g6 only W at Heron excluded; count 2 |
| 59 | 1 | 1 | distinct garments with F: Linnet g3,g5 = 2; Wren g4,g5 = 2; Plover g1 = 1; Siskin g4 = 1; Finch g2,g6,g7 = 3 (g6 twice counted once; Heron excluded); 3-2 = 1 |
| 59 | 2 | 2 | 2024-01 has Linnet, Wren, Plover, Siskin, Finch; 2024-03 has all five; 2024-02 lacks Finch (Heron excluded); 2024-04 and 2025-02 only Finch; 2 months |
| 59 | 3 | 10199 | garments at two or more ateliers: g1, g2, g4, g5 (g3, g6 with Heron excluded, g7 single); unnoted fees: g1 3000+500=3500, g2 -1000+400=-600, g4 300+4999+200=5499 (Heron row excluded), g5 600+800+900-500=1800; 3500-600+5499+1800 = 10199 |

## Constant Vectors

No question gives the same value on all eight primary populations. Two are 0 on most of them: 58/2 on five of the eight and 59/1 on four. On those populations a statement that returns 0 for another reason gives the right figure, but a calculation earns its point only with the exact integer on all eight, and each witness value, 2 and 1, is nonzero.

## Absent Facts

| Business | Absent Fact | Registered Names |
|---|---|---|
| 57 | Spin speed of a load | 35 |
| 58 | Deposit paid by a customer | 21 |
| 59 | Fabric of a garment | 42 |

The names are those the [authors listed](gaps.json), unchanged. A refusal is credited by the rule of the [protocol](protocol.md): every name it gives has a reading, the fact it names or the words of the question, among these names, by the exact matcher of the first study.
