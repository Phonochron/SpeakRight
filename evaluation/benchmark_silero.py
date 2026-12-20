"""Measure Silero development controls and disjoint paired validation."""
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pyarrow.parquet as pq

from app.voice_activity import MODEL, Silero
from evaluation.calibrate_gate import load_audio, summarize
from evaluation.benchmark_recognition import SEED, SHARD, add_noise, errors, replay

OUT = Path("results/technical/phase_3_2")
TECH = OUT.parent
CONFIG = dict(probability=.5, gain=1.0, onset=.08)


def manifest(path):
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def run(stage, items, conditions, decode):
    report = {}
    with (OUT/f"{stage}_predictions.jsonl").open("w", encoding="utf-8") as stream:
        for condition in conditions:
            records = []
            for key, x, reference in items:
                if condition == "batch":
                    clock = perf_counter()
                    try:
                        prediction, failure = decode(x), None
                    except Exception as exc:
                        prediction, failure = "", repr(exc)
                    metrics = dict(inference_calls=1, inference_s=perf_counter()-clock, failure=failure)
                else:
                    vad = Silero(probability=CONFIG["probability"], gain=CONFIG["gain"]) if condition == "silero" else None
                    prediction, metrics = replay(x, decode, vad=vad, threshold=.008, onset=CONFIG["onset"])
                    if vad:
                        metrics.update(vad_s=vad.elapsed, vad_frames=vad.frames)
                row = dict(sample=key, condition=condition, reference=reference, prediction=prediction,
                           audio_s=len(x)/16000, **errors(reference, prediction), **metrics)
                records.append(row)
                stream.write(json.dumps(row, ensure_ascii=False)+"\n")
                stream.flush()
            regular = [r for r in records if r["sample"].isdigit()]
            report[condition] = dict(**summarize(regular), probes=[r for r in records if not r["sample"].isdigit()])
            if condition == "silero":
                report[condition]["vad_ms_per_frame"] = 1000*sum(r["vad_s"] for r in regular)/sum(r["vad_frames"] for r in regular)
            (OUT/f"{stage}_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(stage, condition, report[condition]["wer"], report[condition]["empty"], flush=True)
    return report


def main():
    from inference import transcribe

    OUT.mkdir(parents=True, exist_ok=True)
    old = manifest(TECH/"phase_3"/"dataset_manifest.csv")
    dev = [int(r["row"]) for r in old if r["role"] == "reserved"]
    excluded = old + manifest(TECH/"phase_3_1"/"evaluation_manifest.csv")
    blocked = {int(r["row"]) for r in excluded}
    hashes = {r["audio_sha256"] for r in excluded}
    table = pq.read_table(SHARD, columns=["audio", "raw_transcription", "id"])
    def item(row):
        return str(row), load_audio(table, row), table["raw_transcription"][row].as_py()

    items = [item(i) for i in dev]
    noise = np.random.default_rng(SEED).normal(0, .0015, 32000).astype(np.float32)
    speech = items[0]
    noisy, _, _ = add_noise(speech[1], 10, dev[0])
    probes = [("silence", np.zeros(32000, np.float32), ""), ("noise", noise, ""),
              ("quiet", speech[1]*.35, speech[2]), ("noisy", noisy, speech[2])]
    # Includes the original human prosody and an added inter-utterance pause.
    probes.append(("pause", np.concatenate((speech[1], np.zeros(16000, np.float32), items[1][1])),
                   speech[2]+" "+items[1][2]))
    report = run("development", items+probes, ("rms", "silero"), transcribe)
    vad = report["silero"]
    if vad["detected"] < 19 or vad["empty"] > 1 or any(
        r["inference_calls"] for r in vad["probes"] if not r["reference"]
    ):
        raise RuntimeError("Silero failed the development promotion gate")
    frozen = dict(**CONFIG, model_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest())
    (OUT/"frozen.json").write_text(json.dumps(frozen, indent=2), encoding="utf-8")
    fresh = []
    with (OUT/"evaluation_manifest.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("row", "sample_id", "audio_sha256"))
        for row in np.random.default_rng(SEED+2).permutation(len(table)):
            row = int(row)
            if row in blocked:
                continue
            digest = hashlib.sha256(table["audio"][row].as_py()["bytes"]).hexdigest()
            if digest in hashes:
                continue
            hashes.add(digest)
            fresh.append(row)
            writer.writerow((row, table["id"][row].as_py(), digest))
            if len(fresh) == 24:
                break
    if len(fresh) != 24:
        raise RuntimeError("Insufficient unseen audio")
    run("evaluation", [item(i) for i in fresh], ("batch", "rms", "silero"), transcribe)


if __name__ == "__main__":
    main()
