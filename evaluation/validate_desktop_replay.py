"""Exercise the visible desktop with paced synthetic audio and local Whisper."""
import json
import tkinter as tk
from time import perf_counter

import numpy as np
import soundfile as sf

from app.main import App, ERROR, IDLE, LISTENING, RESULTS
from app.streaming_engine import Session
from app.desktop_ui import enable_high_dpi


def main():
    audio, rate = sf.read(".venv/audit.wav", dtype="float32")
    audio = np.tile(audio, 4)
    enable_high_dpi()
    root = tk.Tk()
    session = None

    def replay(send, device):
        nonlocal session
        session = Session(send, rate=rate).start()
        return session

    app = App(root, replay, lambda: {"Synthetic replay (no microphone)": 0})
    observations = []
    ticks = []
    offset = 0
    finished = False
    start = perf_counter()

    def tick():
        nonlocal offset, finished
        now = perf_counter()
        ticks.append(now - start)
        if app.state == ERROR or now - start > 240:
            print(app.message.cget("text") or "Replay timed out")
            app.close()
            return
        if app.state == LISTENING:
            elapsed = now - app.started
            preview = app.value(app.preview)
            committed = app.value(app.text)
            if preview and (not observations or observations[-1]["preview"] != preview):
                observations.append(dict(at_s=elapsed, preview=preview, committed=committed,
                                         mapped=bool(app.preview.winfo_ismapped()), frames=offset))
            while offset < len(audio):
                block = audio[offset:offset+session.block]
                if (offset + len(block))/rate > elapsed:
                    break
                if not session.feed(block):
                    break
                offset += len(block)
            if offset == len(audio):
                app.stop_button.invoke()
        elif app.state == IDLE:
            finished = True
            output = dict(partials=observations, final=app.value(app.text),
                          heading=app.heading.cget("text"), frames=offset,
                          largest_tick_gap_s=max(np.diff(ticks)), ticks=len(ticks),
                          worker_released=not session.worker.is_alive(),
                          geometry=root.winfo_geometry())
            (RESULTS / "phase_2_ui.json").write_text(json.dumps(output, indent=2))
            app.close()
            return
        root.after(15, tick)

    root.after(300, app.start_button.invoke)
    root.after(350, tick)
    root.mainloop()
    assert finished and not app.controller.is_alive()
    assert output_text() and app.final_at is not None
    assert len(observations) >= 2 and all(o["mapped"] for o in observations)
    assert len({o["preview"].lower().strip(".,!") for o in observations}) > 1
    assert offset == len(audio) and not session.worker.is_alive()
    assert app.final_at >= app.stopped and app.partials[0] < len(audio)/rate


def output_text():
    evidence = json.loads((RESULTS / "phase_2_ui.json").read_text())
    return evidence["heading"] == "Final transcript" and evidence["final"]


if __name__ == "__main__":
    main()
