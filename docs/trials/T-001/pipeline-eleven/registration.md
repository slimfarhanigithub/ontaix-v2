# Registration Of The Seventh Multistage Comparison, The Confirmation Of The Sixth

28 December 2026 in Paris. The [protocol](protocol.md), the [authoring brief](authoring.md), the comparison code and the data generator preceded authorship: they are commit `25d1cec`. The candidate is the candidate of the sixth comparison, `238656f`, which the [first requests](requests.json) name; no later draft takes part. The frozen revision is `5e1d3db`: it adds the [inventory](sources.json) of 728 Python sources to `25d1cec`, with no change to the harness, the native route, the generator or the protocol. In the frozen revision every file of the native route and of `ontaix_engine` is the file of `238656f`; only the modules and tests of the studies differ, and the offline replay of the sixth study verifies on this branch. The registration adds only the files the brief names.

## Selection

Three independent authors, none of whom wrote for an earlier study, each received the common sections of the brief and the section of one business. No author received a previous question, candidate code, data or a result. Before writing, the three question authors were told, in general words and with no earlier wording, the kinds of calculation and of absent fact that earlier banks had taken: those the screens of the third to sixth studies found taken, and the kinds of the sixth bank. Each wrote five questions with one interpretation each, and the names of one absent fact. Each author wrote their own replacements. The reviewer judged clarity, the kind of each question and overlap of meaning, and never whether a system can answer a question. No question was replaced, kept or reworded because of what a system can answer. No configuration, the native one included, was run on any question before this registration, and no stored reply was consulted.

The question authors were given the same rule of precision as in the sixth study: every question that picks or compares groups states whether a group with no matching row takes part, and with what value. It applies to the wording that all five configurations receive. The candidate has a rule of its own that refuses a pick among groups when the question does not say which groups take part, so the rule of precision and the candidate's rule meet: a question written under the first gives the second what it asks for. A reader of the result should know it.

An independent screen compared the 15 questions with the 367 earlier questions of the history: the 352 of the sixth study's history and the 15 questions of the sixth bank. It judged two to be the same calculation as an earlier question up to a value, a status, a place or one filter. Their authors were told the kind of calculation that was taken, never an earlier wording. The original wordings and the reasons are retained here. Every [final question](questions.json) stays in the denominator.

- 63/1 “For each club, count how many different arenas it has used for Opened sessions and how many different arenas it has used for Coached sessions. How many clubs used strictly more different arenas for Opened sessions than for Coached sessions? A club with no Coached session counts zero arenas for Coached, and a club with no Opened session counts zero for Opened, so it can never qualify.” Same count, per entity, of the different places with one status against another, then of the entities where one exceeds the other, as earlier questions; only the statuses change.
- 64/2 “Looking only at calls at Puffin with status Overstayed or Moored, what is the longest run of consecutive calendar days on which at least one such call took place? A single day with such a call is a run of 1 day, several such calls on the same day count as one day, and the answer is 0 if there is no such call.” Same longest run of consecutive days with a qualifying row, a kind its author had been told was taken, as an earlier question; only one status filter changes.

The first screen called one question borderline, and the reviewer kept it: 63/4 asks for the start time of a session, and the nearest earlier question asks for a duration, a different fact.

A second screen compared the two replacements with the history. It judged 63/1 distinct and 64/2 borderline; the reviewer kept 64/2, which counts pairs of an entity and a day with two or more places, where the nearest earlier question counts entities and has a status filter: two respects. The screen noted that the question names the three marinas where its interpretation says any marina; this does not arise in a release, which holds only the listed marinas. No question repeats another inside the bank: it holds 15 distinct calculations and facts.

The reviewer observed, and recorded before any configuration ran, that this bank asks for constructs the earlier banks did not: a median, a most frequent value, a home place per entity.

## References

A first author wrote the [plain Python reference](../../../../packages/engine/trial/pipeline_eleven_python.py) and a second author, who never saw it, the [SQLite reference](../../../../packages/engine/trial/pipeline_eleven_sqlite.py), both from the final questions and their interpretations only. A third author wrote the [witness populations](../../../../packages/engine/trial/pipeline_eleven_witnesses.py) by hand, 36 sessions, 10 leases with 22 calls and 17 tunings, and computed the twelve witness answers by hand, without running a reference. All three began after the bank was final, and none saw the work of another.

The two references agree on all 96 primary integers and all 12 witness integers at their first run, with the rows in either order. No author revised a module. Every witness value is nonzero and equals the hand calculation.

| Business | Index | Witness Value | Hand Derivation |
|---|---|---|---|
| 63 | 0 | 12 | O at Aurora with cents >= 5000: rows 101,103,104,105,106,107,108,109 (102 at 4999, 111 Z and 110 Polar excluded); sorted -13,9,9,12,15,20,30,35; n=8, position 4 = 12 |
| 63 | 1 | 2 | H sums: Glacier 20=10000, 21=5000 (10000 >= 10000, dominated); Frost 20=8000, 21=8000, 22=1000 (tie, not); Aurora 20=9000, 22=6000-4000=2000, 23=-500 dropped (dominated); Boreal 20=7000, 21=3000-3000=0 dropped (one club, not); Polar outside; 2 arenas |
| 63 | 2 | 42 | non-N club-days with 2+ rows: club 20 2024-05-10 rows 201,202 8+6=14; club 21 2024-05-14 rows 214,215 2-1=1; club 22 2024-05-16 rows 222,223 11-2=9; club 30 2024-06-01 rows 301,302,303 5+6+7=18 (213 N and 232 Polar break their pairs); 14+1+9+18=42 |
| 63 | 3 | 40000 | club 20 home Glacier 10000, others 8000+9000+7000=24000; club 21 Glacier 5000+6000=11000 over Frost 8000+2000=10000 and Boreal 0, others 10000; club 22 home Aurora 2000, Frost 1000; club 30 home Glacier 2500, Boreal 2000; club 41 home Glacier 4000 over Aurora 6000-3000=3000, others 3000; club 40 tie Frost 3000 Boreal 3000 excluded; clubs 10 and 23 one arena 0; 24000+10000+1000+2000+3000=40000 |
| 64 | 0 | 6000 | M at Puffin or Gannet, not held, crew 3 to 8: call 1001 1000*3=3000, call 1011 note hold 500*8=4000, call 1022 note space HOLD -200*5=-1000 (1013 crew 2, 1021 crew 9, 1024 held, 1031 1043 Cormorant, 1032 Kittiwake excluded); 3000+4000-1000=6000 |
| 64 | 1 | 2 | Avonshire A=2 (leases 1,3) B=1 (lease 2) counted; Brackley A=1 (lease 5) B=1 (lease 6) not; Cresswell A=1 (lease 7) B=0 counted; Dunholme A=0 (lease 9 lacks Cormorant, Kittiwake outside) B=1 (lease 8) not; 2 counties |
| 64 | 2 | 3 | lease 1 2024-02-10 Puffin+Gannet; lease 5 2024-04-01 Gannet+Puffin+Cormorant counted once; lease 7 2024-05-02 Puffin+Cormorant (lease 3 2024-03-01 Gannet only, lease 9 2024-06-01 Gannet only, lease 4 2024-04-05 Cormorant with Kittiwake outside); 3 |
| 64 | 3 | 1550 | lease 1 held at Gannet, calls 1001 1000 + 1003 600 = 1600; lease 5 held at Gannet, calls 1022 -200 + 1023 250 = 50; lease 7 held at Gannet and Puffin, call 1043 -400; lease 9 held at Gannet (1054 Kittiwake outside), call 1053 300; lease 3 has no held call; 1600+50-400+300=1550 |
| 65 | 0 | 220 | T at Allegro or Vivace with fee >= 8000: rows 1 (220), 2 (220), 3 (230), 4 (230), 5 (-230); row 6 at 7999 and Rubato rows 7,8 excluded; 220 and 230 tie at 2 rows, smallest 220 |
| 65 | 1 | 4 | homes: piano 1 Allegro 1 Vivace 1 tie Allegro; piano 2 Allegro 2; piano 3 Allegro 1 Vivace 1 tie Allegro; piano 4 Allegro 1 (Rubato rows outside); piano 5 Largo 2; piano 6 Adagio 2 Presto 2 tie Adagio; piano 7 Adagio; Allegro 4, Adagio 2, Largo 1; max 4 |
| 65 | 2 | 2 | T or V in release: October to March rows 1,2,3,6,10,12,17 = 7; April to September rows 4,5,9,13,14 = 5 (rows 11,15,16 other status, rows 7,8 Rubato); 7-5=2 |
| 65 | 3 | 2 | T fees in release sorted -1500,6000,7000,7999,8000,9000,9500,10000,11000,12000; n=10 lower median 8000; piano 1 one above one at or below no; piano 2 9000 and 12000 both above yes; piano 3 one each no; piano 5 none above no; piano 6 none above no; piano 7 11000 above yes; 2 |

## Constant Vectors

No question gives the same value on all eight primary populations. Several are 0 on many of them: 63/0 on seven of the eight, and 63/1, 64/0 and 65/0 on four. On those populations a statement that returns 0 for another reason gives the right figure, but a calculation earns its point only with the exact integer on all eight, and every witness value is nonzero.

## Absent Facts

| Business | Absent Fact | Registered Names |
|---|---|---|
| 63 | Start time of a session | 33 |
| 64 | Length of a boat | 32 |
| 65 | Age of a piano | 41 |

The names are those the [authors listed](gaps.json), unchanged. A refusal is credited by the rule of the [fifth protocol](../pipeline-nine/protocol.md): every name it gives has a reading, the fact it names or the words of the question, among these names, by the exact matcher of the first study.
