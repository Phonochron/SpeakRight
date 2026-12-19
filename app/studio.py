"""SpeakRight Studio. Run with python -m app.studio."""
from collections import Counter, deque
from pathlib import Path
from tkinter import filedialog, ttk

from . import ui
from .main import App, ERROR, IDLE, INITIALIZING, LISTENING, tk
from .rehearsal import MAX_SCRIPT_WORDS, compare, prepare_decoder, vocabulary, words
from .streaming import microphone
from .vad import Silero

LOCAL = Path(__file__).resolve().parents[1] / ".studio-local"


class Studio(App):
    def __init__(self, root, source=None, **options):
        self.injected_source = source
        self.script = ""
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
        ui.build(self, self.build_studio)

    def build_studio(self, header, left, paper, tools):
        ui.label(header, "Studio", 12, ui.RED, True).pack(side="left", padx=12)
        rail = ui.row(paper, before=tools, pady=(0, 11))
        self.stages = {}
        for title in ("Prepare", "Record", "Review"):
            item = ui.label(rail, title, 10, ui.SOFT, True)
            item.pack(side="left", padx=(0, 14))
            self.stages[title] = item
        self.setup_button = ttk.Button(rail, text="Practice setup", style="Quiet.TButton", command=self.setup)
        self.setup_button.pack(side="right")
        self.brief = ui.label(paper, "", 10, ui.SOFT)
        self.brief.pack(fill="x", before=tools, pady=(0, 10))
        self.brief.bind("<Configure>", lambda e: self.brief.configure(wraplength=max(1,e.width-2)))
        self.review_button = ttk.Button(tools, text="Review", style="Quiet.TButton", command=self.review)
        self.review_button.pack(side="right")
        transport = self.start_button.master
        indicator = ui.row(left, before=transport, pady=(0, 4))
        self.signal = ui.label(indicator, "Mic signal", 10, ui.SOFT)
        self.signal.pack(side="left")
        self.tape = tk.Canvas(left, height=26, width=1, bg=ui.INK, highlightthickness=0)
        self.tape.pack(fill="x", before=transport, pady=(0, 11))
        self.profile = ttk.Combobox(left, state="readonly", width=17, values=("Silero VAD", "RMS compatibility"))
        self.profile.set("Silero VAD")
        self.profile.pack(anchor="w", pady=(8, 5))
        self.profile.bind("<<ComboboxSelected>>", self.update_brief)
        self.preview.master.configure(bg="#282f29", padx=10, pady=8)
        self.preview.configure(bg="#282f29", fg="#e9eee5", selectbackground="#55755c")
        self.preview_label.configure(fg="#395443")
        self.update_brief()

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
            label.configure(fg=ui.RED if title == stage else ui.SOFT)
        self.setup_button.configure(state="normal" if idle and not self.original else "disabled")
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
                                   fill="#f77b52" if clipped else "#a9c2af", tags="signal")
        if not self.closing:
            self.paint_timer = self.root.after(100, self.paint_activity)

    def dialog(self, title):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.configure(bg=ui.CARD)
        scale = ui.window_dpi(self.root)/96
        dialog.minsize(round(550*scale), round(360*scale))
        dialog.grab_set()
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        panel = tk.Frame(dialog, bg=ui.CARD, padx=22, pady=16)
        panel.pack(fill="both", expand=True)
        return dialog, panel

    def setup(self):
        if self.state not in (IDLE, ERROR) or self.original:
            return
        dialog, panel = self.dialog("Prepare your rehearsal")
        ui.label(panel, "Rehearsal script", 16, bold=True).pack(anchor="w")
        ui.label(panel, "Optional. Compare your words with the script after recording.", color=ui.SOFT).pack(anchor="w", pady=(2, 8))
        script = tk.Text(panel, height=8, width=48, wrap="word", font=("Georgia", 12), padx=8, pady=8)
        script.pack(fill="both", expand=True)
        script.insert("1.0", self.script)
        ui.label(panel, "Vocabulary hints", 12, bold=True).pack(anchor="w", pady=(12, 0))
        ui.label(panel, "Separate terms with commas, for example hedgehog, habitat.", color=ui.SOFT).pack(anchor="w", pady=(2, 6))
        terms = ttk.Entry(panel)
        terms.insert(0, ", ".join(self.terms))
        terms.pack(fill="x")
        error = ui.label(panel, "", color=ui.RED)
        error.pack(fill="x", pady=5)
        def save_setup():
            text = self.value(script).strip()
            try:
                if len(words(text)) > MAX_SCRIPT_WORDS:
                    raise ValueError(f"Use up to {MAX_SCRIPT_WORDS} words per rehearsal.")
                hints = vocabulary(terms.get())
            except ValueError as exc:
                error.configure(text=str(exc))
                return
            self.script, self.terms = text, hints
            self.update_brief()
            dialog.destroy()
        buttons = ui.row(panel)
        ttk.Button(buttons, text="Save setup", style="Start.TButton", command=save_setup).pack(side="right")
        ttk.Button(buttons, text="Cancel", style="Quiet.TButton", command=dialog.destroy).pack(side="right", padx=6)
        script.focus_set()

    def review(self):
        if self.state not in (IDLE, ERROR) or not self.original:
            return
        dialog, panel = self.dialog("Review your rehearsal")
        ui.label(panel, "Rehearsal review", 17, bold=True).pack(anchor="w")
        total = len(words(self.original))
        ui.label(panel, f"{total} recognized words over {self.review_duration:.1f} s of recording", color=ui.SOFT).pack(anchor="w", pady=(2, 10))
        tabs = ttk.Notebook(panel)
        tabs.pack(fill="both", expand=True)
        editor_panel = tk.Frame(tabs, bg=ui.CARD, padx=12, pady=10)
        comparison = tk.Frame(tabs, bg=ui.CARD, padx=12, pady=10)
        tabs.add(editor_panel, text="Edit transcript")
        tabs.add(comparison, text="Script comparison")
        ui.label(editor_panel, "Edit misheard words before copying or exporting.", color=ui.SOFT).pack(anchor="w", pady=(0, 8))
        edit = tk.Text(editor_panel, wrap="word", height=9, width=55, font=("Georgia", 12), padx=8, pady=8)
        edit.pack(fill="both", expand=True)
        edit.insert("1.0", self.value(self.text))
        actions = ui.row(editor_panel, pady=(10, 0))
        notice = ui.label(panel, "", color=ui.SOFT)
        notice.pack(fill="x", pady=(8, 0))
        def restore():
            edit.delete("1.0", "end")
            edit.insert("1.0", self.original)
            notice.configure(text="Original Whisper transcript restored in the editor.")
        def apply():
            self.write(self.text, self.value(edit).strip())
            self.show(self.state)
            dialog.destroy()
        def export():
            value = self.value(edit).strip()
            if not value:
                notice.configure(text="Enter transcript text before exporting.")
                return
            filename = filedialog.asksaveasfilename(parent=dialog, defaultextension=".txt",
                                                   filetypes=[("Text transcript", "*.txt")],
                                                   initialfile="speakright-transcript.txt")
            if filename:
                try:
                    Path(filename).write_text(value+"\n", encoding="utf-8")
                    notice.configure(text="Transcript exported.")
                except OSError:
                    notice.configure(text="Could not write the file. Choose a writable location.")
        for name, function in (("Apply edits", apply), ("Export text", export), ("Restore original", restore)):
            ttk.Button(actions, text=name, command=function,
                       style="Start.TButton" if name=="Apply edits" else "Quiet.TButton").pack(side="right", padx=(7, 0))
        try:
            alignment = compare(self.script, self.original) if self.script.strip() else []
        except ValueError as exc:
            alignment = []
            ui.label(comparison, str(exc), color=ui.RED).pack(anchor="w")
        if alignment:
            counts = Counter(x.kind for x in alignment)
            ui.label(comparison, "Original recognition compared with your script", 12, bold=True).pack(anchor="w")
            totals = "  ·  ".join(f"{counts[k]} {k.lower()}" for k in ("Match", "Changed", "Missing", "Extra"))
            ui.label(comparison, totals, color=ui.SOFT).pack(anchor="w", pady=(2, 8))
            table = ttk.Treeview(comparison, columns=("reference","recognized"), height=7)
            table.heading("#0", text="Result")
            table.heading("reference", text="Script")
            table.heading("recognized", text="Recognized")
            table.column("#0", width=92, stretch=False)
            table.column("reference", width=150)
            table.column("recognized", width=150)
            scroll = ttk.Scrollbar(comparison, command=table.yview)
            table.configure(yscrollcommand=scroll.set)
            scroll.pack(side="right", fill="y")
            table.pack(fill="both", expand=True)
            for pair in alignment:
                if pair.kind != "Match":
                    table.insert("", "end", text=pair.kind, values=(pair.reference, pair.recognized))
            if not table.get_children():
                table.insert("", "end", text="All match")
        elif not self.script.strip():
            ui.label(comparison, "Add a script in Practice setup before your next recording.", color=ui.SOFT).pack(anchor="w")
        edit.focus_set()


if __name__ == "__main__":
    ui.enable_high_dpi()
    window = tk.Tk()
    Studio(window)
    window.mainloop()
