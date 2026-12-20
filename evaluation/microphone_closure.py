"""Manually paced live trials. Persist statistics only."""
import json
from pathlib import Path

import numpy as np
import sounddevice as sd

from app.main import App, IDLE, LISTENING, tk, ui
from app.streaming_engine import microphone
from app.voice_activity import Silero

OUT = Path("results/technical/phase_3_2/closure")
TRIALS = [
    ("voice_check", 15, "Speak normally in English"),
    ("silence10", 10, "Stay silent"),
    ("silence30", 30, "Stay silent"),
    ("quiet", 15, "Speak softly in English"),
    ("pauses", 20, "Speak, pause for two seconds, then continue"),
    ("long", 36, "Keep speaking in English"),
    ("silence_repeat", 10, "Stay silent again"),
    ("normal_repeat", 15, "Speak normally on a different topic"),
]


def stats(audio):
    return dict(samples=len(audio), peak=float(np.max(np.abs(audio))),
                rms=float(np.sqrt(np.mean(audio**2))))


class Diagnostic(Silero):
    def __init__(self):
        super().__init__()
        self.observations = []

    def __call__(self, frame):
        score = self.score(frame)
        accepted = score >= self.probability
        self.observations.append(dict(**stats(frame), probability=score, accepted=accepted))
        return accepted


def main():
    from inference import transcribe

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT/"trials.jsonl"
    trial = 0
    observed = dict()
    previews = set()
    ui.enable_high_dpi()
    root = tk.Tk()

    def source(emit, device):
        info = sd.query_devices(device)
        vad, windows = Diagnostic(), []
        def decode(audio):
            windows.append(stats(audio))
            return transcribe(audio)
        session = microphone(emit, device, decode=decode, vad=vad)
        observed.update(device=info["name"], device_index=device, sample_rate=session.rate,
                        input_channels=1, input_dtype="float32", window_calls=windows,
                        vad_frames=vad.observations, session=session)
        return session

    app = App(root, source=source, results=OUT)
    for name, index in app.inputs.items():
        if index == sd.default.device[0]:
            app.selector.set(name)
            break
    handle, save = app.handle, app.save

    def prompt():
        name, duration, instruction = TRIALS[trial]
        root.title(f"SpeakRight | {trial+1}/{len(TRIALS)} | {instruction} ({duration}s)")
        app.detail.configure(text=f"{instruction}. Click Start recording when ready.")

    def event(data):
        handle(data)
        if data["kind"] == "started" and app.state == LISTENING:
            app.detail.configure(text=TRIALS[trial][2])
            generation = app.generation
            root.after(TRIALS[trial][1]*1000, lambda: app.stop() if app.generation == generation else None)
        elif data["kind"] == "partial" and data["text"]:
            previews.add(data["text"])

    def persist(event):
        nonlocal trial
        save(event)
        meta = OUT/"phase_2_replay.json"
        metrics = json.loads(meta.read_text())
        meta.unlink()
        session = observed.pop("session")
        metrics.update(observed, trial=TRIALS[trial][0], source="physical_microphone",
                       accepted_samples=session.accepted, clean_start=clean_start,
                       distinct_previews=len(previews), final_chars=len(app.value(app.text)))
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(metrics)+"\n")
        print(metrics["trial"], metrics["final_chars"], metrics["distinct_previews"], flush=True)
        if not metrics["incomplete"]:
            trial += 1
        if trial < len(TRIALS):
            prompt()
        else:
            root.title("SpeakRight | All diagnostic trials saved")
            app.start_button.configure(state="disabled")

    start = app.start
    clean_start = False
    def begin():
        nonlocal clean_start
        if trial >= len(TRIALS):
            return
        previews.clear()
        start()
        clean_start = not app.value(app.text) and not app.value(app.preview)

    app.start_button.configure(command=begin)
    app.handle, app.save = event, persist
    if app.state == IDLE:
        prompt()
    root.lift()
    root.mainloop()


if __name__ == "__main__":
    main()
