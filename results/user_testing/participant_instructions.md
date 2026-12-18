# SpeakRight participant instructions

## Purpose and consent

We are evaluating how SpeakRight supports English presentation rehearsal. The test takes about 10 minutes. Participation is voluntary. You may skip a question or stop at any time. We use a participant code in the report and collect task outcomes, timing metadata and feedback. Please avoid names or other identifying details in your speech and answers. No raw microphone recordings are collected for this study. Ask the facilitator how to withdraw your data before the results are combined.

Before starting, the facilitator explains the study, answers questions, and records the participant's agreement using only the assigned code. Ask separately before capturing a screenshot or quoting feedback. Skip the session if consent is declined.

## Tasks

Imagine you are rehearsing a short introduction for an English class presentation. Choose a familiar, non-personal topic such as a hobby, a course concept or a place.

1. **T01 Open and orient.** Open SpeakRight and locate the microphone selector, Start recording, Stop and transcript area.
2. **T02 Start.** Select your microphone and click Start recording. Wait until the app shows **Listening**.
3. **T03 Rehearse.** Speak in English for 15–30 seconds. Pause naturally once and then continue. Watch whether words appear and update while you speak.
4. **T04 Review.** Click Stop and inspect the final transcript. Note any words that were omitted or recognized incorrectly. You can describe mistakes without sharing the transcript.
5. **T05 Start again.** Start a second session, say a short sentence on a different topic, then stop. Check whether the previous transcript clears.
6. **T06 Respond.** Complete the [questionnaire](questionnaire.md) based on your own session. Mixed or negative feedback is welcome.

If a task fails, describe what happened or tell the facilitator. A repeated attempt gets its own record.

## Facilitator checklist

- Confirm the participant matches the target audience and has a real use for English presentation rehearsal. Record a brief non-identifying eligibility basis.
- Assign P01–P05 to the first five participants and use sequential codes for additional participants. Confirm consent before operating the microphone.
- Use the same build and default RMS 0.008 gate with 80 ms onset for everyone. Start with `.venv\Scripts\python.exe -m app.main`. Use the same hardware and room where practical, and record differences.
- Record which tasks were completed unaided, with help, failed or were not attempted. Note the first point of confusion and any delay, missing transcript, error or stale text. Give help after recording the difficulty.
- Before each attempt, note the current timestamp of `results/technical/phase_2_microphone.json` if it exists. After finalization, verify that a new file was written. Copy only the new metrics under `results/user_testing/evidence/` with the participant, session and attempt ID before the next attempt overwrites it. If no new file appears, mark metrics unavailable and record the error. Do not reuse an earlier session file.
- Never collect a text transcript or screenshot containing identifiable content. Save optional screenshots or quotations only with explicit permission. Remove identifying information before contributing them to the report.
