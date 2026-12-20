"""SpeakRight Studio. Run with python -m app.studio."""
from collections import deque
from pathlib import Path

from . import studio_dialogs, studio_ui as view, ui
from .main import App, ERROR, IDLE, INITIALIZING, LISTENING, tk
from .rehearsal import prepare_decoder
from .streaming import microphone
from .vad import Silero

LOCAL = Path(__file__).resolve().parents[1] / ".studio-local"


class Studio(App):
    def __init__(self, root, source=None, **options):
        self.injected_source = source
        self.script = ""
        self.take_script = ""
        self.terms = ()
        self.original = ""
        self.activity = deque(maxlen=150)
        self.rms_samples = deque(maxlen=40)
        self.review_duration = 0
        self.paint_timer = None
        self.painted_signal = None
        super().__init__(root, source=source, results=options.pop("results", LOCAL), **options)
        self.root.title("SpeakRight Studio")
        self.root.bind("<Control-Return>", self.toggle)
        if source is None and self.inputs:
            import sounddevice as sd
            for name, index in self.inputs.items():
                if index == sd.default.device[0]:
                    self.selector.set(name)
                    break
        self.paint_timer = self.root.after(100, self.paint_activity)

    def build_interface(self):
        view.build(self)

    def update_brief(self, event=None):
        bits = ["Script ready" if self.script.strip() else "Free rehearsal"]
        if self.terms:
            bits.append(f"{len(self.terms)} vocabulary hints")
        bits.append(self.profile.get())
        self.brief.configure(text="  ·  ".join(bits))

    def show(self, state, detail=""):
        super().show(state, detail)
        idle = state in (IDLE, ERROR)
        stage = ("Review" if self.original else "Prepare") if idle else "Record"
        for title, label in self.stages.items():
            label.configure(fg=view.INK if title == stage else view.SOFT,
                            bg="#d8e6cd" if title == stage else view.PAPER)
        self.status.configure(fg=view.RED if state == LISTENING else view.LIGHT)
        self.start_button.configure(text="Start new take" if self.original and idle else "Start recording")
        self.clear_button.configure(state="normal" if idle and self.original else "disabled")
        self.setup_button.configure(state="normal" if idle else "disabled")
        self.profile.configure(state="readonly" if idle else "disabled")
        self.review_button.configure(state="normal" if idle and self.original else "disabled")

    def clear(self):
        if self.state not in (IDLE, ERROR):
            return
        self.original = ""
        self.review_duration = 0
        self.activity.clear()
        self.rms_samples.clear()
        self.signal.configure(text="Mic signal")
        super().clear()

    def start(self):
        if self.state not in (IDLE, ERROR) or not self.inputs or self.closing:
            return
        if self.injected_source is None:
            terms = self.terms
            use_vad = self.profile.get() == "Silero VAD"

            def source(emit, device):
                decode = prepare_decoder(terms)
                if self.cancel.is_set():
                    raise RuntimeError("Recording was cancelled")
                emit(dict(kind="opening_input"))
                return microphone(emit, device, decode=decode, vad=Silero() if use_vad else None)
            self.source = source
        super().start()
        self.take_script = self.script

    def measurement_context(self):
        if self.injected_source is not None:
            return {"source": "replay"}
        return {"source": "microphone", "speech_detection": self.profile.get(),
                "vocabulary_hint_count": len(self.terms)}

    def toggle(self, event=None):
        if self.root.grab_current() is not None:
            return
        if self.state == LISTENING:
            self.stop()
        else:
            self.start()

    def close(self):
        if self.paint_timer is not None:
            self.root.after_cancel(self.paint_timer)
            self.paint_timer = None
        super().close()

    def handle(self, event):
        kind = event["kind"]
        if kind == "level":
            rms = event.get("rms", 0.)
            self.activity.append((rms, event.get("peak", 0.) >= .99))
            self.rms_samples.append(rms)
        elif kind == "final":
            self.original = event["text"]
            if self.started is not None and self.stopped is not None:
                self.review_duration = self.stopped - self.started
        super().handle(event)

    def paint_activity(self):
        if self.state == LISTENING and self.rms_samples:
            recent = list(self.activity)[-15:]
            if any(clip for _, clip in recent):
                status = "Peak is clipping"
            elif len(self.rms_samples) >= 35 and max(self.rms_samples) < .003:
                status = "Low input level"
            else:
                status = "Mic input active"
            self.signal.configure(text=status)
        elif self.state != LISTENING:
            self.signal.configure(text="Last session signal" if self.activity else "Mic signal")
        canvas = self.tape
        width, height = canvas.winfo_width(), canvas.winfo_height()
        signal = width, height, tuple(self.activity)
        if self.painted_signal != signal:
            self.painted_signal = signal
            canvas.delete("signal")
            center = height / 2
            canvas.create_line(0, center, width, center, fill="#52605a", tags="signal")
            for i, (rms, clipped) in enumerate(self.activity):
                x = width * (150-len(self.activity)+i) / 150
                size = min(center-2, max(1, (rms*16)**.5*center))
                canvas.create_line(x, center-size, x, center+size,
                                   fill=view.RED if clipped else view.SIGNAL, tags="signal")
        if not self.closing:
            self.paint_timer = self.root.after(100, self.paint_activity)

    def setup(self):
        studio_dialogs.setup(self)

    def review(self):
        studio_dialogs.review(self)


if __name__ == "__main__":
    ui.enable_high_dpi()
    window = tk.Tk()
    Studio(window)
    window.mainloop()
