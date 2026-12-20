"""SpeakRight desktop entry point. Run with python -m app.main."""
import json
from pathlib import Path
from queue import SimpleQueue
from threading import Event, Thread
from time import perf_counter
import tkinter as tk
import numpy as np
from . import desktop_ui as ui

from .streaming_engine import microphone

RESULTS = Path(__file__).resolve().parents[1] / "results" / "technical"
IDLE, INITIALIZING, LISTENING, FINALIZING, ERROR = (
    "IDLE", "INITIALIZING", "LISTENING", "FINALIZING", "ERROR"
)


def devices():
    import sounddevice as sd
    hosts = sd.query_hostapis()
    inputs = {}
    for i, device in enumerate(sd.query_devices()):
        if device["max_input_channels"]:
            name = device["name"]
            if name in inputs:
                name = f"{name} ({hosts[device['hostapi']]['name']})"
            if name in inputs:
                name = f"{name} {i}"
            inputs[name] = i
    return inputs


def run_session(open_source, device, send, stop):
    """Own the session through cleanup. Never touch Tk from this thread."""
    session = None
    try:
        if open_source is microphone:
            from inference import transcribe
            if stop.is_set():
                return
            send(dict(kind="opening_input"))
            session = microphone(send, device, decode=transcribe)
        else:
            session = open_source(send, device)
        start = perf_counter()
        if not session.done.is_set():
            send(dict(kind="started", at=start))
        previous = None
        while not session.done.is_set() and not stop.wait(.04):
            block = session.latest_block
            if block is not None and block is not previous:
                previous = block
                data = block.astype(np.float32, copy=False)
                rms = float(np.sqrt(np.mean(data ** 2)))
                if block.dtype == np.int16:
                    rms /= 32768
                peak = float(np.max(np.abs(data))) / (32768 if block.dtype == np.int16 else 1)
                send(dict(kind="level", value=min(1., (rms * 5) ** .5), rms=rms, peak=peak))
        if session.error:
            send(dict(kind="error", text=session.error))
        session.stop()
    except Exception as exc:
        send(dict(kind="error", text=str(exc) or type(exc).__name__))
    finally:
        send(dict(kind="closed", rejected=session.rejected if session else None,
                  peak=session.peak if session else None))


class App:
    def __init__(self, root, source=microphone, inputs=devices, results=RESULTS):
        self.root, self.source, self.results = root, source, results
        self.events = SimpleQueue()
        self.generation = 0
        self.closing = False
        self.state = IDLE
        self.controller = None
        self.copy_timer = None
        root.title("SpeakRight")
        self.build_interface()
        self.inputs = {}
        self.clear()
        try:
            self.inputs = inputs()
            if not self.inputs:
                raise RuntimeError("No input devices found. Connect a microphone and reopen SpeakRight.")
            self.selector.configure(values=list(self.inputs))
            self.selector.current(0)
            self.show(IDLE)
        except Exception as exc:
            self.show(ERROR, "Microphone unavailable")
            self.message.configure(text=str(exc))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(30, self.poll)

    def build_interface(self):
        ui.build(self)

    def show(self, state, detail=""):
        self.state = state
        free = state in (IDLE, ERROR)
        status = {
            IDLE: "Ready" if self.final_at is None else "Finished",
            INITIALIZING: "Getting ready…",
            LISTENING: "Listening",
            FINALIZING: "Finishing…",
            ERROR: "Needs attention",
        }
        self.status.configure(text=status[state], foreground=ui.INK if state == IDLE else ui.RED)
        self.detail.configure(text=detail)
        self.ribbon.state = state
        if state != LISTENING:
            self.ribbon.peak = 0
        if self.value(self.text) or self.value(self.preview):
            self.hint.place_forget()
        else:
            self.hint.configure(text={
                IDLE: ("We didn’t hear any speech. Try moving closer to the microphone."
                       if self.final_at is not None else
                       "Choose your microphone and start recording.\nSpeak in English and follow along here."),
                LISTENING: "Go ahead and speak in English.",
                INITIALIZING: "Wait until you see Listening to start speaking.",
                FINALIZING: "Checking for any remaining speech…",
                ERROR: "Your transcript will appear here when you try again.",
            }[state])
            self.hint.place(x=0, y=0)
        self.selector.configure(state="readonly" if free else "disabled")
        self.start_button.configure(state="normal" if free and self.inputs else "disabled")
        self.stop_button.configure(state="normal" if state == LISTENING else "disabled")
        self.clear_button.configure(state="normal" if free and self.inputs else "disabled")
        self.copy_button.configure(state="normal" if self.value(self.text) else "disabled")

    @staticmethod
    def value(widget):
        return widget.get("1.0", "end-1c")

    @staticmethod
    def write(widget, text, append=False):
        widget.configure(state="normal")
        if not append:
            widget.delete("1.0", "end")
        widget.insert("end", text)
        widget.see("end")
        widget.configure(state="disabled")

    def clear(self):
        if self.state not in (IDLE, ERROR):
            return
        self.reset_copy()
        for widget in (self.text, self.preview):
            self.write(widget, "")
        self.heading.configure(text="Transcript")
        self.message.configure(text="")
        self.clock.configure(text="00:00")
        self.timing.configure(text="")
        self.started = self.stopped = self.final_at = None
        self.partials, self.calls = [], []
        self.failure = None
        self.show(IDLE)

    def reset_copy(self):
        if self.copy_timer is not None:
            self.root.after_cancel(self.copy_timer)
            self.copy_timer = None
        self.copy_button.configure(text="Copy")

    def copy(self):
        if self.value(self.text):
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(self.value(self.text))
                self.reset_copy()
                self.copy_button.configure(text="Copied")
                self.copy_timer = self.root.after(1300, self.reset_copy)
            except tk.TclError as exc:
                self.message.configure(text=f"Clipboard unavailable. {exc}")

    def start(self):
        if self.state not in (IDLE, ERROR) or not self.inputs or self.closing:
            return
        self.clear()
        self.generation += 1
        token, events = self.generation, self.events
        self.cancel = Event()
        self.show(INITIALIZING, "Loading the speech model. The timer starts when the microphone is ready.")
        self.controller = Thread(target=run_session, args=(
            self.source, self.inputs[self.selector.get()],
            lambda event: events.put((token, event)), self.cancel))
        self.controller.start()

    def stop(self):
        if self.state == LISTENING:
            self.stopped = perf_counter()
            self.cancel.set()
            self.show(FINALIZING, "Finishing your transcript…")

    def close(self):
        self.closing = True
        self.reset_copy()
        if self.state == INITIALIZING:
            self.cancel.set()
            self.show(FINALIZING, "Closing SpeakRight…")
        self.stop()

    def handle(self, event):
        kind = event["kind"]
        if "inference_s" in event:
            self.calls.append(event["inference_s"])
        if kind == "opening_input":
            if self.state == INITIALIZING:
                self.show(INITIALIZING, "Opening your microphone…")
        elif kind == "level":
            self.ribbon.peak = event["value"]
        elif kind == "started":
            self.started = event["at"]
            if not self.closing:
                self.show(LISTENING, "Recording in English")
        elif kind == "partial":
            self.hint.place_forget()
            self.write(self.preview, event["text"])
            if self.state == LISTENING and event["text"]:
                self.partials.append(perf_counter() - self.started)
        elif kind in ("commit", "final"):
            self.write(self.preview, "")
            if kind == "commit":
                if event["text"]:
                    space = " " if self.value(self.text) else ""
                    self.write(self.text, space + event["text"], append=True)
            else:
                self.write(self.text, event["text"])
                self.heading.configure(text="Final transcript")
                self.final_at = perf_counter()
            self.show(self.state, "Recording in English" if self.state == LISTENING else "")
        elif kind == "error":
            self.failure = event["text"]
            self.message.configure(text=f"Check your microphone and try again. {self.failure}"
                                   if not self.started else self.failure)
            self.show(FINALIZING, "Closing the recording…")
        elif kind == "closed":
            self.generation += 1
            if self.failure:
                self.show(ERROR, "Recording stopped early." if self.started else "Recording couldn’t start.")
            else:
                self.show(IDLE)
            if self.started is not None:
                self.save(event)

    def measurement_context(self):
        return {"source": "microphone" if self.source is microphone else "replay"}

    def save(self, event):
        end = self.stopped or perf_counter()
        metrics = dict(**self.measurement_context(), duration_s=end-self.started, partials_s=self.partials,
                       first_partial_s=self.partials[0] if self.partials else None,
                       intervals_s=[b-a for a, b in zip(self.partials, self.partials[1:])],
                       stop_to_final_s=self.final_at-self.stopped if self.final_at and self.stopped else None,
                       inference_s=self.calls, rejected_frames=event["rejected"],
                       peak_blocks=event["peak"], incomplete=bool(self.failure),
                       overload=any(s in (self.failure or "").lower() for s in ("queue full", "overflow")))
        try:
            self.results.mkdir(parents=True, exist_ok=True)
            path = self.results / f"phase_2_{metrics['source']}.json"
            path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        except OSError as exc:
            self.message.configure(text=f"{self.failure or ''} Could not save timing data. {exc}")

    def poll(self):
        while not self.events.empty():
            token, event = self.events.get_nowait()
            if token == self.generation:
                self.handle(event)
        if self.started is not None and (self.state == LISTENING or self.stopped is not None):
            elapsed = (self.stopped or perf_counter()) - self.started
            first = f"First words in {self.partials[0]:.2f} s" if self.partials else ""
            self.clock.configure(text=f"{int(elapsed)//60:02d}:{int(elapsed)%60:02d}")
            self.timing.configure(text=first)
        if self.closing and (not self.controller or not self.controller.is_alive()) and self.events.empty():
            self.root.destroy()
        else:
            self.root.after(30, self.poll)


if __name__ == "__main__":
    ui.enable_high_dpi()
    window = tk.Tk()
    App(window)
    window.mainloop()
