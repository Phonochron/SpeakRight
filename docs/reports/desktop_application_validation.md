# Phase 2 — SpeakRight desktop

Implementation notes use the source filenames from Phase 2. Reproduction commands below use the current filenames.

**PARTIAL PASS.** The Windows desktop launched and displayed local Whisper updates under paced synthetic replay. The requester selected replay only. No physical microphone stream was opened. COMP6822001 sections 3, 10 and 11 still require a live demonstration. Technical evaluation and user research remain outstanding.

## Implementation

No existing GUI was present. app/main.py adds Tkinter/ttk Free Speaking with device selection, Start, Stop, Clear, Copy, status, errors, elapsed time, first partial, live preview and committed/final text. A proposed use is university students checking recognized words during English presentation rehearsal. Audience relevance and guided practice scope remain unconfirmed. No scoring or guided comparison was added.

A controller thread loads the existing local CPU decoder, starts the source and joins the existing single inference worker at shutdown. Tk polls a thread-safe queue every 30 ms on the main thread. Generation IDs reject stale events. IDLE and ERROR permit a fresh start when devices exist. INITIALIZING precedes successful source startup. LISTENING enables Stop. FINALIZING prevents device changes and restart until cleanup. Close waits for outstanding work, including any in-flight model call. There is no forced cancellation of a hung driver or decoder.

The original model files, inference.py, app/audio.py and app/streaming.py remain unchanged. Configuration A retains the 12-second cap and one-second scheduling target. No new dependencies. Other changes include tests/test_application.py, evaluation/replay_ui.py, README.md, tasks.md, plan.md, docs/ai_usage_log.md, this report and the evidence linked below.

## Execution and evidence

Run from the project root in Windows PowerShell with the existing Python 3.12 environment. The replay requires the Phase 0 synthetic .venv/audit.wav. See project_baseline_audit.md for regeneration.

```powershell
.venv\Scripts\python.exe -m app.main
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -m evaluation.validate_desktop_replay
```

- **VERIFIED launch.** The normal entry point was started with -B via Start-Process. Device enumeration populated the selector. Windows PrintWindow captured the [actual idle window](../../results/technical/phase_2_launch.png). The window accepted Close and exited within the six-second wait. No microphone recording was requested.
- **VERIFIED regression.** All 17 existing cases passed before integration. The combined suite passed 22 cases, then 23 after extending coverage. [Final unittest evidence](../../results/technical/phase_2_tests.txt) uses the same discovery with TextTestRunner writing to a file. Zero failures or skips. Six desktop tests exercise real Tk widgets with simulated sources, including invalid actions, mocked clipboard, state changes, device failures, stale events and shutdown.
- **FAILED short update check.** The first replay tiled the fixture twice. One preview was visible before Stop. The multiple-preview assertion failed despite a complete final transcript. The first decode took 4.533 s and peak backlog reached 95 blocks. [Initial metrics](../../results/technical/phase_2_replay_initial.json) and [widget observations](../../results/technical/phase_2_ui_initial.json) are retained.
- **VERIFIED longer replay.** The harness now tiles the same clip four times to observe continued input. It starts the actual desktop through its buttons with a replay source using the original Session and real local Whisper. The main loop supplies paced blocks and checks mapped Tk widgets. “Good morning, everyone.” appeared while 61600 of 327680 frames had been supplied. “Today we will discuss speech recognition.” appeared at 6.240 s. The final widget contained the two sentences four times as expected. The worker and controller exited. [Widget observations](../../results/technical/phase_2_ui.json) and [session metrics](../../results/technical/phase_2_replay.json) record this run. Transformers emitted the existing token suppression warnings.

| Metric | Short replay | Longer replay |
|---|---:|---:|
| Session duration, s | 10.246 | 20.489 |
| First partial, s | 5.583 | 3.907 |
| Nonempty partial events before Stop | 1 | 8 |
| Partial interval range, s | unavailable | 1.233–3.617 |
| Stop to final, s | 1.684 | 1.552 |
| Peak queued blocks | 95 | 57 |
| Rejected frames / overload | 0 / no | 0 / no |
| Largest observed GUI probe gap, s | 0.289 | 0.248 |

Timing uses perf_counter. Session time begins after the source returns and ends at the Stop click. First partial ends at the first nonempty preview widget update during LISTENING. Intervals include repeat previews. Stop-to-final ends at final widget assignment. Decoder timings include feature extraction and generation only within transcribe. The GUI probe spans initialization through completion and indicates event-loop activity, not a guaranteed frame rate. Measurements exclude physical input latency and screen refresh. On unexpected termination session time can include cleanup. Rejected frames count queue refusals only. Device loss may be unknown.

The app overwrites only the latest source-specific timing JSON and retains no microphone audio or transcript on disk. The replay harness separately records synthetic widget text. No academic WER or performance improvement is claimed. Short-session updates remain inconsistent.

## Acceptance and physical checklist

Local loading, launch, event rendering, finalization, regression and simulated cleanup are VERIFIED. Live capture, physical resource release and actual speaker responsiveness are BLOCKED. Every item below is PENDING until a consenting tester is available. Record pass/fail, observations and the latest timing JSON before starting the next trial. Avoid retaining speech or personal identifiers.

| ID | Procedure and expected observation |
|---|---|
| MIC-01 | Open the app and select a physical input by name. |
| MIC-02 | Start, wait for LISTENING and speak English continuously for 10–20 seconds. |
| MIC-03 | Observe a nonempty preview before stopping and note first partial time. |
| MIC-04 | Continue with distinct words and check visible revisions and commits. |
| MIC-05 | Stop, check the final transcript and record finalization delay. |
| MIC-06 | Start again with different words and verify no stale text. |
| MIC-07 | Stay silent for a session and document any unwanted output. |
| MIC-08 | Speak for more than 30 seconds and inspect boundaries, backlog and missing words. |
| MIC-09 | Close while listening and verify device release and process exit. |
| MIC-10 | Reopen and verify a new recording on the same device. |

No Phase 3 work was started.

## Phase 2.1 validation, 18 December 2026

**PARTIAL PASS.** SpeakRight launched through its normal entry point and responded at 120 DPI. The [Ready screenshot](../../results/technical/phase_2_1_ready.png) was captured from the running Windows application and visually checked. The complete suite ran using `.venv\Scripts\python.exe -B -m unittest discover -s tests -v`. All 26 tests passed in 10.589 seconds. See the [regression log](../../results/technical/phase_2_1_tests.txt).

A tester confirmed availability and received the first live speech trial instructions. The [live acceptance protocol](../protocols/physical_microphone_acceptance.md) covers continuous speech, visible preview changes, finalization, silence, duration beyond 30 seconds, isolation, close and device reuse. Live status remains pending until the tester returns observations and the app writes session metrics. The Ready screenshot only establishes launch and appearance.

Physical monitor-to-monitor transitions and sustained animation frame rate remain outside this acceptance gate. No application code or dependencies were changed in this validation.

### First completed physical microphone session

The app opened the input and completed a 142.38 s microphone session. The first nonempty preview arrived at 3.11 s after input startup. It logged 44 preview events, including events after 30 s. Stop-to-final was 0.276 s. Queue peak was 131 blocks, with zero rejected frames and no reported overload. The [session metrics](../../results/technical/phase_2_1_live_speech.json) exclude model loading and do not record transcript content. The tester still needs to confirm visible text changes and final content. A separate silence trial, session isolation and physical device reuse remain pending. Phase 2 remains PARTIAL PASS.

### Timed quiet trial

A fresh application process opened the microphone, captured for approximately 10 seconds, finalized automatically and exited successfully. The UI showed two nonempty previews and 57 final text characters. The attempt did not meet the empty-output criterion. Actual room silence and the source of the recognized audio were not independently established. See [microphone timing](../../results/technical/phase_2_1_silence/phase_2_microphone.json).

## Phase 2.2 silence handling

The previous unwanted transcript could not be attributed to a specific acoustic cause. A fresh 10-second physical capture at 44.1 kHz had zero 50 ms blocks above the existing 0.008 RMS threshold before or after resampling. Raw maximum RMS was 0.0000990 and 16 kHz maximum was 0.0000982. See [baseline measurements](../../results/technical/phase_2_2_baseline.json). The previous quiet trial used a fresh process, which rules out a previous in-memory session for that trial. No speech audio was saved for retrospective analysis.

The gate runs after mono conversion and resampling and before partial or final inference. Previously one above-threshold chunk marked a segment voiced, allowing later silence to trigger decoding. A configurable 80 ms onset now requires consecutive above-threshold input. The existing segment buffer retains the onset and neighboring audio. Partial decoding requires current above-threshold input. Finalization still commits confirmed speech after a pause or Stop. Continued speech at a hard window boundary may carry confirmation into the first above-threshold block, while a quiet block clears that carry. The amplitude threshold and checkpoint are unchanged. Sustained noise can still activate an energy gate, and isolated words shorter than the onset can be missed.

The full 28-test suite passed. New synthetic checks cover zero input, subthreshold noise, an isolated spike, quiet voiced input, retained leading and trailing samples, and pause handling. Existing tests cover isolation and long sessions. Legacy tests that intentionally submit a single 50 ms block specify onset=0 to isolate their original test behavior. See [regression log](../../results/technical/phase_2_2_tests.txt).

### Phase 2.2 physical trials

The real desktop used the original Whisper checkpoint and its default microphone. All five trials completed in one process and cleared both text widgets at Start. S04 cleared an existing transcript from S03. The process exited after S05. No raw audio or transcript text was retained. See [trial metrics](../../results/technical/phase_2_2_live/observations.json).

| Trial | Capture s | First preview s | Preview count | Stop to final s | Rejected frames | Final characters |
|---|---:|---:|---:|---:|---:|---:|
| S01 quiet | 10.04 | unavailable | 0 | 0.277 | 0 | 0 |
| S02 quiet | 30.04 | unavailable | 0 | 0.268 | 0 | 0 |
| S03 speech then quiet protocol | 22.14 | 11.292 | 5 | 2.643 | 0 | 148 |
| S04 quiet speech protocol | 15.07 | unavailable | 0 | 0.266 | 0 | 0 |
| S05 speech with pause protocol | 20.13 | 4.978 | 6 | 1.716 | 0 | 191 |

S01 and S02 made zero model calls. S03 and S05 generated partial previews before Stop and reached finalization. The time origin is microphone start and includes any initial quiet time. Earlier speech results used different input and pacing, so these data do not establish a speed regression or improvement. Preview counts measure display events. Verification of distinct words, pause timing and transcript accuracy requires tester observations. S04 is inconclusive because the tester was unsure which stage was active. The gate remains PARTIAL PASS pending confirmed quiet speech. Phase 3 was not started.

A dedicated, manually started S04 retry recorded 20.06 s. First preview arrived in 4.033 s, there were eight preview events, and the final displayed 149 characters 1.412 s after Stop. Zero frames were rejected and no overload was reported. The tester confirmed speaking quietly and seeing “This is the quiet voice test” in the final transcript. See [retry metrics](../../results/technical/phase_2_2_quiet_retry/phase_2_microphone.json).

**Final Phase 2.2 status: PASS under the tested conditions.** Physical speech, live preview, finalization, quiet sessions, quiet speech and clean session starts have evidence. The tester confirmed that the target phrase appeared, reported several mismatched words and considered the result acceptable for this trial. Word error rate was not measured. Exact pause timing and robustness in other rooms or at other microphone levels remain unmeasured.
