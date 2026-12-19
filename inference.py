# - Inference CPU untuk satu ucapan bahasa Inggris
from pathlib import Path
import argparse
import os
import numpy as np
import soundfile as sf
import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor

MODEL_DIR = Path(__file__).resolve().parent / "model"
torch.set_num_threads(min(8, os.cpu_count() or 1))

# - Muat satu kali saat backend mulai
processor = WhisperProcessor.from_pretrained(
    MODEL_DIR, language="english", task="transcribe", local_files_only=True
)
model = WhisperForConditionalGeneration.from_pretrained(
    MODEL_DIR, dtype=torch.float32, local_files_only=True
).cpu().eval()
model.config.use_cache = False
model.generation_config.language = "english"
model.generation_config.task = "transcribe"


@torch.inference_mode()
def transcribe(audio, sample_rate=16000, *, prompt_ids=None):
    # - Input mono float32 dengan amplitudo antara -1 dan 1
    wave = np.asarray(audio, dtype=np.float32)
    if sample_rate != 16000 or wave.ndim != 1 or not 0 < wave.size <= 480000:
        raise ValueError("Gunakan audio mono 16 kHz, lebih dari 0 dan maksimal 30 detik.")
    if not np.isfinite(wave).all() or np.max(np.abs(wave)) > 1:
        raise ValueError("Amplitudo audio harus dalam rentang -1 hingga 1.")
    features = processor.feature_extractor(
        [wave], sampling_rate=16000, return_tensors="pt",
        return_attention_mask=True, device="cpu",
    )
    # - Konfigurasi decoding yang digunakan pada testing
    context = {} if prompt_ids is None else {"prompt_ids": prompt_ids}
    tokens = model.generate(
        input_features=features.input_features,
        attention_mask=features.attention_mask,
        language="en", task="transcribe", return_timestamps=False,
        num_beams=3, do_sample=False, max_new_tokens=225,
        use_cache=True, no_repeat_ngram_size=3,
        **context,
    )
    return processor.tokenizer.batch_decode(tokens, skip_special_tokens=True)[0].strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("wav", type=Path)
    args = parser.parse_args()
    audio, rate = sf.read(args.wav, dtype="float32")
    print(transcribe(audio, rate))
