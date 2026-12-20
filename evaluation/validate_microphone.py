"""Guided physical microphone regression, saving metrics but no audio or words."""
import argparse
import json

from app.main import App, ERROR, FINALIZING, IDLE, LISTENING, microphone, tk, ui
from evaluation.calibrate_gate import OUT

TRIALS = (
    ("silence10", 10, "Stay silent"),
    ("silence30", 30, "Stay silent"),
    ("normal", 15, "Speak normally in English"),
    ("quiet", 15, "Speak softly in English"),
    ("pauses", 20, "Speak, pause for two seconds, then continue"),
    ("tail", 22, "Speak for 12 seconds, then stay silent"),
    ("long", 36, "Keep speaking in English until the timer reaches 36 seconds"),
)


def main(silero=False):
    if silero:
        from app.voice_activity import Silero
        from evaluation.benchmark_silero import OUT as output
    else:
        output = OUT
    frozen = json.loads((output/"frozen.json").read_text())
    folder = output/"physical"
    from inference import transcribe

    ui.enable_high_dpi()
    root = tk.Tk()
    def source(emit, device):
        settings = (dict(vad=Silero(frozen["probability"], frozen["gain"]), onset=frozen["onset"])
                    if silero else dict(threshold=frozen["threshold"]))
        return microphone(emit, device, decode=transcribe, **settings)

    app = App(root, source=source, results=folder)
    import sounddevice as sd
    default_input = sd.default.device[0]
    for name, index in app.inputs.items():
        if index == default_input:
            app.selector.set(name)
            break
    results = []
    original_save = app.save
    original_handle = app.handle
    current = 0
    previews = set()

    def handle(event):
        if event["kind"] == "partial" and event["text"]:
            previews.add(event["text"])
        original_handle(event)

    def save(event):
        original_save(event)
        p = folder/"phase_2_replay.json"
        data = json.loads(p.read_text())
        p.unlink()
        data.update(source="physical_microphone", trial=TRIALS[current][0],
                    configuration=frozen, distinct_previews=len(previews),
                    final_chars=len(app.value(app.text)), clean_start=clean_start,
                    input_device=app.selector.get())
        results.append(data)
        (folder/"observations.json").write_text(json.dumps(results, indent=2))
        print(data["trial"], data["final_chars"], len(data["partials_s"]), flush=True)

    def prepare():
        nonlocal current
        if current == len(TRIALS):
            root.title("SpeakRight | Trials complete")
            app.close()
            return
        name, seconds, instruction = TRIALS[current]
        root.title(f"SpeakRight | {current+1}/7 | {instruction} ({seconds}s)")
        root.after(5000, run)

    def run():
        nonlocal clean_start
        if not app.inputs:
            print("Physical input unavailable", flush=True)
            app.close()
            return
        previews.clear()
        app.start()
        clean_start = not app.value(app.text) and not app.value(app.preview)
        def monitor():
            if app.state == LISTENING:
                root.after(TRIALS[current][1]*1000, app.stop)
                root.after(TRIALS[current][1]*1000+200, done)
            elif app.state == ERROR:
                print(app.message.cget("text"), flush=True)
                app.close()
            else:
                root.after(100, monitor)
        monitor()

    def done():
        nonlocal current
        if app.state == FINALIZING:
            root.after(100, done)
        elif app.state == IDLE:
            current += 1
            prepare()
        else:
            print(app.message.cget("text"), flush=True)
            app.close()

    clean_start = False
    app.handle = handle
    app.save = save
    root.after(500, prepare)
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--silero", action="store_true")
    main(parser.parse_args().silero)
