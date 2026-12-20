# Studio interface design and verification

## Design references

- The recording instrument and clear transport state are informed by the physical controls and reel feedback of the [teenage engineering TP–7](https://teenage.engineering/products/tp-7).
- Keeping setup, capture and review close together takes inspiration from the quick capture and iteration workflow in [Ableton Note](https://www.ableton.com/en/note/).
- The relationship between captured sound and visible feedback borrows the interactive principle behind [Seeing Music](https://inbound.experiments.withgoogle.com/seeing-music).

Studio uses a custom acoustic plate, a dark recording panel and a warm transcript surface. The paper holds the preparation stage, a serif transcript area and a separate live preview. The recording controls stay available at the bottom of the panel. The contour background is generated locally on resize. The live arc uses input level and recording state, and the strip displays the most recent signal samples. Motion Off keeps the arc stationary and preserves input feedback.

## Structure

- `app/studio.py` owns recording state, signal updates and the selected speech detector.
- `app/studio_ui.py` builds the layout, style and acoustic graphic.
- `app/studio_dialogs.py` owns rehearsal setup, transcript editing, comparison and export.
- `app/rehearsal.py` retains vocabulary parsing, word alignment and the local decoder adapter.

The script comparison is tied to the script used for that take. A new setup can be edited after stopping and takes effect on the next recording. Review keeps the original Whisper result separate from manual edits. Audio capture, Whisper weights, decoding settings and Silero are unchanged by the interface pass.

## Executed verification

| Check | Result |
|---|---|
| Full automated suite | 40 tests passed |
| Studio workflow with simulated capture | Setup, start, live preview, stop, script comparison, edit, export, restore and clear passed |
| Compact Windows layout | At 120 DPI and 1012 × 656 client pixels, both transport buttons, microphone, detector, Motion and the transcript controls were within the window |
| Actual Studio replay | Public FLEURS row 361 rendered two distinct previews, matched all 16 normalized evaluation tokens and opened Review after cleanup |

The first compact test found that the transport row could be clipped. Pinning the transport to the bottom and scaling the acoustic field resolved that case. See the [compact layout measurements](../../results/technical/studio_interface/compact_layout.json), [full regression log](../../results/technical/studio_interface/regression_tests.txt), [replay evidence](../../results/technical/studio_interface/desktop_replay.json) and [Windows workspace screenshot](../../results/technical/studio_interface/ready_workspace.png).

The [Review screenshot](../../results/technical/studio_interface/review_workspace.png) reopens text from the saved public replay to show the editor. The UI counts the contraction “don't” as one word. The evaluation tokenizer splits it, so the displayed transcript count is 15 words and the scoring record contains 16 reference tokens.

The actual-model test is a single public replay and does not measure fresh microphone capture or word accuracy across users. Physical microphone operation was not tested during this pass. The original Phase 4 build remains at commit `637926b`.

## Run and verify

```powershell
.venv\Scripts\python.exe -m app.studio
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -m evaluation.validate_studio_replay --output results/technical/studio_interface
```

## Rehearsal stage revision

The current Studio puts live words and optional reading cues in the central projection area. The microphone, detector, motion and transport controls sit in one horizontal row below the transcript. The palette uses ultramarine, white and coral. Perspective lines frame the reading area and the edge markers respond to the input level. Motion Off keeps the markers static while the signal strip continues to report real input.

Practice setup supplies a script. Show cues opens manual Previous and Next navigation during the same take. Short sentences stay together. A long passage is split into smaller sections. The recognized text remains visible separately. Review and export still use the original and editable transcript paths, and comparison still uses the script frozen at Start.

The first compact check found the cue container could push the live preview out of view. The final stage allocates separate regions to both. The [compact check](../../results/technical/studio_rehearsal_stage/compact_layout.json) verified the controls and preview at 120 DPI and a 1000 × 650 client area. The [regression log](../../results/technical/studio_rehearsal_stage/regression_tests.txt) covers 41 tests, including cue navigation during capture and preservation of the preview. The [public FLEURS replay](../../results/technical/studio_rehearsal_stage/desktop_replay.json) verified visible cues and live preview together, final text and review. See the [ready stage](../../results/technical/studio_rehearsal_stage/ready_stage.png) and [live stage](../../results/technical/studio_rehearsal_stage/live_stage.png). This revision used replay and did not open a physical microphone.

```powershell
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -m evaluation.validate_studio_replay --output results/technical/studio_rehearsal_stage --cues --capture
```
