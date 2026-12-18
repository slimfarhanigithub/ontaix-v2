# Trial T-003: Speakers

Question (trial T-003): does transcription with speaker separation tell apart the six speakers of the scripted workshop well enough, with a speaker error under 10%? The answer decides whether recordings (FR-CAP-05) are in version 1 or after (assumption A-012).

Every figure below was measured by the harness on 2026-12-17 and 2026-12-18 (UTC) and is read from the JSON records in `docs/trials/T-003-results/` (decision D-093). **Every recording in this trial is synthetic** (decision L-035): it was produced by neural text to speech from a script, not recorded from people, and every file made for the trial carries `synthetic` in its name.

## Answer

**FR-CAP-05 stays in version 1.** On the scripted workshop (session 1 of QA's speech script, six speakers, 75 turns, 1,382 words), fast transcription with speaker separation in France Central gives words to the wrong speaker at 0.00% to 0.36%, far under the 10% line, on clean and noisy audio, with either voice set, and it found exactly six speakers every time. By the rule fixed before the full run (WDER under 10% with `maxSpeakers` 6 on both the clean and the noisy variant), the trial passes.

This holds for synthetic voices that are clearly different from each other. The smoke run shows the other side: with two female voices close to each other the service merged them and the speaker error rose to about 13% (see Smoke Run). Separation depends on how different the voices are, and people in one room can be closer than these voices. That is the main limit of this answer.

## Setup

| Item | Value |
|---|---|
| Dates | Smoke run 2026-12-17 23:46 UTC; workshop runs 2026-12-18 00:13 UTC (accent voices) and 00:15 UTC (English voices) |
| Speech resource | `spch-ontaix-dev-frc` (Azure AI Speech, kind SpeechServices, SKU S0), France Central, custom subdomain `spch-ontaix-dev-frc-02a13`, resource group `rg-ontaix-dev-frc` |
| Authentication | Microsoft Entra ID through the signed-in Azure CLI (`AzureCliCredential`, scope `https://cognitiveservices.azure.com/.default`), bearer token on the custom subdomain; no key. The identity holds Cognitive Services Speech User and Cognitive Services User on the Speech resource; no data-plane role was missing |
| Transcription | Fast transcription, `POST /speechtotext/transcriptions:transcribe`, api-version `2024-11-15`, locale `en-GB`, `diarization: {enabled: true, maxSpeakers: N}`, profanity filter off. One request per recording, the WAV uploaded in the request |
| Synthesis | Neural text to speech on the same resource, `POST /tts/cognitiveservices/v1`, output `riff-16khz-16bit-mono-pcm`, one request per turn, default rate and pitch |
| Mixing | One 16 kHz 16-bit mono WAV, as one room microphone would give: turns in script order, separated by pauses drawn uniformly between 250 and 900 ms (seed 3). The script's own clock times are not used |
| Variants | `clean`: no overlap, no noise. `noisy`: one overlap and white Gaussian noise at 20 dB below the RMS of active speech |
| Speaker count given to the service | `maxSpeakers` 6, the number of participants a session records (FR-CAP-07), and 10, an upper bound when the count is not known |
| Harness | `apps/api/evals/speakers/`: `run.py` (the run), `reference_script.py` (the converter from the reference data's speech script), `azure_speech.py`, `mixing.py`, `scoring.py`, `speaker_script.py`; scorer, mixer and converter are tested by `apps/api/tests/test_eval_speakers.py` |

Fast transcription, not batch transcription, is measured. Batch transcription reads its audio from a URL, normally a blob storage container, and `rg-ontaix-dev-frc` holds no storage account (read with `az storage account list` on 2026-12-17); creating one is an infrastructure change for the platform role. Fast transcription is the synchronous upload path that `docs/09-how-it-works-and-components.md` names for the speech adapter, it offers the same speaker separation option, and it is what an upload of FR-CAP-05 would call. That batch transcription separates speakers as well is an assumption this trial does not test. Fast transcription has its own limits on file length and size, which must be checked against FR-CAP-05's 3 hours and 2 GB before the adapter is built.

### The Workshop Script And Its Voices

Source: `tests/reference-data/knowledge/speech-script.json` on branch `qa/workshop-script` (commit `4832298`), file `purchase-to-pay-workshop-1`: 75 utterances, 7,427 characters, side talk included. The script gives each speaker a voice profile (gender, age band, accent), not a voice name, and plans no overlap. The converter applies a voice map to the profiles; two maps were run, so that a weakness of one synthetic voice set does not decide the trial alone:

| Speaker | Role | Profile | Accent set | English set |
|---|---|---|---|---|
| NORA | Facilitator | female, 40-49, Irish English | `en-IE-EmilyNeural` | `en-IE-EmilyNeural` |
| TOMAS | Purchasing lead | male, 50-59, Czech-accented English | `cs-CZ-AntoninNeural` | `en-GB-RyanNeural` |
| INES | Logistics planner | female, 30-39, Portuguese-accented English | `pt-PT-RaquelNeural` | `en-GB-SoniaNeural` |
| MAREK | Quality engineer | male, 20-29, Polish-accented English | `pl-PL-MarekNeural` | `en-GB-ElliotNeural` |
| CLAIRE | Accounts payable lead | female, 50-59, French-accented English | `fr-FR-DeniseNeural` | `en-US-NancyNeural` |
| HENRIK | Controller | male, 30-39, Dutch-accented English | `nl-NL-MaartenNeural` | `en-IE-ConnorNeural` |

- **Accent set** (`evals/speakers/scripts/workshop-voices-accent.json`): gender and accent as the profile gives them. No English voice has these accents, so each is the native voice of the accent's language reading the English text. The result is strongly accented, often garbled English ("purchase order" came back as "Pushas order", "goods receipt" as "goat's receipt"). That is a synthetic artefact, stronger than what a fluent speaker with that accent would sound like.
- **English set** (`evals/speakers/scripts/workshop-voices-english.json`): gender as the profile gives it, English voices, the Irish accent kept for Nora; the other accents are not reproduced.
- Age bands are not reproduced by either set: no voice is chosen by age, and rate and pitch are left at their defaults.
- The overlap: the script plans none, so one is injected (`--inject-overlap 44:800`): turn 44, Tomas's side-talk answer "Only the second half. The referee was terrible.", starts 800 ms before Marek's question ends. It applies to the noisy variant only.

## Measures

The speaker error of the trial's question is measured as the **word diarization error rate (WDER)**: of the reference words the recogniser found (correct or substituted in the word alignment), the share given to the wrong speaker, after the one-to-one mapping of detected speakers to script speakers that maximises agreement; a detected speaker left without a match counts as wrong on every word. WDER is chosen because it is what the product depends on: every sentence of a transcript keeps the speaker it is attributed to, and that speaker is part of the evidence of every statement drawn from it (FR-CAP-08, FR-KNW-03). It is not distorted by where a synthetic clip's silence starts and ends, and it is not counted twice with recognition errors, which word error rate reports on its own.

Reported beside it:

- **Turn accuracy**: the share of script turns whose words mostly go to the right speaker. A turn of which no word was recognised counts as not right.
- **Per speaker**: each script speaker's WDER, turns right, and the speaker most of its words were given to, so a merge of two speakers is visible.
- **Diarization error rate (DER)**, the standard measure, NIST style on 10 ms frames: (missed speech + false alarm + speaker confusion) / reference speech time, with no collar and with the usual 0.25 s collar around each reference boundary. The reference speech of each turn is where its synthetic clip is above about 1% of full scale, merged across pauses under 0.3 s; the hypothesis is the time of each recognised word. Because the reference spans come from an energy threshold, not from people marking speech, DER carries false alarm and missed time that is only boundary disagreement; WDER does not.
- **Word error rate (WER)**, from the same alignment. Both sides are normalised the same way: lower case, digits spelt out, punctuation dropped. The alignment anchors on the longest common runs of words and computes an exact edit distance between anchors, so the edit count is equal to or above the true minimum.

## Runs

From `apps/api`, the script converted once per voice set, then run:

```bash
uv run python -m evals.speakers.reference_script --source <speech-script.json> \
  --file purchase-to-pay-workshop-1 --voices evals/speakers/scripts/workshop-voices-accent.json \
  --out <work>/workshop-1-synthetic-accent.json
uv run python -m evals.speakers.run --script <work>/workshop-1-synthetic-accent.json \
  --endpoint https://spch-ontaix-dev-frc-02a13.cognitiveservices.azure.com --budget-eur 5 \
  --max-speakers 6,10 --inject-overlap 44:800 \
  --out ../../docs/trials/T-003-results/workshop-1-synthetic-accent.json
```

The English set is the same with `english` in place of `accent`.

### Workshop, Session 1

Records: `docs/trials/T-003-results/workshop-1-synthetic-accent.json` and `workshop-1-synthetic-english.json`, each with its `.md` table. Audio: accent set 591.0 s clean, 589.8 s noisy, 382.2 s of reference speech; English set 574.9 s clean, 573.7 s noisy, 389.4 s of reference speech.

| Voice set | Variant | Max speakers | Detected | WDER | Turn accuracy | WER | DER | DER, 0.25 s collar |
|---|---|---|---|---|---|---|---|---|
| accent | clean | 6 | 6 | 0.00% (0/1331) | 100.00% (75/75) | 10.35% | 10.52% | 3.39% |
| accent | clean | 10 | 6 | 0.00% (0/1331) | 100.00% (75/75) | 10.35% | 10.52% | 3.39% |
| accent | noisy | 6 | 6 | 0.08% (1/1320) | 97.33% (73/75) | 10.85% | 10.11% | 4.83% |
| accent | noisy | 10 | 6 | 0.08% (1/1320) | 97.33% (73/75) | 10.85% | 10.11% | 4.83% |
| English | clean | 6 | 6 | 0.07% (1/1381) | 98.67% (74/75) | 0.72% | 7.75% | 1.29% |
| English | clean | 10 | 6 | 0.07% (1/1381) | 98.67% (74/75) | 0.72% | 7.75% | 1.29% |
| English | noisy | 6 | 6 | 0.36% (5/1382) | 98.67% (74/75) | 0.87% | 7.61% | 2.50% |
| English | noisy | 10 | 6 | 0.36% (5/1382) | 98.67% (74/75) | 0.87% | 7.61% | 2.50% |

Per speaker, `maxSpeakers` 6 (the runs with 10 gave identical answers): WDER (wrong / words found), turns right. Every speaker's words went mostly to itself in every run.

| Speaker | Accent, clean | Accent, noisy | English, clean | English, noisy |
|---|---|---|---|---|
| NORA | 0.00% (0/222), 25/25 | 0.00% (0/222), 25/25 | 0.00% (0/221), 25/25 | 2.25% (5/222), 24/25 |
| TOMAS | 0.00% (0/482), 21/21 | 0.00% (0/482), 21/21 | 0.00% (0/482), 21/21 | 0.00% (0/482), 21/21 |
| INES | 0.00% (0/162), 7/7 | 0.00% (0/151), 6/7 | 0.59% (1/170), 6/7 | 0.00% (0/170), 7/7 |
| MAREK | 0.00% (0/97), 5/5 | 0.00% (0/92), 5/5 | 0.00% (0/97), 5/5 | 0.00% (0/97), 5/5 |
| CLAIRE | 0.00% (0/221), 10/10 | 0.00% (0/226), 9/10 | 0.00% (0/264), 10/10 | 0.00% (0/264), 10/10 |
| HENRIK | 0.00% (0/147), 7/7 | 0.68% (1/147), 7/7 | 0.00% (0/147), 7/7 | 0.00% (0/147), 7/7 |

What the records show:

- Six speakers were found in every run, and the mapping was the same in all eight. Giving 6 or 10 as the maximum made no difference.
- The two turns not right in the accent set's noisy run (one of Ines, one of Claire) are turns of which no word was recognised (deletions rose from 51 to 62 with noise); no turn went to the wrong speaker.
- Speaker confusion is at most 1.34 s of 389 s; DER is mostly false alarm and missed time at the edges of the energy-threshold reference spans, which the 0.25 s collar removes for the most part.
- The accent set's WER of about 10% is recognition of garbled synthetic English (see the voices); its speaker separation is no worse than the English set's.

### Smoke Run: `smoke-six`

Script `apps/api/evals/speakers/scripts/smoke-six.json`, written for this harness before QA's script existed: an order-to-cash workshop, six speakers, 40 turns, 589 words, one 900 ms overlap (turn 22), several one-word turns. Voices: S1 `en-GB-RyanNeural`, S2 `en-GB-SoniaNeural`, S3 `en-US-GuyNeural`, S4 `en-US-AriaNeural`, S5 `en-GB-ThomasNeural`, S6 `en-GB-LibbyNeural`. Record: `docs/trials/T-003-results/smoke-six.json`. Audio: 262.0 s clean, 260.5 s noisy; 164.9 s of reference speech. A smoke run only; it does not decide the trial.

| Variant | Max speakers | Detected | WDER | Turn accuracy | WER | DER | DER, 0.25 s collar |
|---|---|---|---|---|---|---|---|
| clean | 6 | 5 | 12.90% (76/589) | 87.50% (35/40) | 0.00% | 22.29% | 14.72% |
| clean | 10 | 7 | 13.75% (81/589) | 85.00% (34/40) | 0.00% | 23.00% | 14.86% |
| noisy | 6 | 5 | 13.07% (77/589) | 87.50% (35/40) | 0.00% | 21.46% | 15.58% |
| noisy | 10 | 7 | 13.58% (80/589) | 87.50% (35/40) | 0.00% | 21.81% | 15.65% |

In all four runs every turn of S4 (`en-US-AriaNeural`, American female) went to the same detected speaker as S6 (`en-GB-LibbyNeural`, British female), which is almost all of the error (about 21 s of DER confusion). The British male pair and the British female pair were kept apart. Per-speaker figures were added to the harness after this run; the merge is read from the transcript's phrases in the record.

## Decision For FR-CAP-05

The rule, fixed before the full run: FR-CAP-05 stays in version 1 when the WDER of the full workshop is under 10% with `maxSpeakers` 6 on both the clean and the noisy variant; otherwise recordings move after version 1 and transcripts with speaker labels (FR-CAP-06) remain, as A-012 says.

Result: WDER 0.00% clean and 0.08% noisy (accent set), 0.07% clean and 0.36% noisy (English set). **Pass: FR-CAP-05 stays in version 1; A-012 holds for speaker separation.** What follows from the limits:

- A builder maps each detected speaker to a person (FR-CAP-07), and the product must let a builder correct the speaker of a sentence: the smoke run shows that two similar voices can be merged into one.
- The session's participant count should be sent as the maximum number of speakers when it is known: it cost nothing here, and in the smoke run 10 gave two extra small speakers.

## Limits

- **Synthetic recording.** Every voice is a neural text-to-speech voice. Synthetic voices are steadier than people (constant pitch, pace and loudness within a voice, no hesitation), and the voices of this workshop are very different from each other (three men and three women, five accents or languages). Two close voices were merged in the smoke run. A recording of real people, with similar voices, would test this better; none exists for the trial.
- The accent set's voices speak garbled English and the English set's voices drop most accents; neither is what people with these accents sound like. Age bands are not reproduced.
- The noise is white Gaussian noise at 20 dB SNR, mixed digitally. There is no room reverberation, no distance from a microphone, no keyboard or door, no level difference between speakers.
- One overlap of 800 ms in the workshop, injected because the script plans none. Real workshops have more and longer cross-talk.
- One seed for the pauses, one run per setting; run-to-run variation of the service is not measured.
- Fast transcription is measured, not batch transcription (see Setup).
- Session 2 of the script (9 utterances, four speakers) was not run: it is the later transcript of the knowledge tests, not the six-speaker workshop.
- DER uses reference speech spans found by an energy threshold (see Measures).

## Spend

Estimated from the Azure Retail Prices API, France Central, EUR, read 2026-12-17: S1 Neural Text To Speech Characters 13.673 per million; Fast Transcription Speech To Text 0.3282 per hour, plus S1 Speech to Text Enhanced Feature Audio 0.2735 per hour counted in case speaker separation is billed as an enhanced feature. The budget was EUR 20.

| Run | Synthesis | Transcription | Total |
|---|---|---|---|
| Smoke run, 3,212 characters, 17.4 minutes transcribed | EUR 0.04 | EUR 0.17 | EUR 0.22 |
| Voice probe, six accent voices, one sentence each, 0.6 minutes transcribed (record not kept) | EUR 0.01 | EUR 0.01 | EUR 0.02 |
| Workshop, accent set, 7,427 characters, 39.4 minutes transcribed | EUR 0.10 | EUR 0.39 | EUR 0.50 |
| Workshop, English set, 7,427 characters, 38.3 minutes transcribed | EUR 0.09 | EUR 0.38 | EUR 0.47 |
| **Total** | | | **EUR 1.21** |

These are estimates from list prices; the subscription's cost view lags by a day.
