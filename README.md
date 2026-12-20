# SpeakRight · Whisper Base FP32

Model ASR bahasa Inggris hasil fine-tuning FLEURS en_us, Trial 51 epoch 2.
Folder model/ memuat checkpoint original Hugging Face Transformers beserta processor dan tokenizer.

## SpeakRight Studio

Run the rehearsal workspace from the project root:

```powershell
.\.venv\Scripts\python.exe -m app.studio
```

Use **Practice setup** to add a script and optional vocabulary hints. Select your microphone, start recording, and wait for **Listening**. Press **Ctrl+Enter** to start or stop a take. The signal strip follows recent microphone input. **Review** opens the script comparison, transcript editor and text export. A new take clears the previous transcript, so export it first if you need it.

The rehearsal stage centers live speech and keeps the completed transcript below it. After saving a script, use **Show cues** and **Previous** or **Next** to read it in sections while recording. Cue navigation is manual. Set **Motion** to **Off** for a stationary stage while retaining the signal strip. The comparison keeps the script that was active when the current take started.

Studio uses Silero for speech detection by default and offers RMS compatibility. Vocabulary hints guide Whisper and can influence uncertain output. Review lets you correct mistakes while preserving the original result for comparison. The application processes audio locally and saves no audio. Studio saves timing metadata in `.studio-local/` and exports text only when you choose a file.

See the [Studio verification report](docs/reports/studio_rehearsal_validation.md). The original study snapshot is commit `637926b` and uses the desktop command below.

## SpeakRight desktop

From the project root after setup, run `.venv\Scripts\python.exe -m app.main`. Select a microphone and choose Start recording. Wait for LISTENING before speaking English. The live preview can change. Stop completes the transcript. Copy copies committed text. Starting again clears the previous session.

Audio and transcripts are not saved by the desktop app. The latest session timings overwrite `results/technical/phase_2_microphone.json`. See the [desktop application validation report](docs/reports/desktop_application_validation.md).

## Project layout

| Path | Contents |
|---|---|
| `app/` | Desktop interface, audio capture and incremental recognition |
| `inference.py` | Local Whisper inference and command-line transcription |
| `model/` | Whisper checkpoint and experimental Silero VAD artifact |
| `evaluation/` | Reproducible benchmarks and microphone diagnostics |
| `tests/` | Automated application and evaluation tests |
| [`docs/`](docs/README.md) | Validation reports, protocols and AI disclosure |
| `results/technical/` | Technical measurements, manifests and screenshots |
| `results/user_testing/` | Study instructions, questionnaire and collection templates |

## Setup CPU

For a Git checkout, install Git LFS and run `git lfs pull` to fetch the Whisper checkpoint.

Extract seluruh ZIP. Buka terminal di folder yang berisi inference.py. Gunakan Python 3.12 x64.
Contoh untuk Windows PowerShell dengan virtual environment baru.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe inference.py contoh.wav
```

Siapkan contoh.wav sendiri, WAV mono 16 kHz maksimal 30 detik. Internet diperlukan saat instalasi dependency.
Setelah instalasi, inference membaca model lokal tanpa GPU, akun Hugging Face, atau koneksi ke komputer pembuat.

## Integrasi backend

Letakkan inference.py dan folder model/ berdampingan. Import sekali saat backend berjalan.
Konversi rekaman browser WebM atau Opus menjadi PCM mono 16 kHz sebelum memanggil transcribe.
Untuk PCM16 little-endian mentah dari WebSocket, gunakan contoh berikut.

```python
import numpy as np
from inference import transcribe

def recognize(pcm_bytes):
    audio = np.frombuffer(pcm_bytes, dtype="<i2").astype(np.float32) / 32768
    return {"text": transcribe(audio, sample_rate=16000)}
```

Mulai dengan satu worker dan proses inference satu per satu agar penggunaan RAM terkendali.
Untuk pemrosesan async, jalankan fungsi blocking melalui asyncio.to_thread.
Jika backend sebelumnya memakai faster-whisper INT8, ganti pemanggilan decoder dengan fungsi di atas.
Jangan memasukkan folder model ke direktori static frontend.

## Evaluation

- FLEURS English test, 647 klip, GPU BF16, WER 8,763%.
- Subset 30 klip pertama, CPU FP32, WER 10,149%. GPU BF16 pada subset yang sama mencapai 10,448%.
- Hasil CPU untuk seluruh 647 klip belum diukur. Performa streaming dapat berbeda.

Base model [OpenAI Whisper Base](https://huggingface.co/openai/whisper-base), lisensi MIT di Whisper-LICENSE.txt.
Dataset [Google FLEURS](https://huggingface.co/datasets/google/fleurs), subset en_us. Dataset tidak disertakan.
