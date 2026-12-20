# Installation and troubleshooting

## Set up the Windows workspace

Use 64-bit Python 3.12 and open PowerShell in the folder containing `README.md`. For a Git checkout, install Git LFS and fetch the checkpoint before launching.

```powershell
git lfs pull
```

The full checkpoint belongs at `model/model.safetensors`. A small text file beginning with `version https://git-lfs.github.com/spec/v1` means the checkpoint still needs to be fetched. For an extracted distribution, check that the full model is present before proceeding.

Create the environment and install the runtime packages.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.studio
```

Package downloads require internet access. Once installed, Studio loads the checkpoint and processor from the repository and runs inference on the CPU. A fresh installation needs the setup commands once. Subsequent launches only need the last command.

## Troubleshoot recording

| What you see | What to check |
| --- | --- |
| PowerShell cannot find `.venv\Scripts\python.exe` | Open PowerShell in the repository root and verify that environment creation finished. |
| The app cannot open a microphone | Check the selected device and allow desktop apps to access the microphone in Windows. If you just connected it, reopen Studio. |
| Recording stays on initialization | Wait for the model to load and check that the checkpoint is present. Start speaking when **Listening** appears. |
| The signal strip stays flat while you speak | Check the Windows input level, physical mute switch and Studio’s selected microphone. |
| The transcript contains an incorrect term | Try including the term in **Vocabulary hints** before the next take. For the current take, correct it in **Review** before export. |

## Run the local decoder directly

Use a mono WAV at 16 kHz with a duration of up to 30 seconds.

```powershell
.\.venv\Scripts\python.exe inference.py example.wav
```

Other Python callers can import `transcribe` from [inference.py](../../inference.py). Pass a one-dimensional array of normalized samples in the range −1 to 1 with `sample_rate=16000`. Importing the module loads the model once for that process.

For a backend that already receives 16 kHz mono PCM16 little-endian audio, convert the bytes before calling the decoder.

```python
import numpy as np
from inference import transcribe


def recognize(pcm_bytes):
    samples = np.frombuffer(pcm_bytes, dtype="<i2").astype(np.float32) / 32768
    return {"text": transcribe(samples, sample_rate=16000)}
```

Decode compressed browser audio such as WebM or Opus and convert it to 16 kHz mono PCM before using this input format.
