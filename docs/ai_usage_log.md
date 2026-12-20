# AI Usage Log

| No. | Tool | Purpose | Instruction summary | Output used | Student verification | Student decisions |
|---|---|---|---|---|---|---|
| 1 | OpenAI Codex | Phase 0 review | Inspect the supplied package and COMP6822001 form, test local inference and propose a minimal design | Audit, environment setup, smoke checks and four planning documents | Pending independent reproduction | Pending |
| 2 | OpenAI Codex | Phase 1 engineering | Build a bounded local engine, test and time it using replay only | Audio and streaming modules, tests, benchmark, evidence and report | Pending independent reproduction | Pending. Requester deferred live speech testing |
| 3 | OpenAI Codex | Phase 2 desktop integration | Implement and test a local Tk interface using replay only | Desktop app, tests, screenshot, timing records and report including failed short replay | Pending student verification | Requester deferred physical testing. Design review pending |
| 4 | OpenAI Codex | Desktop refinement | Improve readability and add adjustable animation | New theme, decorative ribbon, speed selector and lifecycle fixes. Initial repeated-window tests failed during Tk cleanup. Two subsequent 24-test runs passed. See results/technical/desktop_tests.txt, motion.json and refresh/ | Pending student verification | Normal speed by default. Live microphone still pending |

| 5 | OpenAI Codex | Industrial desktop redesign | Replace generic branding and decorative animation with original artwork and input feedback | SR monogram, rotating reel, relative RMS meter and editorial transcript. See results/technical/studio.png, studio_tests.txt and studio/ | Pending student verification | Retained Tkinter. Physical testing pending |
| 6 | OpenAI Codex | Interface refinement | Preserve the studio design and simplify English wording and spacing | Contextual guidance, full-width microphone selector and copy feedback. See results/technical/studio_updated.png and studio_updated_tests.txt | Pending student verification | Physical testing pending |
| 7 | OpenAI Codex | Windows display scaling | Improve clarity and maintain proportions across display scales | Enabled Per-Monitor V2, added Pillow for antialiasing and corrected initial padding and logo font errors. Verified 120 DPI on Windows and simulated scale changes. See results/technical/studio_hd.png and dpi_tests.txt | Pending student verification | Physical multi-monitor testing pending |

| 8 | OpenAI Codex | Phase 2.1 validation | Verify launch and regressions and guide physical acceptance | 120 DPI Ready screenshot, 26-test regression log and live microphone protocol | Live tester confirmed availability. Observations pending | Application code and dependencies untouched |

| 9 | OpenAI Codex | Phase 2.2 silence validation | Diagnose unwanted quiet-session text and verify a signal-based fix | RMS measurements, sustained onset gate, 28-test regression and live session metadata | Tester confirmed recognition of the target phrase during the dedicated quiet-speech retry | Historical acoustic cause unresolved. Capture artifacts contain only numeric evidence |

| 10 | OpenAI Codex | Phase 3 technical evaluation | Run paired experiments on pinned FLEURS data and analyze accuracy and latency | JiWER pipeline, four measured conditions, gate diagnostics, plots and 29-test log | Pending independent student verification | Fixed 24 test clips and reserved 20 before inference. No tuning was performed |

| 11 | OpenAI Codex | Phase 3.1 VAD calibration | Compare fixed thresholds on reserved clips and verify a frozen candidate on a disjoint set and physical input | Calibration scripts, matched predictions, microphone metrics and regression results | Pending independent student verification | Retained original production setting after observing false activation with the candidate |

| 12 | OpenAI Codex | Phase 3.2 stabilization | Acquire official Silero, compare VAD on development and untouched audio, and guide microphone validation | Local TorchScript VAD, bounded frame integration, paired metrics, microphone evidence and regression tests | Pending independent student verification | Production promotion depends on reproducible physical microphone and silence behavior |

| 13 | OpenAI Codex | Phase 3.2 microphone closure | Diagnose physical capture, frame assembly, scoring and finalization | Statistics-only manual trial harness, public clip path comparison and current regression log | Tester began guided sessions. Remaining trials pending | Retained production RMS gate while manual acceptance is incomplete |

| 14 | OpenAI Codex | Phase 4 preparation | Read the official form, verify the default configuration and prepare data collection | Protocol, questionnaire, blank templates, and study report | Requester confirmed the target audience and clarified that participants are available | No participant sessions, responses or outcome data generated |

| 15 | OpenAI Codex | Rehearsal Studio development | Add guided practice, vocabulary hints, transcript review and signal feedback | Studio workspace, diagnostic replays, UI screenshot and regression coverage | Pending independent student verification | Phase 4 remains tied to its original Git commit. Physical Studio validation was deferred by the requester |

| 16 | OpenAI Codex | Studio interface refinement | Research recording product interfaces, redesign the Studio workspace and verify the existing interactions | Acoustic signal panel, modular layout and review dialogs, compact-window correction and replay evidence | Pending independent student verification | Studio development stays separate from the Phase 4 snapshot |
| 17 | OpenAI Codex | Rehearsal stage revision | Replace the split layout with a central reading stage, add manual cue navigation and verify preview | Projection layout, cue navigation, compact layout correction, Windows screenshots and replay evidence | Pending independent student verification | Recording engine and Phase 4 baseline retained |
| 18 | OpenAI Codex | Repository maintenance | Remove temporary interface experiments and clarify naming, setup and verification | Renamed internal modules, added setup and user guides, passed 41 tests and verified two visible previews on FLEURS row 361 | Pending independent student verification | Stage evidence preserved, checkpoint hash verified and physical microphone testing outside this maintenance run |

The checks in the phase reports were executed by the assistant. Students must record their own verification, corrections and rationale, incorporate this log in the report and include the applicable declaration from section 21.8.
