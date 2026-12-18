# Phase 0 — Existing project audit

**PASS for local package validation only.** Academic readiness is incomplete. No application implementation changed.

## VERIFIED sources and inventory

Both Downloads copies of Form Submit Final Project COMP6822001 (.docx and (1).docx) had identical SHA-256 e6aaefc8fdd809a224b6f15f3540b5c0f83f8dd415979cb994adcd0456b83194. Reviewed Word document XML including tables and sections 1–21. The two supplied notes inform scope and proposals.

Get-ChildItem -Recurse -Force -File found 15 original files. All matched the downloaded ZIP byte for byte. Root contained README.md, requirements.txt, inference.py and Whisper-LICENSE.txt (OpenAI MIT, 2022). The only original directory, model/, contained config.json, generation_config.json, preprocessor_config.json, model.safetensors, added_tokens.json, merges.txt, normalizer.json, special_tokens_map.json, tokenizer.json, tokenizer_config.json and vocab.json. No project skills, test suite, evaluation scripts, reference corpus, training logs, GUI, microphone pipeline or running server were supplied. README integration snippets are examples. Separate group work is NOT VERIFIED.

Checkpoint SHA-256 4140A03147E22AB39CEC2474B41C3A847DD32DF3EFA27F4539DA11B26F3D69B1. SafeTensors header contains 245 F32 tensors. WhisperForConditionalGeneration uses six encoder and six decoder layers, width 512 and eight heads each. The processor builds 80-bin log-Mel inputs from 16 kHz audio (400-point FFT, 160-sample hop). The encoder contextualizes acoustic frames. The decoder uses previous tokens and encoder context to generate English text. The CLI reads a complete file through SoundFile. Import loads local weights and processor once per process. transcribe checks mono, finite values, ±1 and 1–480000 samples after float32 conversion. It passes an attention mask and uses deterministic three-beam decoding, 225 new tokens maximum, no repeated trigrams and no timestamps.

No duplicate application implementations or obviously unused imports found. English/task settings recur at several levels. Model cache defaults to false while generate requests true. Transformers warned about suppression defaults and duplicate suppression processors during the successful run. Effective cache usage and impact on repeated speech remain NOT VERIFIED. Preserve baseline until measured.

## VERIFIED execution

Windows 11 build 26300, AMD64 Family 25 Model 68, CPython 3.12.16 x64. Torch 2.9.1+cpu, Transformers 4.57.3, SoundFile 0.14.0, NumPy 2.5.5. CPU FP32, training false, eight Torch threads. Run from root in PowerShell on a clean environment.

```powershell
uv --no-cache venv --python 3.12 .venv
uv pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu; if ($LASTEXITCODE -eq 0) { uv pip install -r requirements.txt }
Get-FileHash model/model.safetensors
@'
from pathlib import Path
import zipfile,hashlib,xml.etree.ElementTree as ET,json
d=Path.home()/'Downloads'
z=zipfile.ZipFile(next(d.glob('SpeakRight-Whisper-Base-Trial51-FP32.zip')))
for n in z.namelist():
 if not n.endswith('/'):
  p=Path('model')/Path(n).name if 'model/' in n else Path(Path(n).name)
  print(n,p.is_file() and p.read_bytes()==z.read(n))
with open('model/model.safetensors','rb') as f:
 h=json.loads(f.read(int.from_bytes(f.read(8),'little')))
 h.pop('__metadata__',None)
 print(len(h),set(t['dtype'] for t in h.values()))

'@ | python -
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$format = [System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
$voice.Voice.Name
$voice.SetOutputToWaveFile((Join-Path $PWD '.venv\audit.wav'),$format)
$voice.Speak('Good morning everyone. Today we will discuss speech recognition.')
$voice.Dispose()
$env:HF_HUB_OFFLINE='1'
@'
import platform,sys,hashlib
from pathlib import Path
import numpy as np,soundfile as sf,torch,transformers
import inference as i
print(platform.platform(),platform.processor(),sys.version)
print(torch.__version__,transformers.__version__,sf.__version__,np.__version__)
print(i.model.device,i.model.dtype,i.model.training,torch.get_num_threads())
p=Path('.venv/audit.wav')
x,s=sf.read(p,dtype='float32')
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest(),x.shape,s,len(x)/s)
for bad,r in [( [],16000),(x,8000),([[0]],16000),([np.nan],16000),([1.1],16000),(np.zeros(480001),16000)]:
 try: i.transcribe(bad,r)
 except ValueError: continue
 raise AssertionError
print('6 invalid inputs rejected')
print('Prediction:',i.transcribe(x,s))
'@ | .venv\Scripts\python.exe -B -
```

The first ZIP helper used a string for root paths and failed after 11 comparisons. Corrected above and reran all 15. Default uv cache access was denied in sandbox. Initial uncached PyPI request failed with Windows 10061. Approved network installation succeeded. An unrelated sample path was initially incorrect and the corrected file lacked a RIFF header. No project WAV was supplied. Windows synthesis initially lacked voice access in sandbox and succeeded with authorized local access.

Microsoft David Desktop generated the integration fixture in .venv only. Mono 81920 samples at 16000 Hz, 5.12 s, SHA-256 8e6e09180c35832b03b8d34721c2e18b5d2e52a9adac0f4647c7a48f0684e974. Offline prediction:

> Good morning everyone. Today we will discuss speech recognition.

One real checkpoint smoke check matched the synthetic prompt. Six negative checks raised ValueError as expected (empty, wrong rate, rank, NaN, amplitude, overlength). Seven checks passed, zero failed or skipped in the final run. No formal suite existed. No human accuracy, latency or real-time experiment was performed.

## REPORTED only

README attributes fine-tuning to FLEURS en_us Trial 51 epoch 2. GPU BF16 WER 8.763% on 647 samples and 10.448% on the first 30, CPU FP32 10.149% on those 30. Full CPU WER unmeasured per README. No underlying predictions or training records supplied. Request provenance and reference IDs before attempting reproduction.

## Academic evidence matrix

| Form §18 | Current evidence | Missing evidence |
|---|---|---|
| Fundamentals 15% | Config and pipeline inspected above | Report explanation, algorithms, limitations and student demonstration |
| Experiments 20% | Smoke test only | R4 paired trials, raw outputs, WER, responsiveness and error patterns |
| Analysis and users 20% | BLOCKED | R3 recruitment, tasks, observations, feedback, combined strengths and weaknesses |
| Real-time application 30% | Local ASR satisfies §11 for this path | R1–2 continuous capture, visible updates during speech, recovery and live timing |
| Problem and users 5% | PROPOSED in spec.md | Confirm concrete users, problem and scenario |
| AI 10% | docs/ai_usage_log.md started | Student verification, reflection, final log and declaration |

Both §17 deliverables remain pending. Follow §15 in order: Introduction, Speech Recognition Fundamentals, System Design, Implementation, Technical Experiment, User Testing, Discussion, Conclusion. Include §16 screenshots, diagram, transcript examples, technical results and analyzed user evidence.

## Decision

Added constitution.md, spec.md, plan.md, tasks.md, this audit and the AI log plus a local .venv. Preserved all originals. The main risk is synchronous full-window work blocking capture or accumulating stale audio. After approval, use the bounded single-worker design in plan.md and reuse any supplied UI, otherwise Tkinter with SoundDevice. Measure before tuning. This is buffered incremental recognition. The phase gate stops here.
