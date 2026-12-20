# Verification and evidence

## Run the regression suite

Set up the [Windows workspace](installation_and_troubleshooting.md) first. From the repository root, install the evaluation packages and run the tests.

```powershell
.\.venv\Scripts\python.exe -m pip install -r evaluation/requirements.txt
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

The tests cover audio conversion, streaming and voice detection, recognition metrics, and the desktop and Studio workflows. UI tests require a Windows session with a display.

## Replay a public clip through Studio

The replay requires the pinned FLEURS English Parquet shard at `.venv/fleurs-en_us-test.parquet`. See the [recognition benchmark](../reports/recognition_benchmark.md) for the dataset revision and retrieval instructions.

```powershell
$env:HF_HUB_OFFLINE = '1'
.\.venv\Scripts\python.exe -B -m evaluation.validate_studio_replay --output .studio-local/verification --cues
```

The validator feeds the public clip into the streaming session, checks visible cues and live preview, then verifies final transcription, review and engine shutdown. The output argument keeps your new run separate from the recorded report evidence. Use the [physical microphone protocol](../protocols/physical_microphone_acceptance.md) for live capture validation.

## Find recorded evidence

| Evidence | Location |
| --- | --- |
| Current Studio stage screenshots, visible replay and regression log | [Rehearsal stage evidence](../../results/technical/studio_rehearsal_stage/) |
| Earlier Studio checks and interface evidence | [Studio replay and audio checks](../../results/technical/studio_validation/), [Interface validation](../../results/technical/studio_interface/) |
| Original FLEURS benchmark and gate tuning | [Recognition benchmark evidence](../../results/technical/phase_3/), [Energy gate calibration evidence](../../results/technical/phase_3_1/) |
| Silero evaluation and physical capture diagnostics | [Speech detection evidence](../../results/technical/phase_3_2/) |
| Study instructions and empty collection templates | [User testing records](../../results/user_testing/) |

Phase identifiers in evidence folders preserve the connection with earlier reports. The Phase 4 study uses the desktop entry point `python -m app.main` at commit `637926b`. Its report lists source filenames and hashes from that commit.
