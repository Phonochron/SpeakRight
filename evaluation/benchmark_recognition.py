"""Run fixed-sample FLEURS experiments with local SpeakRight."""
import csv
import hashlib
import io
import json
import platform
import re
import statistics
from pathlib import Path
from time import perf_counter, sleep

import jiwer
import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from app.streaming_engine import Session

SEED = 6822001
REVISION = "d5f215a493cfee7cb1c6cf53fca907904cd02f61"
SHARD = Path(".venv/fleurs-en_us-test.parquet")
OUT = Path("results/technical/phase_3")


def normalize(text):
    return " ".join(re.sub(r"[^a-z0-9\s]", " ", text.lower()).split())


def errors(reference, prediction):
    result = jiwer.process_words(normalize(reference), normalize(prediction))
    return dict(substitutions=result.substitutions, deletions=result.deletions,
                insertions=result.insertions, words=len(normalize(reference).split()),
                alignment=[vars(part) for part in result.alignments[0]])


def add_noise(x, db, row):
    noise = np.random.default_rng([SEED, row]).standard_normal(len(x)).astype(np.float32)
    noise *= np.sqrt(np.mean(x*x) / np.mean(noise*noise)) / 10**(db/20)
    mixed = x + noise
    gain = min(1, .999 / np.max(np.abs(mixed)))
    achieved = 10*np.log10(np.mean(x*x)/np.mean(noise*noise))
    return mixed*gain, float(achieved), float(gain)


def replay(x, decode, **session_settings):
    events = []
    elapsed = []
    def timed(audio):
        start = perf_counter()
        try:
            return decode(audio)
        finally:
            elapsed.append(perf_counter()-start)

    session = Session(lambda e: events.append(dict(e, at=perf_counter())), decode=timed,
                      **session_settings).start()
    start = perf_counter()
    try:
        for i in range(0, len(x), session.block):
            block = x[i:i+session.block]
            sleep(max(0, start+(i+len(block))/16000-perf_counter()))
            if session.done.is_set() or not session.feed(block):
                break
    finally:
        stop = perf_counter()
        failure = None
        try:
            prediction = session.stop()
        except RuntimeError as exc:
            failure = str(exc)
            prediction = " ".join(session.committed)
    partials = [e["at"]-start for e in events if e["kind"]=="partial" and e["text"] and e["at"]<stop]
    return prediction, dict(inference_calls=len(elapsed), inference_s=sum(elapsed),
                            first_partial_s=partials[0] if partials else None,
                            preview_count=len(partials), intervals_s=np.diff(partials).tolist(),
                            stop_to_final_s=next((e["at"]-stop for e in events if e["kind"]=="final"), None),
                            rejected_frames=session.rejected, peak_blocks=session.peak,
                            capture_s=stop-start, overload="queue full" in (failure or ""), failure=failure)


def main():
    from inference import transcribe, model, torch, MODEL_DIR
    import transformers
    OUT.mkdir(parents=True, exist_ok=True)
    table = pq.read_table(SHARD, columns=["id", "audio", "raw_transcription"])
    rows = np.random.default_rng(SEED).permutation(len(table))[:44].tolist()
    manifest = []
    for i, row in enumerate(rows):
        manifest.append(dict(row=row, sample_id=str(table["id"][row].as_py()),
                             split="test", role="evaluation" if i < 24 else "reserved",
                             source="google/fleurs en_us", revision=REVISION,
                             audio_sha256=hashlib.sha256(table["audio"][row].as_py()["bytes"]).hexdigest()))
    with (OUT/"dataset_manifest.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(manifest[0]))
        writer.writeheader()
        writer.writerows(manifest)

    metadata = dict(revision=REVISION, seed=SEED, population=len(table), os=platform.platform(),
                    cpu=platform.processor(), python=platform.python_version(), torch=torch.__version__,
                    transformers=transformers.__version__, numpy=np.__version__, threads=torch.get_num_threads(),
                    model_sha256=hashlib.file_digest((MODEL_DIR/"model.safetensors").open("rb"), "sha256").hexdigest(),
                    model_dtype=str(model.dtype), decoding="English, 3 beams, 225 max new tokens, no repeated trigrams",
                    incremental="12 s window, 1 s target, RMS 0.008, onset 0.08 s, pause 0.8 s")
    (OUT/"environment.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    predictions = []
    with (OUT/"predictions.jsonl").open("w", encoding="utf-8") as stream:
        for item in manifest[:24]:
            row = item["row"]
            reference = table["raw_transcription"][row].as_py()
            x, rate = sf.read(io.BytesIO(table["audio"][row].as_py()["bytes"]), dtype="float32")
            if rate != 16000 or x.ndim != 1 or not 0 < len(x) <= 480000 or not normalize(reference):
                raise ValueError(f"Unexpected audio or reference at row {row}")
            for name, db in (("clean", None), ("noise20", 20), ("noise10", 10), ("incremental", None)):
                audio, snr, gain = add_noise(x, db, row) if db else (x, None, 1)
                if name == "incremental":
                    prediction, metrics = replay(audio, transcribe, threshold=.008, onset=.08)
                else:
                    start = perf_counter()
                    failure = None
                    try:
                        prediction = transcribe(audio)
                    except Exception as exc:
                        prediction, failure = "", repr(exc)
                    metrics = dict(inference_s=perf_counter()-start, failure=failure)
                record = dict(item, condition=name, reference=reference, prediction=prediction,
                              audio_s=len(x)/rate, achieved_snr_db=snr, gain=gain,
                              **metrics, **errors(reference, prediction))
                predictions.append(record)
                stream.write(json.dumps(record, ensure_ascii=False)+"\n")
                stream.flush()
            print(f"Completed row {row}", flush=True)
    summary = {}
    for condition in ("clean", "noise20", "noise10", "incremental"):
        group = [r for r in predictions if r["condition"] == condition]
        totals = {key: sum(r[key] for r in group) for key in ("words","substitutions","deletions","insertions")}
        summary[condition] = dict(samples=len(group), **totals,
                                  wer=sum(totals[k] for k in ("substitutions","deletions","insertions"))/totals["words"],
                                  failures=sum(bool(r["failure"]) for r in group),
                                  empty_predictions=sum(not normalize(r["prediction"]) for r in group),
                                  median_inference_s=statistics.median(r["inference_s"] for r in group),
                                  rtf=sum(r["inference_s"] for r in group)/sum(r["audio_s"] for r in group))
    (OUT/"summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
