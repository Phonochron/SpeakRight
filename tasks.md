# Phase gates

Run commands from the project root. Phase 4 preparation is complete and participants are available. Testing requires consent and actual sessions.

| Phase | Dependency and status | Acceptance and evidence |
|---|---|---|
| 0 Audit | PASS for package and local runtime | Reproduce docs/reports/project_baseline_audit.md checks. Preserve original files, verify ZIP parity, offline decoding and validation. |
| 1 Capture | PARTIAL PASS | R1–2. See docs/reports/streaming_engine_validation.md for tests and replay. Live microphone trial blocked until a human tester is available. |
| 2 Interface | PASS | R1–2. Phase 2.2 verified live previews, finalization, empty quiet trials, clean session starts and tester-confirmed recognition of quiet speech. See docs/reports/desktop_application_validation.md. |
| 3 Evaluation | PASS | R4. See docs/reports/recognition_benchmark.md and results/technical/phase_3 for the four conditions, responsiveness, error analysis and the measured incremental gate limitation. |
| 3.1 VAD calibration | PARTIAL PASS | Fixed threshold candidate restored detection on fresh replay, with WER above target and false activation in the noise stress control. The production threshold stays at 0.008. See docs/reports/energy_gate_calibration.md. |
| 3.2 Recognition stabilization | PARTIAL PASS | Closure reproduced live normal speech and empty 10 s/30 s silence on Realtek. Additional guided trials remain pending. RMS remains the production gate. See docs/reports/speech_detection_validation.md. |
| 4 Participants | PARTIAL PASS | R3. Participants are available. Eligibility, consent, testing and analysis are pending. Protocol, questionnaire and blank records are under results/user_testing. |
| 5 Submission | Blocked on 3 and 4 | R5. Re-run app and audit docs/technical_report against sections 15–18 and 21 including student reflection and declaration. |

Phase 4 has not started. Use development data and another untouched sample set for any follow-up gate calibration.
