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
.venv\Scripts\python.exe -B -m evaluation.validate_studio_ui --output results/technical/studio_interface
```
