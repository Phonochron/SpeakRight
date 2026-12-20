"""Product layout and signal visualization for SpeakRight Studio."""
from math import exp
from time import perf_counter
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

from . import ui

NIGHT = "#101a16"
PANEL = "#1c2922"
SIGNAL = "#d8efad"
LIGHT = "#eef2e7"
MUTED = "#a8b9a9"
PAPER = "#f5f2e7"
INK = "#19251d"
SOFT = "#526155"
RULE = "#d4d9c9"
RED = "#ed795f"


def label(parent, text, size=10, color=INK, bold=False, family=ui.FONT):
    return ui.label(parent, text, size, color, bold, family)


def style_studio(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    for name, background, foreground, hover, disabled in (
        ("Record", SIGNAL, NIGHT, "#ecffd2", PANEL),
        ("Stop", "#582e26", "#ffe8dc", "#733b30", PANEL),
        ("Paper", "#e6e9db", INK, "#dbe4cb", PAPER),
        ("Primary", INK, LIGHT, "#354a3a", "#e7e8dd"),
    ):
        key = f"Studio{name}.TButton"
        style.configure(key, background=background, foreground=foreground, borderwidth=1,
                        bordercolor=background, lightcolor=background, darkcolor=background,
                        focuscolor=foreground, padding=(12, 7), font=(ui.FONT, 10, "bold"))
        style.map(key, background=[("disabled", disabled), ("active", hover)],
                  foreground=[("disabled", "#7c8a7e" if name in ("Record", "Stop") else "#58665a")],
                  bordercolor=[("focus", RED), ("disabled", disabled)])
    key = "Studio.TCombobox"
    style.configure(key, background=PANEL, fieldbackground=PANEL, foreground=LIGHT,
                    bordercolor="#46574a", darkcolor=PANEL, lightcolor=PANEL,
                    arrowcolor=LIGHT, padding=6, font=(ui.FONT, 10))
    style.map(key, fieldbackground=[("readonly", PANEL), ("disabled", NIGHT)],
              selectbackground=[("readonly", PANEL)], selectforeground=[("readonly", LIGHT)],
              foreground=[("readonly", LIGHT), ("disabled", MUTED)],
              background=[("readonly", PANEL), ("disabled", NIGHT)])
    style.configure("Studio.TNotebook", background=PAPER, borderwidth=0, tabmargins=0)
    style.configure("Studio.TNotebook.Tab", padding=(12, 8), background="#e4e8d9", foreground=SOFT)
    style.map("Studio.TNotebook.Tab", background=[("selected", "#d6e5c5")],
              foreground=[("selected", INK)])


class AcousticField(tk.Canvas):
    """A static acoustic plate plus a level-driven ring. No recorded audio is retained."""

    def __init__(self, parent, speed):
        super().__init__(parent, bg=PANEL, height=195, width=1, highlightthickness=0)
        self.speed = speed
        self.state = "IDLE"
        self.peak = self.level = self.phase = 0.
        self.last = perf_counter()
        self.layer = self.create_image(0, 0, anchor="nw")
        self.arc = self.create_arc(0, 0, 1, 1, style="arc", outline=SIGNAL, width=3)
        self.pilot = self.create_oval(0, 0, 1, 1, fill=MUTED, outline="")
        self.bind("<Configure>", self.resize_plate)
        self.timer = self.after(90, self.animate)

    def resize_plate(self, event):
        w, h = event.width, event.height
        if w < 2 or h < 2:
            return
        scale = 2
        image = Image.new("RGB", (w*scale, h*scale), PANEL)
        draw = ImageDraw.Draw(image)
        # The dot grid and nested contours suggest a perforated sound chamber.
        spacing = max(9, round(h/18))
        for y in range(spacing, h, spacing):
            for x in range(spacing, w, spacing):
                draw.ellipse((2*x-1, 2*y-1, 2*x+1, 2*y+1), fill="#3c5040")
        cx, cy = w*.50, h*.51
        radius = min(w, h)*.39
        for factor, color, stroke in (
            (1.45, "#304637", 1), (1.27, "#3d5541", 1), (1.1, "#4b624b", 1),
            (1, "#708665", 1), (.87, "#263a2d", 9), (.76, "#849976", 1),
            (.62, "#566d54", 1), (.46, "#495e49", 1), (.26, "#697c62", 1),
        ):
            r = radius*factor
            draw.ellipse((2*(cx-r), 2*(cy-r), 2*(cx+r), 2*(cy+r)),
                         outline=color, width=stroke*scale)
        draw.line((2*(cx-radius*1.55), 2*cy, 2*(cx+radius*1.55), 2*cy), fill="#455b46")
        draw.line((2*cx, 2*(cy-radius*1.35), 2*cx, 2*(cy+radius*1.35)), fill="#455b46")
        self.photo = ImageTk.PhotoImage(image.resize((w, h), Image.Resampling.LANCZOS), master=self)
        self.itemconfigure(self.layer, image=self.photo)
        self.coords(self.arc, cx-radius, cy-radius, cx+radius, cy+radius)
        dot = max(3, h/45)
        self.coords(self.pilot, cx-dot, cy-dot, cx+dot, cy+dot)

    def animate(self):
        now = perf_counter()
        dt, self.last = min(now-self.last, .12), now
        speed = ui.SPEED[self.speed.get()]
        live = self.state == "LISTENING"
        moving = self.state in ("LISTENING", "INITIALIZING", "FINALIZING")
        target = self.peak if live else 0
        self.level = target+(self.level-target)*exp(-dt*9) if speed else target
        if moving and speed:
            self.phase = (self.phase+dt*speed*(36+115*self.level)) % 360
        self.itemconfigure(self.arc, start=self.phase, extent=30+225*self.level if moving else 42,
                           outline=SIGNAL if live else "#789177")
        self.itemconfigure(self.pilot, fill=RED if live else MUTED)
        self.timer = self.after(33 if moving and speed else 110, self.animate)

    def destroy(self):
        self.after_cancel(self.timer)
        super().destroy()


def text_box(parent, rows, font, background=PAPER, foreground=INK):
    container = tk.Frame(parent, bg=background)
    content = tk.Text(container, height=rows, width=1, wrap="word", font=font, bd=0,
                      bg=background, fg=foreground, insertbackground=foreground,
                      selectbackground="#b5ce9f", selectforeground=INK,
                      highlightthickness=1, highlightcolor="#66805f", highlightbackground=background,
                      padx=10, pady=8, spacing1=2, spacing3=3)
    scroll = ttk.Scrollbar(container, command=content.yview)
    content.pack(side="left", fill="both", expand=True)
    def position(first, last):
        if float(first) == 0 and float(last) == 1:
            scroll.pack_forget()
        elif not scroll.winfo_manager():
            scroll.pack(side="right", fill="y", before=content)
        scroll.set(first, last)
    content.configure(yscrollcommand=position)
    return container, content


def build(app):
    root = app.root
    root.configure(bg=NIGHT)
    style_studio(root)
    scale = ui.window_dpi(root)/96
    root.tk.call("tk", "scaling", scale * 96/72)
    def px(size):
        return round(size*scale)
    root.minsize(px(810), px(525))
    root.geometry(f"{min(px(975), root.winfo_screenwidth()-36)}x{min(px(660), root.winfo_screenheight()-95)}")

    shell = tk.Frame(root, bg=NIGHT, padx=px(22), pady=px(15))
    shell.pack(fill="both", expand=True)
    header = ui.row(shell, pady=(0, px(14)))
    label(header, "SpeakRight", 24, LIGHT, True).pack(side="left")
    label(header, "Studio", 12, SIGNAL, True).pack(side="left", padx=px(12), pady=px(3))
    label(header, "English transcription on this device", 10, MUTED).pack(side="right")

    footer = ui.row(shell, side="bottom", pady=(px(11), 0))
    label(footer, "Audio stays in memory. Text is saved only when you export.", 9, MUTED).pack(side="left")
    label(footer, "Ctrl+Enter  Start or stop", 9, MUTED, family="Consolas").pack(side="right")

    app.message = label(shell, "", 10, "#ffaf99")
    app.message.configure(wraplength=px(770), justify="left")
    app.message.pack(fill="x")
    body = ui.row(shell, expand=True)
    body.configure(bg=NIGHT)
    # Expand the central working area in both directions.
    body.pack_configure(fill="both")
    deck = tk.Frame(body, bg=PANEL, padx=px(15), pady=px(14))
    deck.pack(side="left", fill="y", padx=(0, px(14)))
    app.detail = label(deck, "", 10, MUTED)
    app.detail.configure(wraplength=px(248), justify="left")
    app.detail.pack(side="bottom", fill="x", pady=(px(8), 0))
    actions = tk.Frame(deck, bg=PANEL)
    actions.pack(side="bottom", fill="x")
    app.start_button = ttk.Button(actions, text="Start recording", command=app.start, style="StudioRecord.TButton")
    app.start_button.pack(side="left", expand=True, fill="x", padx=(0, px(7)))
    app.stop_button = ttk.Button(actions, text="Stop", command=app.stop, style="StudioStop.TButton")
    app.stop_button.pack(side="right")
    top = ui.row(deck)
    app.status = label(top, "", 12, LIGHT, True)
    app.status.pack(side="left")
    app.clock = label(top, "00:00", 18, SIGNAL, True, "Consolas")
    app.clock.pack(side="right")
    options = tk.Frame(deck, bg=PANEL)
    app.speed = ttk.Combobox(options, values=list(ui.SPEED), state="readonly", width=6, style="Studio.TCombobox")
    app.speed.set("Normal")
    app.ribbon = AcousticField(deck, app.speed)
    app.ribbon.configure(height=px(165), width=px(252))
    app.ribbon.pack(fill="x", pady=(px(4), px(3)))
    def fit_plate(event):
        height = max(px(72), min(px(165), event.height-px(300)))
        if height != int(app.ribbon.cget("height")):
            app.ribbon.configure(height=height)
    deck.bind("<Configure>", fit_plate)
    app.tape = tk.Canvas(deck, bg=NIGHT, height=px(22), width=1, highlightthickness=0)
    app.tape.pack(fill="x")
    signals = ui.row(deck, pady=(px(4), px(10)))
    app.signal = label(signals, "Mic signal", 9, MUTED)
    app.signal.pack(side="left")
    app.timing = label(signals, "", 9, SIGNAL, family="Consolas")
    app.timing.pack(side="right")
    label(deck, "Microphone", 10, LIGHT, True).pack(anchor="w")
    app.selector = ttk.Combobox(deck, width=23, state="readonly", style="Studio.TCombobox")
    app.selector.pack(fill="x", pady=(px(4), px(9)))
    options.pack(fill="x", pady=(0, px(10)))
    label(options, "Detection", 9, MUTED).grid(row=0, column=0, sticky="w")
    label(options, "Motion", 9, MUTED).grid(row=0, column=1, padx=(px(8), 0), sticky="w")
    app.profile = ttk.Combobox(options, values=("Silero VAD", "RMS compatibility"),
                               state="readonly", width=16, style="Studio.TCombobox")
    app.profile.set("Silero VAD")
    app.profile.grid(row=1, column=0, sticky="ew")
    app.profile.bind("<<ComboboxSelected>>", app.update_brief)
    app.speed.grid(row=1, column=1, padx=(px(8),0), sticky="ew")
    options.columnconfigure(0, weight=1)

    paper = tk.Frame(body, bg=PAPER, padx=px(23), pady=px(15))
    paper.pack(side="left", fill="both", expand=True)
    rail = ui.row(paper)
    app.stages = {}
    for name in ("Prepare", "Record", "Review"):
        item = label(rail, name, 10, SOFT, True)
        item.pack(side="left", padx=(0,px(14)))
        app.stages[name] = item
    app.setup_button = ttk.Button(rail, text="Practice setup", style="StudioPaper.TButton", command=app.setup)
    app.setup_button.pack(side="right")
    label(paper, "Presentation rehearsal", 24, INK, True, "Georgia").pack(fill="x", pady=(px(8),px(3)))
    app.brief = label(paper, "", 10, SOFT)
    app.brief.pack(fill="x", pady=(0,px(12)))
    app.brief.bind("<Configure>", lambda e: app.brief.configure(wraplength=max(1, e.width-1)))
    tk.Frame(paper, bg=RULE, height=1).pack(fill="x")
    transcript_controls = ui.row(paper, pady=(px(8),px(4)))
    app.heading = label(transcript_controls, "Transcript", 13, INK, True)
    app.heading.pack(side="left")
    for text, handler, name, appearance, width in (
        ("Review transcript", app.review, "review_button", "StudioPrimary.TButton", 16),
        ("Copy", app.copy, "copy_button", "StudioPaper.TButton", 6),
        ("Clear", app.clear, "clear_button", "StudioPaper.TButton", 6),
    ):
        widget = ttk.Button(transcript_controls, text=text, command=handler, style=appearance, width=width)
        widget.pack(side="right", padx=(px(5),0))
        setattr(app, name, widget)
    live = tk.Frame(paper, bg="#e2e9d9", padx=px(9), pady=px(6))
    live.pack(side="bottom", fill="x")
    app.preview_label = label(live, "Live preview", 10, SOFT, True)
    app.preview_label.pack(anchor="w")
    preview, app.preview = text_box(live, 3, (ui.FONT, 11), "#e2e9d9", INK)
    preview.pack(fill="x")
    transcript, app.text = text_box(paper, 5, ("Georgia", 15))
    transcript.pack(fill="both", expand=True, pady=(0,px(9)))
    app.hint = label(app.text, "", 12, SOFT, family="Georgia")
    app.hint.configure(justify="left", padx=px(10), pady=px(8))
    app.text.bind("<Configure>", lambda e: app.hint.configure(wraplength=max(1,e.width-px(22))))
    app.text.configure(state="disabled")
    app.preview.configure(state="disabled")
    app.update_brief()
