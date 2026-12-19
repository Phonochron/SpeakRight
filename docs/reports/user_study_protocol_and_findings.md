# Phase 4 real user testing and system evaluation

**Status: PARTIAL PASS.** The requester clarified that participants are available. The protocol and evidence templates are ready. No participant consent, session outcomes or questionnaire responses have been recorded for Phase 4.

## Official requirements

Verified against the local `Form Submit Final Project COMP6822001.docx`. Sections 4–6 require a real, relevant target group and testing with at least five target users once the application is usable. Only the lecturer can approve a reduced count for a very specific group that is difficult to recruit. Section 7 requires realistic tasks, observation, participant feedback and analysis. Section 8 requires reporting the actual outcomes. Section 9 requires integrating the qualitative feedback with technical evaluation. Sections 15–16 require the final report to describe the participants and relevant characteristics, scenario, tasks, procedure, feedback method and results, then discuss technical and user evidence together. Section 21.7 requires actual target users and excludes AI-generated user responses as substitutes.

## Target group and frozen build

Use the original study snapshot at commit `637926b` for Phase 4. SpeakRight Studio is a separate development workspace. Its features and Silero setting are outside this protocol.

The requester confirmed university students who rehearse English presentations as the study audience and clarified that participants are available. Check each recruited user's relevant rehearsal need before recording eligibility. Each participant is assigned a code rather than identified by name. Earlier developer microphone sessions and public dataset clips are technical evidence and are excluded from the participant count.

The normal entry point is `.venv\Scripts\python.exe -m app.main`. Source inspection confirms local Whisper Base FP32, RMS 0.008 and onset 80 ms. Silero is experimental and is not selected by this entry point. The latest [regression log](../../results/technical/phase_3_2/closure_regression_tests.txt) has 35 passing tests. This preparation made no application changes and did not rerun the suite.

| Build file | SHA-256 |
|---|---|
| app/main.py | `6e6d37a49d5f32e0e818092ee87fb5a40d2f89416f3b8a4eb88feb02fd5c0130` |
| app/ui.py | `c9639b5aa33c91c5ad77ce4b0b1d2590e0f6cdf673a93549a503e410fc0e1952` |
| app/audio.py | `c91a38a241733f14119cc74bef414e0225d0b0eaff51a7f647bb440fdafc73e8` |
| app/streaming.py | `2506379cb55ff6a3a71b2870269bc2639cb7fd2226b776a53d6486da48a24526` |
| inference.py | `6a27e05517313e0ba245f45ba3d06c50e963c315f6248faed5ced46ed61c4394` |
| model/model.safetensors | `4140a03147e22ab39cec2474b41c3a847dd32df3efa27f4539da11b26f3d69b1` |

## Collection and analysis

Use the [participant instructions](../../results/user_testing/participant_instructions.md) and [questionnaire](../../results/user_testing/questionnaire.md). Log outcomes and retries in [session metrics](../../results/user_testing/session_metrics.csv), consent and responses in [participant results](../../results/user_testing/participant_results.csv), and qualitative evidence in [observations](../../results/user_testing/observations.md). Participant codes in the [summary template](../../results/user_testing/summary.json) are reserved labels only. Archive new metric files before a subsequent session overwrites them.

When data are available, count unique consenting participants and report completion per task using attempted tasks as the denominator. Separate unaided and assisted completion and report retry outcomes alongside first attempts. Report item-level sample sizes, means, medians and counts for ratings 1–5. Q08 measures overall satisfaction. Summarize observed difficulties and open-ended themes with counts of unique participants. For technical measures report sample size, median and range, and counts of empty outputs, errors and rejected frames. Keep timing metrics separate from perceived speed and Q04 separate from any word error rate. User-session WER requires a valid reference transcript and appropriate permission to retain the necessary data.

Interpret participant evidence alongside the [Phase 3](recognition_benchmark.md), [Phase 3.1](energy_gate_calibration.md) and [Phase 3.2](speech_detection_validation.md) results. Default RMS missed 17 of 24 clips in the Phase 3 replay and had 76.13% incremental WER. Its 61.46% WER in Phase 3.2 is from a different replay subset. Silero on that latter subset achieved 10.60%, but physical validation remained incomplete and user sessions use the default RMS gate. The replay tests cannot predict any participant's individual outcome. A five-user study supports descriptive findings for those participants. It does not establish population-level rates.

## Completion gate

Pending five eligible, consenting users with recorded task outcomes and genuine feedback, unless documented lecturer approval changes the count. Populate the summary and update this report only after real observations. Phase 5 has not started.
