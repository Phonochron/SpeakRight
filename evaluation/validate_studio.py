"""Verify the Studio audio path with public speech and an optional local TTS fixture."""
import json
import platform
from pathlib import Path
from time import perf_counter

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from app.rehearsal import prepare_decoder, words
from app.voice_activity import Silero
from evaluation.calibrate_gate import load_audio
from evaluation.benchmark_recognition import SHARD, add_noise, errors, replay

OUT = Path("results/technical/studio_validation")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    table = pq.read_table(SHARD, columns=["id", "audio", "raw_transcription"])
    report = dict(platform=platform.platform(), public_replay=[], synthetic_checks=[])
    plain = prepare_decoder(())
    # Two earlier RMS misses and one previously detected reference clip. A regression check.
    for row in (361, 646, 242):
        clip = load_audio(table, row)
        reference = table["raw_transcription"][row].as_py()
        for method in ("RMS", "Silero"):
            prediction, timing = replay(clip, plain, vad=Silero() if method=="Silero" else None)
            report["public_replay"].append(dict(row=row, method=method, reference=reference,
                                               prediction=prediction, **errors(reference,prediction), **timing))
        print("Completed public clip", row, flush=True)
    fixture = Path(".venv/studio-hedgehog.wav")
    if fixture.is_file():
        reference = "A hedgehog hides in the hedgerow. Today I will explain how to protect its habitat."
        wave, rate = sf.read(fixture, dtype="float32")
        assert rate == 16000 and wave.ndim == 1
        prompted = prepare_decoder(("hedgehog", "hedgerow", "habitat"))
        for db in (None, 12, 5):
            audio = wave if db is None else add_noise(wave, db, 770)[0]
            for mode, decode in (("no_hints", plain), ("hints", prompted)):
                start = perf_counter()
                prediction = decode(audio)
                report["synthetic_checks"].append(dict(snr_db=db, mode=mode, reference=reference,
                    prediction=prediction, hedgehog_recognized="hedgehog" in words(prediction),
                    decode_s=perf_counter()-start, **errors(reference,prediction)))
        prediction, timing = replay(wave, prompted, vad=Silero())
        report["synthetic_incremental"] = dict(prediction=prediction, **timing,
                                             hedgehog_recognized="hedgehog" in words(prediction))
    silence, timing = replay(np.zeros(48000, dtype="float32"), plain, vad=Silero())
    report["synthetic_silence"] = dict(prediction=silence, **timing)
    (OUT/"audio_checks.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    assert silence == "" and timing["inference_calls"] == 0
    assert all(r["failure"] is None and not r["rejected_frames"] for r in report["public_replay"])
    assert all(r["prediction"] and r["inference_calls"] for r in report["public_replay"] if r["method"]=="Silero")


if __name__ == "__main__":
    main()
