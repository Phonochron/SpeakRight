# Phase 3.1 VAD calibration

## Baseline and input path

The [Phase 3 results](../../results/technical/phase_3/summary.json) remain the historical baseline. All 17 empty incremental outputs had zero decoder calls. Fifteen clips never crossed 0.008 RMS and two crossed for only one 50 ms block. Phase 3.1 uses the same pinned FLEURS shard. The test split is official, while separation from the checkpoint's training and tuning data remains unknown.

SoundFile delivers normalized float32 for replay. SoundDevice requests normalized mono float32 at the hardware rate. Both pass through `Session.feed` and `mono`. Only int16 is divided by 32768. The microphone is resampled to 16 kHz when needed, whereas FLEURS is already 16 kHz. Neither path applies automatic gain. Whisper receives the same normalized amplitude convention. The Phase 2.2 quiet capture recorded a processed median RMS of 0.0000087 and a maximum of 0.0000982. That single room and device measurement does not characterize other recording environments.

## Calibration and evaluation protocol

The 20 previously reserved rows are the only development set. The lowest measured adjacent-block speech RMS was 0.00113. Candidates are 0.008, 0.002 and 0.001. Onset stays at 80 ms. The pre-onset buffer, silence finalization and model settings stay in place. The pipeline measures peak, RMS percentiles, longest above-threshold run, inference calls, empty predictions, corpus WER and paced timings. It adds digital silence, seeded Gaussian noise controls at RMS 0.00015 and 0.0005, and a separate stress control at 0.0015. A quiet gain variant, added pause and 20 dB artificial background variant are diagnostic probes and do not enter aggregate development WER.

The selection rule requires empty output and no error on the silence and two lower-noise controls. Eligible settings are ranked by fewer empty dev transcripts, lower dev WER and finally higher threshold. The stress control is reported separately. The chosen threshold is written to `frozen.json` before running evaluation. Seed 6822002 selects 24 fresh row indices while excluding all 44 previously selected rows. All three conditions use the same fresh waveforms and references. Incremental replay is paced at 50 ms per block. First partial starts at replay start and ends when the engine emits text. Stop to final ends when the engine emits the final event. Batch inference does not produce those timings.

All 24 fresh audio hashes are unique and disjoint from the previous 44. In the paired comparison, the six sessions with a preview under both settings had median first partial of 2.701 s at 0.008 and 2.470 s at 0.001. Their median finalization time changed from 2.657 s to 2.940 s. Across all sessions, emitted preview events increased from 26 to 64. The old all-session median finalization is misleading because 18 sessions never reached inference.

At 0.001 the 0.0015 RMS Gaussian stress control triggered two inference calls and a 10-character output. Only digital silence and the two lower-level synthetic noise controls stayed empty. This is measured false activation under sustained synthetic noise. It limits where a fixed threshold is reliable.

## Reproduction

Use the local environment and pinned shard from [Phase 3](recognition_benchmark.md).

```powershell
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -u -m evaluation.calibrate_gate development
.venv\Scripts\python.exe -B -u -m evaluation.calibrate_gate evaluation
.venv\Scripts\python.exe -B -u -m evaluation.validate_microphone
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

## Measured results

Frozen threshold: **0.001 RMS** with **80 ms onset**.

### Development

| Setting | Clips | Detected | Empty | WER | S / D / I | Calls | Rejected frames | Overloads |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| 0.008 | 20 | 7 | 13 | 80.79% | 25 / 397 / 7 | 45 | 0 | 0 |
| 0.002 | 20 | 14 | 6 | 57.82% | 40 / 263 / 4 | 81 | 0 | 0 |
| 0.001 | 20 | 20 | 0 | 17.89% | 50 / 33 / 12 | 133 | 0 | 0 |

| Setting | First partial median s (n) | Stop to final median s (n) |
|---|---|---|
| 0.008 | 2.720 (6) | 0.000 (20) |
| 0.002 | 2.745 (13) | 0.000 (20) |
| 0.001 | 2.716 (20) | 1.458 (20) |

### Fresh evaluation

| Setting | Clips | Detected | Empty | WER | S / D / I | Calls | Rejected frames | Overloads |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| batch | 24 | 24 | 0 | 7.24% | 28 / 4 / 7 | 24 | 0 | 0 |
| 0.008 | 24 | 6 | 18 | 81.08% | 4 / 432 / 1 | 39 | 0 | 0 |
| 0.001 | 24 | 24 | 0 | 22.82% | 30 / 87 / 6 | 108 | 0 | 0 |

| Setting | First partial median s (n) | Stop to final median s (n) |
|---|---|---|
| batch | Unavailable | Unavailable |
| 0.008 | 2.701 (6) | 0.000 (24) |
| 0.001 | 2.543 (23) | 1.768 (24) |

### Development controls

| RMS threshold | Digital silence | Gaussian RMS 0.00015 | Gaussian RMS 0.0005 | Gaussian RMS 0.0015 stress |
|---|---|---|---|---|
| 0.008 | 0 calls, 0 chars | 0 calls, 0 chars | 0 calls, 0 chars | 0 calls, 0 chars |
| 0.002 | 0 calls, 0 chars | 0 calls, 0 chars | 0 calls, 0 chars | 0 calls, 0 chars |
| 0.001 | 0 calls, 0 chars | 0 calls, 0 chars | 0 calls, 0 chars | 2 calls, 10 chars |

The [calibration records](../../results/technical/phase_3_1/calibration_predictions.jsonl) include the per-clip distribution, inserted pause, quiet gain and controlled background variant. The [paired predictions](../../results/technical/phase_3_1/predictions.jsonl) include original references and word alignments. No earlier Phase 3 result was overwritten.

### Physical microphone trials

| Trial | Duration s | Previews | Distinct | First partial s | Stop to final s | Final chars | Rejected | Clean start |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| silence10 | 10.10 | 1 | 1 | 5.885 | 0.274 | 41 | 0 | True |
| silence30 | 30.08 | 2 | 2 | 17.114 | 0.278 | 15 | 0 | True |
| normal | 15.07 | 0 | 0 | - | 0.276 | 0 | 0 | True |
| quiet | 15.08 | 0 | 0 | - | 0.301 | 10 | 0 | True |
| pauses | 20.07 | 0 | 0 | - | 0.275 | 0 | 0 | True |
| tail | 22.08 | 0 | 0 | - | 1.358 | 10 | 0 | True |
| long | 36.07 | 0 | 0 | - | 1.182 | 3 | 0 | True |

[Physical microphone logs](../../results/technical/phase_3_1/physical/observations.json) contain counts and timings. Transcript content requires tester observation.


## Completion gate

All 32 automated tests passed with the candidate and again after restoring the production setting. See the [candidate test log](../../results/technical/phase_3_1/candidate_regression_tests.txt) and the [final regression log](../../results/technical/phase_3_1/regression_tests.txt). The new focused tests use simulated decoding. The FLEURS runs and physical trials used the actual local Whisper checkpoint.

**PARTIAL PASS.** The candidate detected 24/24 fresh clips and produced 0/24 empty transcripts. This meets the replay targets of at least 95% detection and at most 5% empty transcripts. The original setting processed only 6/24. Candidate WER was 22.82%, above the suggested 15% target, versus 81.08% at the original setting and 7.24% in batch. No rejected queue frames or overloads were recorded on the fresh set.

The tester confirmed following the physical instructions. Both physical silence trials produced text (41 and 15 characters). The normal-speech trial returned no text, and the quiet-speech trial yielded final text without a partial. The pause trial returned no text. The speech-then-silence and 36-second trials produced short final outputs without previews. These outcomes do not demonstrate reliable physical recognition, and the accuracy of the short outputs was not verified. Session starts cleared the text widgets. Exact acoustic causes could not be reconstructed from numeric UI evidence alone.

The production default was restored to 0.008 RMS with 80 ms onset. The frozen 0.001 candidate remains reproducible through the evaluation-only harness. No held-out results were used to retune it. Next, collect matched floor and speech-level diagnostics on the physical device, test a lightweight noise-floor estimate using development data and controls, and then reserve a fresh independent subset. Phase 4 was not started.
