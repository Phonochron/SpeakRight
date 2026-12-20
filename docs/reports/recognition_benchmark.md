# Phase 3 technical evaluation

## Dataset and protocol

The source is [Google FLEURS](https://huggingface.co/datasets/google/fleurs), licensed CC BY 4.0. Only the English (United States) test shard was downloaded. The dataset viewer rejected a row request because the scan exceeded its 300 MB limit. The single official shard is 401,722,686 bytes and is pinned to revision `d5f215a493cfee7cb1c6cf53fca907904cd02f61`. Original human audio is decoded locally as mono 16 kHz float32 from the embedded audio bytes, and the supplied raw transcription is the reference.

The downloaded shard SHA-256 is `6428a4d04d3aac29e16b45e039bb1470a8bd7aa334cf92f7984c9c520d1f234d`. Seed 6822001 permutes its 647 test rows. The first 24 were fixed for evaluation before inference. The next 20 are reserved and were not scored or used for tuning. The smaller sample limits CPU evaluation time and uncertainty remains substantial. The manifest identifies rows and audio hashes. The model package reports fine-tuning on FLEURS en_us but provides no independent record sufficient to establish training separation for these clips. Developer-reported 8.763%, 10.448%, and 10.149% WER used different sample selections or precision and were not reproduced by this protocol.

Text normalization lowercases, replaces non-ASCII-alphanumeric punctuation and symbols with spaces, and collapses whitespace. JiWER 4.0.0 aligns normalized words. Corpus WER divides summed substitutions, deletions and insertions by summed reference words. Original references, predictions and alignments are preserved. Empty outputs count as deletions. Batch exceptions are recorded and scored as empty. Incremental failures retain the committed text and error status. Invalid dataset inputs abort rather than selectively skipping examples.

E0 runs the original local CPU FP32 decoder on clean audio. E1 adds seeded white Gaussian noise at 20 and 10 dB SNR to the same samples. If needed, a common gain rescales the mixture to avoid clipping without changing the SNR. E2 compares E0 with paced 50 ms blocks passed through the actual incremental engine using the Phase 2.2 configuration. E3 measures responsiveness of that replay and separately summarizes the recorded Phase 2.2 physical GUI sessions. Replay timing ends at engine event emission. Physical timing ends at GUI widget updates. Both first-partial metrics start at session start, and both may include initial silence. Neither includes model load. Inference duration includes feature extraction and decode. RTF is summed inference time divided by summed audio time. Incremental RTF counts repeated inference on partial windows.

## Reproduction

```powershell
uv pip install -r evaluation/requirements.txt
curl.exe --fail --location 'https://huggingface.co/datasets/google/fleurs/resolve/d5f215a493cfee7cb1c6cf53fca907904cd02f61/en_us/test/0000.parquet' --output '.venv/fleurs-en_us-test.parquet'
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -u -m evaluation.benchmark_recognition
.venv\Scripts\python.exe -B -m evaluation.summarize_recognition_results
.venv\Scripts\python.exe -B -m evaluation.diagnose_energy_gate
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

The normal app dependencies are separate from the two evaluation-only packages. The application, UI, checkpoint, decoding and voice gate were not modified. No experimental condition was used to tune parameters.

## Results

**PASS for the Phase 3 technical gate.** All 24 selected clips ran in each of four conditions. The report covers the official form’s baseline, experimental conditions, WER, responsiveness and error analysis requirements in sections 12–14. It does not establish completion of participant evaluation or final submission.

| Condition | Clips | Words | S | D | I | WER | Median inference s | RTF | Failures | Empty |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 24 | 553 | 33 | 5 | 6 | 7.96% | 2.367 | 0.252 | 0 | 0 |
| noise20 | 24 | 553 | 38 | 6 | 10 | 9.76% | 2.347 | 0.244 | 0 | 0 |
| noise10 | 24 | 553 | 72 | 14 | 22 | 19.53% | 2.360 | 0.252 | 0 | 0 |
| incremental | 24 | 553 | 15 | 403 | 3 | 76.13% | 0.000 | 0.340 | 0 | 17 |

Achieved SNR differed from target by at most 0.000002 dB. Peak protection scaled 0 noisy mixtures.
The 10 dB condition changed WER by +11.57 percentage points relative to clean. Incremental recognition changed it by +68.17 points on the same clips.

## Responsiveness

Each timing cell gives median, range and number of observations. Interval counts pool repeated updates within sessions.

| Source | Sessions | First partial s | Preview interval s | Stop to final s | Rejected frames | Overloads |
|---|---:|---|---|---|---:|---:|
| paced_replay | 24 | 2.38 (1.89–2.72, n=6) | 1.62 (1.08–4.03, n=31) | 0.00 (0.00–4.28, n=24) | 0 | 0 |
| physical_phase_2_2 | 6 | 4.98 (4.03–11.29, n=3) | 1.96 (1.20–4.09, n=16) | 0.84 (0.27–2.64, n=6) | 0 | 0 |

Physical data are existing Phase 2.2 sessions and include quiet trials. Their durations and speech differ from FLEURS. Missing first-partial measurements were omitted from latency statistics and retained in session counts.

## Evidence and limitations

- [Manifest](../../results/technical/phase_3/dataset_manifest.csv), [predictions and alignments](../../results/technical/phase_3/predictions.jsonl), [environment](../../results/technical/phase_3/environment.json), and [WER summary](../../results/technical/phase_3/summary.json).
- [Observed error examples](../../results/technical/phase_3/error_analysis.md), [per-session latency](../../results/technical/phase_3/latency.csv), [responsiveness summary](../../results/technical/phase_3/responsiveness.json), and [plots](../../results/technical/phase_3/metrics.png).
- [Regression log](../../results/technical/phase_3/tests.txt) shows 29 passing tests, including known substitutions, deletions, insertions, normalization and empty predictions.
- Controlled white noise cannot represent all real rooms. The fixed sample is small, and no speaker-level inference or claim of training separation follows from it. Repeating the experiment on more clips or collecting separately referenced target-user speech would improve coverage.
- Phase 4 is a separate gate. No participant study began during this evaluation.

## Incremental gate diagnosis

All 17 empty incremental predictions had zero inference calls. Of those 17 clips, 15 never crossed the 0.008 RMS threshold in any 50 ms block and two crossed it for only a single consecutive block. The latter could not satisfy the 80 ms onset rule. The physical tests used different audio levels and do not invalidate this replay result. Thirteen of the 20 reserved clips also stayed below the current threshold in this signal-only diagnostic. No reserved clip was decoded. See [gate diagnostics](../../results/technical/phase_3/gate_diagnostics.json).

The 76.13% incremental WER includes every empty transcript. The near-zero median Stop-to-final and zero median inference time are dominated by silence-gated clips. Across the seven clips with inference, report the separate timing summary below. A follow-up can test input calibration on reserved development recordings together with silence controls, then confirm a chosen setting on a fresh held-out set. Applying an evaluated setting to these same 24 clips would only provide exploratory evidence.

For the seven incremental clips that reached inference, median summed inference time was 14.267 s and median Stop-to-final was 1.558 s.
