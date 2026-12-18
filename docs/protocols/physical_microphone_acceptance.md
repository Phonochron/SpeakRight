# Live microphone acceptance

Choose a named physical microphone in SpeakRight. Use English and avoid personal information in transcripts intended for screenshots. The app writes timing metadata only. The latest microphone session replaces `results/technical/phase_2_microphone.json`, so archive it after each completed trial before starting another.

| Trial | Steps | Record |
|---|---|---|
| A | Wait for Listening, speak for 15–20 seconds, and change topic while continuing. Watch the mic meter and preview. Click Stop. | Physical input name, first visible words before Stop, subsequent changes during speech, whether Stop responds, and whether the final transcript appears. Capture Listening and Finished screenshots if possible. |
| B | Start again and remain silent for about 10 seconds, then stop. | Whether any preview or final text appears, and whether the previous transcript stays cleared. |
| C | Start again and speak for 35–45 seconds about a different topic. Stop and review the output. | Whether updates continue past 30 seconds, whether words appear missing or repeated at boundaries, whether text from A returns, and whether Stop works. |
| D | Start again, wait for Listening, then close the window. Verify it exits and reopen SpeakRight. Select the same device and speak briefly. | Closure, successful reuse of the microphone and any errors. Archive the close-session metrics before the restart trial. |

For each trial record status, observations and artifact filename. The JSON contains session duration, time to first visible partial, update intervals, Stop-to-final time, inference timings, rejected frames and peak queue depth. A null timing means unavailable. Zero rejected frames describes the capture queue only.
