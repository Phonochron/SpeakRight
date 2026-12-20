"""Calibrate on reserved FLEURS rows, then validate a frozen threshold."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from evaluation.benchmark_recognition import OUT as BASE, SEED, SHARD, add_noise, errors, replay

OUT = Path("results/technical/phase_3_1")
ORIGINAL = .008
CANDIDATES = (ORIGINAL, .002, .001)


def load_audio(table, row):
    wave, rate = sf.read(io.BytesIO(table["audio"][row].as_py()["bytes"]), dtype="float32")
    if rate != 16000 or wave.ndim != 1 or not 0 < len(wave) <= 480000:
        raise ValueError(f"Invalid audio row {row}")
    return wave


def levels(wave):
    return np.array([np.sqrt(np.mean(wave[i:i+800]**2)) for i in range(0, len(wave), 800)])


def longest(level, threshold):
    maximum = run = 0
    for value in level:
        run = run+1 if value > threshold else 0
        maximum = max(maximum, run)
    return maximum


def save(name, data):
    (OUT/name).write_text(json.dumps(data, indent=2), encoding="utf-8")


def summarize(records):
    totals = {key: sum(r[key] for r in records)
              for key in ("words", "substitutions", "deletions", "insertions")}
    timing = {}
    for key in ("first_partial_s", "stop_to_final_s", "inference_s"):
        values = [r[key] for r in records if r.get(key) is not None]
        timing[key] = dict(n=len(values), median=median(values), min=min(values), max=max(values)) if values else None
    return dict(n=len(records), **totals,
                wer=sum(totals[k] for k in ("substitutions", "deletions", "insertions"))/totals["words"],
                empty=sum(not r["prediction"].strip() for r in records),
                detected=sum(bool(r["inference_calls"]) for r in records),
                inference_calls=sum(r["inference_calls"] for r in records),
                rejected_frames=sum(r.get("rejected_frames", 0) for r in records),
                overloads=sum(r.get("overload", False) for r in records),
                failures=sum(bool(r.get("failure")) for r in records), timing=timing)


def main(stage):
    from inference import transcribe
    table = pq.read_table(SHARD, columns=["id", "audio", "raw_transcription"])
    with (BASE/"dataset_manifest.csv").open(encoding="utf-8") as stream:
        used = list(csv.DictReader(stream))
    excluded = {int(item["row"]) for item in used}
    dev = [int(item["row"]) for item in used if item["role"] == "reserved"]
    OUT.mkdir(parents=True, exist_ok=True)
    speech = [(str(i), load_audio(table, i), table["raw_transcription"][i].as_py()) for i in dev]
    if stage == "development":
        chosen = dev
        conditions = CANDIDATES
        noise = np.random.default_rng(SEED).standard_normal(32000).astype(np.float32)
        speech.extend([("noise20", add_noise(speech[0][1], 20, dev[0])[0], speech[0][2]),
                       ("quiet", speech[-1][1]*.35, speech[-1][2]),
                       ("pause", np.insert(speech[1][1], len(speech[1][1])//2, np.zeros(16000, np.float32)),
                        speech[1][2])])
        controls = [("digital", np.zeros(32000, np.float32), ""),
                    ("noise_00015", noise*(.00015/np.sqrt(np.mean(noise**2))), ""),
                    ("noise_0005", noise*(.0005/np.sqrt(np.mean(noise**2))), ""),
                    ("noise_0015", noise*(.0015/np.sqrt(np.mean(noise**2))), "")]
        speech.extend(controls)
    else:
        frozen = json.loads((OUT/"frozen.json").read_text())
        chosen = [int(i) for i in np.random.default_rng(SEED+1).permutation(len(table))
                  if i not in excluded][:24]
        speech = [(str(i), load_audio(table, i), table["raw_transcription"][i].as_py()) for i in chosen]
        conditions = ("batch", ORIGINAL, frozen["threshold"])
    with (OUT/f"{stage}_manifest.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("row", "id", "audio_sha256"))
        writer.writerows((i, table["id"][i].as_py(),
                          hashlib.sha256(table["audio"][i].as_py()["bytes"]).hexdigest())
                         for i in chosen)
    report = {}
    name = "calibration_predictions.jsonl" if stage == "development" else "predictions.jsonl"
    with (OUT/name).open("w", encoding="utf-8") as stream:
        for setting in conditions:
            records, control_results, variants = [], [], []
            for label, wave, reference in speech:
                rms = levels(wave)
                if setting == "batch":
                    start = perf_counter()
                    failure = None
                    try:
                        prediction = transcribe(wave)
                    except Exception as exc:
                        prediction, failure = "", repr(exc)
                    metrics = dict(inference_calls=1, inference_s=perf_counter()-start, failure=failure)
                else:
                    prediction, metrics = replay(wave, transcribe, threshold=setting)
                record = dict(sample=label, setting=setting, reference=reference, prediction=prediction,
                              duration_s=len(wave)/16000, frame_s=.05,
                              peak=float(np.max(np.abs(wave))),
                              rms_percentiles=np.percentile(rms, [10, 50, 90, 100]).tolist(),
                              longest_above_s=None if setting=="batch" else .05*longest(rms, setting),
                              **metrics, **errors(reference, prediction))
                (records if label.isdigit() else variants if reference else control_results).append(record)
                stream.write(json.dumps(record, ensure_ascii=False)+"\n")
                stream.flush()
            report[str(setting)] = dict(**summarize(records), variants=variants, controls=control_results)
            save("calibration_results.json" if stage=="development" else "summary.json", report)
            print(setting, report[str(setting)]["wer"], report[str(setting)]["empty"], flush=True)
    if stage == "development":
        eligible = [setting for setting in CANDIDATES if all(
            not r["prediction"] and not r["failure"]
            for r in report[str(setting)]["controls"] if r["sample"]!="noise_0015")]
        if not eligible:
            raise RuntimeError("No candidate passed low-noise controls")
        best = min(eligible, key=lambda v: (report[str(v)]["empty"], report[str(v)]["wer"], -v))
        save("frozen.json", dict(threshold=best, onset=.08, selected_by="low-noise controls, empty count, WER, higher threshold"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("development", "evaluation"))
    main(parser.parse_args().stage)
