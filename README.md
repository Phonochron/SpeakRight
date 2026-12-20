# SpeakRight Studio

SpeakRight is an offline Windows workspace for rehearsing English presentations. Speak into your microphone, follow your script in short cues, and review what the local Whisper model heard.

![SpeakRight Studio with the rehearsal stage ready to record](results/technical/studio_rehearsal_stage/ready_stage.png)

## Start a rehearsal

After [setting up Python and the model](docs/guides/installation_and_troubleshooting.md), run this command from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m app.studio
```

1. Choose the microphone you want to use.
2. Open **Practice setup** if you want to add a script or vocabulary hints. Select **Show cues** to read your script in sections.
3. Select **Start recording** and speak when **Listening** appears. The live text can change as recognition continues.
4. Select **Stop**, then open **Review** to compare the final transcript with your script, edit the text, or export it. Starting a new take clears the previous transcript.

Audio is processed locally. Studio writes session metrics to `.studio-local/` and saves transcript text when you export it. See the [Studio user guide](docs/guides/studio_user_guide.md) for controls and review behavior.

## Repository layout

| Path | Purpose |
| --- | --- |
| [app/](app/) | Studio, the study desktop interface, audio processing and streaming recognition |
| [inference.py](inference.py) | Local FP32 Whisper decoder and command-line transcription |
| [model/](model/) | Whisper checkpoint, tokenizer, processor and Silero speech detection |
| [evaluation/](evaluation/) | Recognition benchmarks, diagnostics and replay validators |
| [tests/](tests/) | Automated tests for audio, streaming, recognition metrics and both interfaces |
| [docs/](docs/README.md) | Setup, user guidance, reports and study protocols |
| [results/technical/](results/technical/) | Recorded benchmark outputs, timing logs and screenshots |
| [results/user_testing/](results/user_testing/) | Study instructions, questionnaire and collection templates |

## Verification and study status

The [Studio interface report](docs/reports/studio_interface_validation.md) records a FLEURS replay with visible cues, live previews, final transcription and review. Studio verification used replay. The English presentation study uses the desktop interface from commit `637926b` and is awaiting participant sessions. See the [study protocol and findings](docs/reports/user_study_protocol_and_findings.md) and [verification guide](docs/guides/verification_and_evidence.md).

The project package identifies the Whisper Base checkpoint as FLEURS English Trial 51, epoch 2. See the [model audit](docs/reports/project_baseline_audit.md), the [OpenAI Whisper license](Whisper-LICENSE.txt), the [Silero license](model/silero/LICENSE) and the [FLEURS dataset](https://huggingface.co/datasets/google/fleurs).
