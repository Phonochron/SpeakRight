"""Offline integration check and wall-clock replay of the Phase 0 fixture."""
import hashlib
import json
import platform
from pathlib import Path
from time import perf_counter, sleep

import soundfile as sf
import numpy as np
import sounddevice
import soxr
import torch
import transformers

from app.streaming_engine import Session
from inference import transcribe, model


def replay(x, window, update):
    events = []
    calls = []
    def measured(audio):
        before = session.accepted
        text = transcribe(audio)
        calls.append(session.accepted - before)
        return text

    def record(event):
        events.append(dict(event, at_s=perf_counter() - start, fed=session.accepted))

    session = Session(record, measured, window=window, update=update)
    start = perf_counter()
    session.start()
    try:
        for i in range(0, len(x), session.block):
            block = x[i:i+session.block]
            sleep(max(0, start + (i + len(block)) / session.rate - perf_counter()))
            if session.done.is_set() or not session.feed(block):
                break
    finally:
        stop = perf_counter() - start
        try:
            session.stop()
        except RuntimeError as exc:
            print(exc)
    partials = [e for e in events if e["kind"] == "partial" and e["text"]
                and e["at_s"] < stop]
    times = [e["at_s"] for e in partials]
    return dict(window_s=window, update_s=update, events=events, stop_s=stop,
                first_partial_s=times[0] if times else None,
                intervals_s=np.diff(times).tolist(), peak_blocks=session.peak,
                accepted_frames=session.accepted, rejected_frames=session.rejected,
                error=session.error, stop_to_final_s=events[-1]["at_s"] - stop,
                frames_fed_during_calls=calls,
                changed=len({e["text"] for e in partials}) > 1)


if __name__ == "__main__":
    fixture = Path(".venv/audit.wav")
    x, rate = sf.read(fixture, dtype="float32")
    assert rate == 16000 and model.device.type == "cpu" and model.dtype == torch.float32
    start = perf_counter()
    prediction = transcribe(x)
    duration = perf_counter()-start
    start = perf_counter()
    warm = transcribe(x)
    warm_duration = perf_counter()-start
    result = dict(platform=platform.platform(), cpu=platform.processor(),
                  python=platform.python_version(), threads=torch.get_num_threads(),
                  versions={m.__name__: m.__version__ for m in
                            (torch, transformers, np, sf, sounddevice, soxr)},
                  sha256=hashlib.sha256(fixture.read_bytes()).hexdigest(),
                  baseline=dict(audio_s=len(x)/rate, text=prediction,
                                inference_s=duration, warm_s=warm_duration, warm_text=warm))
    speech = np.tile(x, 2)
    result["audio_s"] = len(speech)/rate
    result["runs"] = [replay(speech, w, u) for w, u in [(12, 1), (6, 1.5)]]
    path = Path("results/technical/phase_1.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    assert prediction == "Good morning everyone. Today we will discuss speech recognition."
    for run in result["runs"]:
        assert max(run["frames_fed_during_calls"]) > 0
        assert run["changed"] and not run["error"] and run["accepted_frames"] == len(speech)
        assert run["events"][-1]["kind"] == "final" and run["events"][-1]["text"]
