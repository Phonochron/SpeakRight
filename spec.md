# SpeakRight requirements

## Audience and problem

NOT VERIFIED. The package establishes English transcription only. PROPOSED for group validation: university students rehearsing English presentations need to see which words the recognizer picked up while they continue speaking. Confirm the actual group, access to participants, observed difficulty and usage scenario before claiming relevance or adding practice feedback.

## Proposed acceptance criteria

| ID | Observable outcome | COMP6822001 sections |
|---|---|---|
| R1 | Start shows microphone state. During uninterrupted speech, text appears and updates before Stop. Stop finalizes pending speech once. Clear resets the view. Demonstrate with a timestamped live session. | 3, 10, 17 |
| R2 | Process locally without network ASR. Validate finite mono 16 kHz float32 within ±1. Remain responsive during decoding. Test silence, long sessions, overload, denied access, disconnect and close. Show errors and any lost audio explicitly. | 3, 10–11 |
| R3 | Document the actual audience, problem and proposed assistance with evidence. Observe realistic tasks after usability is established. Collect feedback from at least five relevant users unless the lecturer approves an adjustment. Connect findings to technical errors and delays. | 4–9, 19–20 |
| R4 | Compare a clean baseline and a relevant condition on referenced speech. Report aggregate WER, measured responsiveness and aligned error examples. No numeric latency target is specified by the form. | 12–14 |
| R5 | Deliver the running application and eight-section report with architecture, screenshots, measurements, feedback, limitations, AI log, student verification and declaration. | 1–2, 15–18, 21 |

Out of scope: accounts, cloud services, retraining, native streaming claims and pronunciation grading. Sentence comparison depends on confirmed practice scope.
