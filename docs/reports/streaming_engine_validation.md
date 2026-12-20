# Phase 1 — Real-time speech recognition engine

This report uses the source filenames from Phase 1. The current audio and streaming modules are [audio_processing.py](../../app/audio_processing.py) and [streaming_engine.py](../../app/streaming_engine.py).

**PARTIAL PASS.** Local Whisper and timed replay passed. Physical microphone verification is BLOCKED. The requester selected replay only because a human tester was unavailable. No microphone was opened. No existing application was found in this checkout. University students practising English remain a proposed audience.

## Implementation and use

- app/audio.py converts normalized floats or PCM16 mono/stereo to mono float32, rejects invalid values and uses stateful soxr conversion when the source rate differs from 16 kHz. Flush the filter at Stop. Clamp resampling overshoot.
- app/streaming.py provides microphone(emit, device=None) for SoundDevice and Session(emit, rate=...).start() for replay. Use one active session per controller. The default decoder imports the original inference module once per process. No UI, external ASR, model edits or decoding changes. The checkpoint SHA-256 still matches the Phase 0 report.
- A single producer submits blocks of at most 50 ms. A nonwaiting queue holds 200 blocks by default (about 10 seconds at full block size). The callback copies audio without decoding. A single worker preprocesses and decodes in order, skipping obsolete partial requests during backlog. Overflow stops capture and marks the result incomplete. The rejected counter measures refused queue frames only. Device loss may have unknown duration.
- The worker checks RMS over chunks up to 50 ms. Defaults are 0.008 threshold and 0.8 seconds of quiet. Silence or a 12-second hard cap closes a segment. Partial snapshots target one second of additional audio. These are provisional settings. Configurable windows cannot exceed 30 seconds. No overlapping audio between committed segments.
- Supply a fast, nonthrowing event handler on the worker thread. Replace the preview for each segment on partial, append commit once and clear its preview. Replace the entire view on final. On error show incomplete status. Never append a final to the commits. Each recording has its own handler and state. Call stop() from the controller and wait for it to return before starting another recording. It drains accepted audio, closes the stream and joins the worker. Stop can block during generation. Transcript history grows with text length.
- Other changes include requirements.txt, tests/test_audio.py, tests/test_streaming.py, evaluation/benchmark_streaming.py, plan.md, tasks.md, docs/ai_usage_log.md, this report and results/technical artifacts. Spec and constitution remain applicable.

## Reproduction and observations

Use the Phase 0 environment and synthetic WAV (see project_baseline_audit.md for regeneration). Run from the project root in PowerShell.

```powershell
uv pip install sounddevice soxr
uv --no-cache pip check
.venv\Scripts\python.exe -m sounddevice
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -m evaluation.benchmark_streaming
Get-FileHash model/model.safetensors
```

The first uncached dependency download failed with Windows 10061 in sandbox. Authorized installation succeeded. requirements.txt pins SoundDevice 0.5.6 and soxr 1.2.0. Dependency check found 30 compatible packages. Device enumeration showed a Realtek microphone array. Enumeration does not verify capture. Transformers repeated the Phase 0 suppression processor warnings. No code or model workaround was applied.

**Automated:** 13 initial tests passed. After adding device failure cases and stop coverage, 17 passed, zero failed, zero skipped. See [test output](../../results/technical/phase_1_tests.txt) from unittest discovery with a file-backed TextTestRunner. Decoder and device mocks isolate software behavior.

**Real checkpoint:** [final JSON](../../results/technical/phase_1.json) records Windows 11, AMD64 Family 25 Model 68, Python 3.12.16, eight Torch CPU threads, library versions, input hash and raw events. On the 5.12-second synthetic fixture the first transcribe call took 1.408 s and the second 1.415 s. Both returned “Good morning everyone. Today we will discuss speech recognition.” This includes feature extraction, generation and decoding, excluding import, loading and file I/O. The [initial run](../../results/technical/phase_1_initial.json) took 8.374 s on its first call. Startup variability remains unresolved. Do not infer a speedup.

**Continuous replay:** the same fixture was played twice in sequence at wall-clock pace per configuration (10.24 s total). perf_counter measures from replay start to event delivery, excluding device and display. Intervals are between nonempty partial events before Stop, including any unchanged text. Peak queue depth is sampled after enqueue. Each configuration received 163840 frames with zero rejected frames and no reported overload in the final run.

| Window / target update (s) | First partial (s) | Intervals (s) | Peak blocks | Stop to final (s) |
|---|---:|---|---:|---:|
| 12 / 1 | 2.017 | 0.934, 2.154, 2.128, 2.091 | 36 | 1.789 |
| 6 / 1.5 | 2.657 | 2.182, 2.862, 2.369 | 32 | 1.309 |

The initial run yielded first events at 2.022 and 2.491 s. Final instrumentation counts frames submitted during each decode and includes a warm baseline. In the final run, 16000 and 18400 frames respectively arrived during the first decode. Both final transcripts contained the original sentence pair twice as expected. The second configuration delivered fewer previews. Natural pauses closed segments before either cap, so these trials do not isolate window effects. No configuration superiority, academic WER or live latency is established.

## Acceptance matrix

| Criterion | Status and evidence |
|---|---|
| 1 Continuous microphone | BLOCKED. Device listed only |
| 2 Capture during inference | VERIFIED for replay via frames_fed_during_calls and slow decoder test. Physical capture BLOCKED |
| 3 Local Whisper | VERIFIED offline CPU FP32 baseline and replay |
| 4 Partial before Stop | VERIFIED in both replay traces |
| 5 Updated text | VERIFIED in replay. First run configuration progressed from “Good morning, everyone.” to “Today we will discuss speech recognition.” across segments |
| 6 Final on Stop | VERIFIED by both final events and replacement test |
| 7 Bounded audio | VERIFIED fixed segment array and queue capacity tests |
| 8 Overload detection | VERIFIED with a two-block queue rejecting 800 frames and simulated device overflow |
| 9 Long audio | VERIFIED with 60.05 seconds of simulated continuous signal split into 480000, 480000 and 800 samples. Human boundary quality unverified |
| 10 Cleanup | VERIFIED worker joins and mocked device close, including failure. Physical cleanup BLOCKED |
| 11 Automated tests | VERIFIED 17 passed |
| 12 Model integration | VERIFIED actual checkpoint with synthetic speech |
| 13 Real microphone behavior | BLOCKED by tester availability |

## Remaining risks and next gate

Quiet speech may be missed and noise may trigger decoding. Low-level synthetic silence tests do not establish robustness. Hard cuts can split words. Backlog can delay previews or interrupt a long session. Device format negotiation, disconnects and latency on real hardware need a consenting speaker. For a later authorized trial, observe 15 seconds of continued English speech, measure arriving frames during inference, timestamp changing previews before Stop, check final text and reopen the device after cleanup. Retain only agreed metadata. Phase 2 has not started.
