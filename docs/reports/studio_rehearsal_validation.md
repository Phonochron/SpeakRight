# SpeakRight Studio validation

## Design and behavior

The recording controls and live signal strip adapt the instrument feedback of the [teenage engineering TP–7](https://teenage.engineering/products/tp-7) and the signal-driven imagery of [Seeing Music](https://inbound.experiments.withgoogle.com/seeing-music). The rehearsal sheet connects preparation and review, with a separate dark live transcript area. The design uses the existing SpeakRight wordmark and drawing code.

Studio adds a plain-text rehearsal script, session-scoped vocabulary hints, an input activity strip with low-level and clipping cues, and review with word alignment, manual editing, restore and text export. Script comparison uses the original recognition output. It operates on words and does not measure pronunciation. Hints reach local Whisper through its [prompt token interface](https://huggingface.co/docs/transformers/en/model_doc/whisper). Correcting the review output leaves the original recognition evidence intact. Audio remains in memory. No new runtime dependency or model checkpoint was added.

Studio selects Silero by default and offers the earlier RMS gate explicitly. The prior Phase 4 activity uses commit `637926b` and `python -m app.main`. No user-study results were collected in this development pass.

## Replay results

The three public FLEURS clips were chosen as regression probes from prior evidence. They are not a new general accuracy benchmark. Both paths use identical recordings and the same decoder. Silero recovered the two known low-level files that never reached Whisper with the original RMS threshold.

| FLEURS row | RMS previews | RMS word errors | Silero previews | Silero word errors |
|---|---:|---:|---:|---:|
| 361 | 0 | 16 | 2 | 0 |
| 646 | 0 | 27 | 3 | 1 |
| 242 | 6 | 6 | 6 | 5 |

The Windows synthetic fixture spoke “A hedgehog hides in the hedgerow. Today I will explain how to protect its habitat.” Whisper recognized “hedgehog” with and without hints at each tested noise level. It split “hedgerow” into “hedge row” in those outputs. The hinted incremental replay emitted two previews and retained “hedgehog” in the final text. The result does not establish a vocabulary improvement or tolerance to unclear human articulation. Digital silence made zero calls to Whisper. No physical microphone capture was performed for this change.

The actual Windows GUI replay of public row 361 rendered two distinct previews, reached the same 16 reference words in its final transcript, and opened the review workspace after the engine stopped. See the [desktop replay evidence](../../results/technical/studio_validation/desktop_replay.json). The automated GUI regression separately exercises script setup, edit, export and session reset with a controlled decoder.

## Reproduction

The public and synthetic replay records are in [audio checks](../../results/technical/studio_validation/audio_checks.json). The optional synthetic WAV is expected at `.venv/studio-hedgehog.wav`. Generate it with local Windows speech synthesis at mono 16 kHz using the sentence above.

```powershell
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe -B -m evaluation.validate_studio
.venv\Scripts\python.exe -B -m evaluation.validate_studio_replay
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```
