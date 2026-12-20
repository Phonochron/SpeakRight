# Phase 3.2 recognition stabilization

## Model and integration

The prior paired experiment found 18 empty RMS replay outputs and 81.08% WER. Lowering RMS to 0.001 recovered all 24 outputs in replay but failed physical validation. Both silence trials produced text and the normal speech trial produced none. The application restored the original RMS 0.008 gate.

[Silero VAD v6.3](https://github.com/snakers4/silero-vad/releases/tag/v6.3) is the official TorchScript model. Its [MIT license](https://github.com/snakers4/silero-vad/blob/v6.3/LICENSE) is stored beside the model. SHA-256 is `07b3e9d41c520f59db3ca3f38fb944eb87e641bc3108ba14254f062b3fd9b24a`. Local inference used Python 3.12.16 and PyTorch 2.9.1+cpu. TorchScript uses the installed PyTorch runtime and requires no new Python package. The original Whisper checkpoint and decode options are unchanged.

Silero receives normalized mono 16 kHz audio in 512-sample frames. State belongs to the recording session. Only a bounded remainder crosses capture blocks, and final padding goes to the detector only. Confirmed speech passes through the existing worker and Whisper. A rolling buffer preserves roughly 256 ms of audio before onset confirmation. The 80 ms onset requirement rounds to the detector frame granularity, and the existing 800 ms quiet ending and 12 s window limits still apply. Queues, session cleanup, transcript events and the desktop layout remain intact. The optional gate is evaluated separately from the production RMS default until the acceptance decision.

The initial screen detected 20 of 20 reserved clips at gain 1 using three consecutive positive frames. It processed 7,113 frames in 4.219 s of measured detector time, about 0.593 ms per 32 ms frame, including the initial forward call. Gain 4 also detected 20 clips. The tested configuration therefore uses the simpler unamplified signal, probability 0.5 and unchanged onset. A digital silence and seeded Gaussian non-speech control must make zero Whisper calls before promotion to independent evaluation.

## Validation protocol

The development pipeline compares old RMS and Silero on the same 20 previously reserved FLEURS clips. Diagnostic probes add a quiet gain variant, 10 dB SNR Gaussian background, synthetic silence and noise, and a one-second pause between two authentic utterances. These probes are reported separately from development corpus WER. The selected settings are frozen before decoding fresh audio. Seed 6822003 selects 24 clips with row and audio hash exclusions covering both earlier evaluation sets and the reserved development set. The official FLEURS test split does not establish training separation for the original checkpoint.

Incremental audio is replayed at original pace. First partial latency starts at replay start and ends at engine event delivery. Physical timings end at GUI display. Empty predictions remain in corpus WER. Processing time includes detector time separately from Whisper calls. Neither replay timing nor word error rates imply microphone accuracy.

## Reproduction

Use the pinned FLEURS shard and dependencies documented in [Phase 3](recognition_benchmark.md). The TorchScript artifact ships in `model/silero`.

```powershell
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -u -m evaluation.benchmark_silero
.venv\Scripts\python.exe -B -u -m evaluation.validate_microphone --silero
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

## Measured results

### Development

| Condition | Clips | Reached Whisper | Empty | WER | S / D / I | Whisper calls | Median first partial s (n) | Median finalization s | Rejected | Overloads |
|---|---:|---:|---:|---:|---|---:|---|---:|---:|---:|
| rms | 20 | 7 | 13 | 80.79% | 25 / 397 / 7 | 45 | 2.67 (6) | 0.00 | 0 | 0 |
| silero | 20 | 20 | 0 | 11.86% | 37 / 16 / 10 | 138 | 2.56 (20) | 2.59 | 0 | 0 |

Silero inference overhead was 0.692 ms per frame on average in this stage.

| Probe | RMS Whisper calls / chars | Silero Whisper calls / chars |
|---|---|---|
| silence | 0 / 0 | 0 / 0 |
| noise | 0 / 0 | 0 / 0 |
| quiet | 0 / 0 | 5 / 116 |
| noisy | 1 / 19 | 5 / 108 |
| pause | 3 / 63 | 14 / 355 |

### Evaluation

| Condition | Clips | Reached Whisper | Empty | WER | S / D / I | Whisper calls | Median first partial s (n) | Median finalization s | Rejected | Overloads |
|---|---:|---:|---:|---:|---|---:|---|---:|---:|---:|
| batch | 24 | 24 | 0 | 9.63% | 37 / 6 / 7 | 24 | — | — | 0 | 0 |
| rms | 24 | 12 | 12 | 61.46% | 24 / 291 / 4 | 86 | 1.95 (11) | 0.00 | 0 | 0 |
| silero | 24 | 24 | 0 | 10.60% | 38 / 6 / 11 | 157 | 2.63 (24) | 2.26 | 0 | 0 |

Silero inference overhead was 0.713 ms per frame on average in this stage.

## Incremental error analysis

The three fresh conditions used the same 519 reference words. Silero reduced deletions from 291 to 6 versus the original RMS gate. Batch also had six deletions. Silero added one substitution and four insertions at corpus level relative to batch. On the 11 clips for which both live algorithms emitted previews, median first-partial time was 1.95 s with RMS and 2.72 s with Silero. The difference includes gating, buffering and Whisper scheduling. It is not equivalent to the measured 0.713 ms detector frame cost.

The 24 paired references match. The decoder configuration is identical. The following cases are largest in added word errors, added deletions and added insertions. Shared reference/prediction strings and per-word alignments are in the JSONL.

**Additional errors, row 321**

- Reference: Muhammad was deeply interested in matters beyond this mundane life. He used to frequent a cave that became known as “Hira‘” on the Mountain of “Noor” (light) for contemplation.
- Batch: Muhammad was deeply interested in matters beyond his mundane life. He used to frequent a cave that became known as Hira on the mountain of Nor, light, for contemplation.
- Silero incremental: Muhammad was deeply interested in matters beyond his mundane life. He used to frequent a cave that became known as Hira on the mountain of Nor, light, for a constant place. nation.
- Batch S/D/I 2/0/0. Incremental 3/0/3.

**Additional deletions, row 38**

- Reference: This is an important way to distinguish between some verbs and objects.
- Batch: This is an important way to distinguish between some verbs and objects.
- Silero incremental: This is an important way to distinguish between some verbs and objects.
- Batch S/D/I 0/0/0. Incremental 0/0/0.

**Additional insertions, row 321**

- Reference: Muhammad was deeply interested in matters beyond this mundane life. He used to frequent a cave that became known as “Hira‘” on the Mountain of “Noor” (light) for contemplation.
- Batch: Muhammad was deeply interested in matters beyond his mundane life. He used to frequent a cave that became known as Hira on the mountain of Nor, light, for contemplation.
- Silero incremental: Muhammad was deeply interested in matters beyond his mundane life. He used to frequent a cave that became known as Hira on the mountain of Nor, light, for a constant place. nation.
- Batch S/D/I 2/0/0. Incremental 3/0/3.

The word alignments establish differences in the emitted text. They do not by themselves establish a truncated acoustic boundary, an overlap bug or a premature commitment. The current engine uses disjoint committed windows and replaces its provisional text. No decoding or segmentation retuning was performed on these evaluation clips.

## Physical microphone

| Trial | Duration s | Partial count | Distinct previews | Final chars | First partial s | Finalization s | Rejected | Clean start |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| silence10 | 10.12 | 0 | 0 | 0 | — | 0.28 | 0 | True |
| silence30 | 30.02 | 1 | 1 | 16 | 8.53 | 0.24 | 0 | True |
| normal | 15.02 | 0 | 0 | 0 | — | 0.28 | 0 | True |
| quiet | 15.02 | 0 | 0 | 0 | — | 0.30 | 0 | True |
| pauses | 20.14 | 0 | 0 | 0 | — | 0.28 | 0 | True |
| tail | 22.12 | 4 | 4 | 83 | 4.63 | 0.28 | 0 | True |
| long | 36.14 | 9 | 9 | 230 | 6.43 | 0.27 | 0 | True |


### Targeted boundary trace

A separate paced rerun of evaluation row 321 reproduced the original incremental prediction. The engine committed a 12.000 s segment ending in "for a constant place." and then a disjoint 1.216 s segment decoded as "nation." The batch decoder retained the correct concluding phrase. This demonstrates where the fragmented output entered the transcript. Without word-aligned audio timestamps, the trace cannot establish the exact acoustic split within the word. No post-evaluation tuning was applied. See the [event and window trace](../../results/technical/phase_3_2/incremental_trace_321.json).

## Completion decision

**PARTIAL PASS.** On 24 unseen clips, Silero detected 24/24, yielded zero empty transcripts and reached 10.60% WER. This meets both replay WER targets. No queue frames were rejected. All 35 automated tests passed, including the fixed-frame, pre-roll, noise rejection and continuous window boundary tests.

The seven physical stages were captured with the Windows default Realtek input. The 10-second quiet stage stayed empty. The 30-second quiet stage yielded 16 characters. The normal, quiet and natural-pause stages returned empty text, while the speech-then-quiet and long stages emitted visible updates and final text. These sessions all started with clean transcript widgets. The tester requested a retry rather than confirming the original stage timing. A dedicated manual voice check was opened and brought to the foreground. Its result remains pending until the tester completes the session. No separate controlled physical noise source was used.

RMS remains the production gate pending reproducible physical speech and silence results. The measured next step is to confirm the correct input and compare recorded level and VAD decisions during a supervised short speech/quiet trial, before considering any changes to the frozen detector. No Phase 4 work was started.

## Closure diagnostics

The previous manual retry produced no saved metrics. The closure opens the same Tk desktop with a diagnostic source and waits for the tester to start each trial. Only audio statistics, probability scores, decision flags, sample counts and timings are written. The model receives audio in memory. No waveforms or transcript strings are persisted by the harness.

The diagnostic route calls the existing SoundDevice microphone source and reports the selected device, hardware rate, mono float32 stream, the number of samples accepted by the queue and the sizes and levels of frames delivered after resampling. It records the number, peak and RMS of the samples presented to Whisper without persisting those samples. Every session constructs and resets a separate Silero model instance. The only model wrapper change exposes the score before the existing probability comparison.

A single public FLEURS clip was tested both at native 16 kHz and via simulated 44.1 kHz mono float32 capture blocks with the same downsampling routine. The 168,960 output samples had matching decisions on 330/330 frames. The RMS was approximately 0.00372335 in both paths, and the maximum probability delta was 0.003157. Two independent Silero instances gave exactly matching probabilities for the identical native waveform. This checks float scaling and frame preparation for the exercised signal. It does not measure the Windows device's analog gain or explain the earlier inconsistent live outcomes. See [path comparison](../../results/technical/phase_3_2/closure/path_comparison.json).

Reproduction from the repository root:

```powershell
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -u -m evaluation.microphone_closure
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

### Recorded live sessions

| Trial | Capture s | First preview s | Live partials | Final chars | Peak | Median RMS | Max Silero p | Rejected samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| voice_check | 15.04 | 8.11 | 4 | 84 | 0.334201 | 0.000673 | 0.9998 | 0 |
| silence10 | 10.04 | Unavailable | 0 | 0 | 0.000036 | 0.000009 | 0.0263 | 0 |
| silence30 | 30.00 | Unavailable | 0 | 0 | 0.004110 | 0.000041 | 0.1573 | 0 |

See [frame and window statistics](../../results/technical/phase_3_2/closure/trials.jsonl) and [session summary](../../results/technical/phase_3_2/closure/summary.json).

**Closure decision: PARTIAL PASS.** The selected Realtek microphone supplied mono float32 samples at 44.1 kHz. In all three completed trials the processed sample total matched the expected 16 kHz total within one sample. Frame assembly was 512 samples except for the final remainder. The normal voice check reached probability 0.9998 and produced four live partial events, a final transcript of 84 characters and six Whisper calls. Both silence trials produced zero accepted VAD frames, zero Whisper calls and empty transcripts. The starts were clean in all completed trials. No rejected samples or overloads were recorded.

The session stopped at the user-controlled quiet-speech stage. The new trials for quiet speech, pauses, long speech and repeated silence and normal speech did not complete. The earlier physical results therefore remain relevant, and the cause of their inconsistency was not established. The production application and demonstration retain RMS 0.008 with 80 ms onset. Silero 0.5 with gain 1 remains the diagnostic configuration. The user-controlled window was left ready at stage 4. The current [regression log](../../results/technical/phase_3_2/closure_regression_tests.txt) records 35 passing tests. Phase 3.3 and Phase 4 were not started.
