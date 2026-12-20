"""Horizontal rehearsal stage and input-driven projection field."""
from math import exp
from time import perf_counter
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

from . import desktop_ui as ui

NIGHT = "#10132b"
PANEL = "#1a2465"
SIGNAL = "#ff8e76"
LIGHT = "#f6f5ff"
MUTED = "#c2c8f0"
PAPER = "#191e42"
INK = "#f6f5ff"
SOFT = "#c2c8f0"
RULE = "#3b4785"
RED = "#ff9f84"
ACTIVE = "#484f9a"
EDITOR = "#141936"
TRACE_LINE = "#6877be"


def label(parent, text, size=10, color=INK, bold=False, family=ui.FONT):
    return ui.label(parent, text, size, color, bold, family)


def style_studio(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    for name, background, foreground, hover, disabled in (
        ("Record", "#ff8e76", "#281a32", "#ffab98", PAPER),
        ("Stop", "#43264f", LIGHT, "#64365d", PAPER),
        ("Paper", "#282f62", LIGHT, "#3a4487", PAPER),
        ("Primary", "#8e9bf1", "#171a36", "#abb7ff", PAPER),
    ):
        key = f"Studio{name}.TButton"
        style.configure(key, background=background, foreground=foreground, borderwidth=1,
                        bordercolor=background, lightcolor=background, darkcolor=background,
                        focuscolor=foreground, padding=(9, 6), font=(ui.FONT, 10, "bold"))
        style.map(key, background=[("disabled", disabled), ("active", hover)],
                  foreground=[("disabled", "#a0abd9")],
                  bordercolor=[("focus", RED), ("disabled", disabled)])
    key = "Studio.TCombobox"
    style.configure(key, background=PAPER, fieldbackground=PAPER, foreground=LIGHT,
                    bordercolor=RULE, darkcolor=PAPER, lightcolor=PAPER,
                    arrowcolor=LIGHT, padding=5, font=(ui.FONT, 10))
    style.map(key, fieldbackground=[("readonly", PAPER), ("disabled", NIGHT)],
              selectbackground=[("readonly", PAPER)], selectforeground=[("readonly", LIGHT)],
              foreground=[("readonly", LIGHT), ("disabled", MUTED)],
              background=[("readonly", PAPER), ("disabled", NIGHT)])
    style.configure("Studio.TNotebook", background=PAPER, borderwidth=0, tabmargins=0)
    style.configure("Studio.TNotebook.Tab", padding=(12, 8), background=NIGHT, foreground=SOFT)
    style.map("Studio.TNotebook.Tab", background=[("selected", ACTIVE)],
              foreground=[("selected", LIGHT)])
    style.configure("Studio.Treeview", background=EDITOR, fieldbackground=EDITOR, foreground=LIGHT)
    style.configure("Studio.Treeview.Heading", background=ACTIVE, foreground=LIGHT)


class ProjectionField(tk.Canvas):
    """A static projection field with a live, level-driven edge marker."""

    def __init__(self, parent, speed):
        super().__init__(parent, bg=PANEL, width=1, height=1, highlightthickness=0)
        self.speed = speed
        self.state = "IDLE"
        self.peak = self.level = 0.
        self.last = perf_counter()
        self.layer = self.create_image(0, 0, anchor="nw")
        self.marks = [self.create_line(0, 0, 0, 0, fill=TRACE_LINE, width=2) for _ in range(2)]
        self.bind("<Configure>", self.paint)
        self.timer = self.after(80, self.animate)

    def paint(self, event):
        w, h = event.width, event.height
        if w < 2 or h < 2:
            return
        image = Image.new("RGB", (2*w, 2*h), PANEL)
        draw = ImageDraw.Draw(image)
        # Perspective lines echo a proscenium around the reading area.
        for side in (0, 1):
            def x(fraction):
                return 2*w*(fraction if side == 0 else 1-fraction)
            for i in range(14):
                start = .06+.065*i
                draw.line((x(0), h*2*start, x(.16), 2*h*(.42+(start-.50)*.43)),
                          fill=("#4356a5" if i % 3 == 0 else "#2c3a87"), width=2)
            draw.line((x(.16), 0, x(.16), 2*h), fill="#354793", width=2)
        draw.rectangle((0, 0, 2*w-1, 2*h-1), outline="#4f61b3", width=2)
        self.photo = ImageTk.PhotoImage(image.resize((w, h), Image.Resampling.LANCZOS), master=self)
        self.itemconfigure(self.layer, image=self.photo)

    def animate(self):
        now = perf_counter()
        dt, self.last = min(now-self.last, .12), now
        speed = ui.SPEED[self.speed.get()]
        live = self.state == "LISTENING"
        target = self.peak if live else 0
        self.level = target+(self.level-target)*exp(-dt*8*speed) if speed else 0
        h, w = self.winfo_height(), self.winfo_width()
        height = max(5, h*(.04+.30*self.level))
        for mark, x in zip(self.marks, (w*.16, w*.84)):
            self.coords(mark, x, h*.5-height, x, h*.5+height)
            self.itemconfigure(mark, fill=SIGNAL if live else TRACE_LINE)
        self.timer = self.after(33 if live and speed else 110, self.animate)

    def destroy(self):
        self.after_cancel(self.timer)
        super().destroy()


def text_box(parent, rows, font, background=PAPER, foreground=INK):
    container = tk.Frame(parent, bg=background)
    content = tk.Text(container, height=rows, width=1, wrap="word", font=font, bd=0,
                      bg=background, fg=foreground, insertbackground=foreground,
                      selectbackground="#6476c4", selectforeground=LIGHT,
                      highlightthickness=1, highlightcolor=TRACE_LINE, highlightbackground=background,
                      padx=10, pady=5, spacing1=2, spacing3=3)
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
    root.tk.call("tk", "scaling", scale*96/72)
    def px(size):
        return round(size*scale)
    root.minsize(px(800), px(520))
    root.geometry(f"{min(px(980), root.winfo_screenwidth()-36)}x{min(px(645), root.winfo_screenheight()-95)}")
    shell = tk.Frame(root, bg=NIGHT, padx=px(19), pady=px(11))
    shell.pack(fill="both", expand=True)

    header = ui.row(shell, pady=(0,px(9)))
    label(header, "SpeakRight", 23, LIGHT, True).pack(side="left")
    label(header, "Rehearsal stage", 11, MUTED).pack(side="left", padx=px(12))
    app.setup_button = ttk.Button(header, text="Practice setup", style="StudioPaper.TButton", command=app.setup)
    app.setup_button.pack(side="right")
    app.brief = label(header, "", 10, SOFT)
    app.brief.pack(side="right", padx=px(10))
    app.message = label(shell, "", 10, RED)
    app.message.configure(wraplength=px(760), justify="left")

    dock = tk.Frame(shell, bg=PAPER, padx=px(12), pady=px(7))
    dock.pack(side="bottom", fill="x")
    app.selector = ttk.Combobox(dock, width=25, state="readonly", style="Studio.TCombobox")
    app.profile = ttk.Combobox(dock, width=16, values=("Silero VAD", "RMS compatibility"),
                              state="readonly", style="Studio.TCombobox")
    app.profile.set("Silero VAD")
    app.profile.bind("<<ComboboxSelected>>", app.update_brief)
    app.speed = ttk.Combobox(dock, width=7, values=list(ui.SPEED), state="readonly", style="Studio.TCombobox")
    app.speed.set("Normal")
    for column, (text, widget) in enumerate((("Microphone",app.selector),("Detection",app.profile),("Motion",app.speed))):
        label(dock, text, 9, MUTED).grid(row=0, column=column, padx=(0,px(9)), sticky="w")
        widget.grid(row=1, column=column, padx=(0,px(9)), sticky="ew")
    dock.columnconfigure(0, weight=1)
    transport = tk.Frame(dock, bg=PAPER)
    transport.grid(row=0, column=3, rowspan=2, sticky="e")
    app.start_button = ttk.Button(transport, text="Start recording", command=app.start, style="StudioRecord.TButton")
    app.start_button.pack(side="left", padx=(0,px(6)))
    app.stop_button = ttk.Button(transport, text="Stop", width=6, command=app.stop, style="StudioStop.TButton")
    app.stop_button.pack(side="left")

    transcript = tk.Frame(shell, bg=PAPER, padx=px(12), pady=px(5))
    transcript.pack(side="bottom", fill="x", pady=(px(7),px(7)))
    receipt = ui.row(transcript)
    app.heading = label(receipt, "Take transcript", 11, LIGHT, True)
    app.heading.pack(side="left")
    for text, handler, name, appearance, width in (
        ("Review transcript", app.review, "review_button", "StudioPrimary.TButton", 15),
        ("Copy", app.copy, "copy_button", "StudioPaper.TButton", 6),
        ("Clear", app.clear, "clear_button", "StudioPaper.TButton", 6),
    ):
        widget = ttk.Button(receipt, text=text, command=handler, style=appearance, width=width)
        widget.pack(side="right", padx=(px(5),0))
        setattr(app, name, widget)
    saved, app.text = text_box(transcript, 2, (ui.FONT, 11))
    saved.pack(fill="x")
    app.text.configure(state="disabled")
    app.hint = label(app.text, "", 10, SOFT)
    app.hint.configure(wraplength=px(650), justify="left", padx=px(9), pady=px(5))

    stage = tk.Frame(shell, bg=PANEL)
    stage.pack(fill="both", expand=True)
    app.ribbon = ProjectionField(stage, app.speed)
    app.ribbon.place(relwidth=1, relheight=1)
    meta = tk.Frame(stage, bg=PANEL)
    meta.place(relx=.02, rely=.035, relwidth=.96)
    app.status = label(meta, "", 11, LIGHT, True)
    app.status.pack(side="left")
    app.clock = label(meta, "00:00", 17, LIGHT, True, "Consolas")
    app.clock.pack(side="right")
    app.cue_button = ttk.Button(meta, text="Show cues", style="StudioPaper.TButton", command=app.toggle_cues)
    app.cue_button.pack(side="right", padx=px(10))
    app.stage_center = tk.Frame(stage, bg=PANEL)
    app.stage_center.place(relx=.18, rely=.24, relwidth=.64, relheight=.53)
    app.cue_panel = tk.Frame(app.stage_center, bg=PANEL)
    nav = ui.row(app.cue_panel, pady=(0,px(4)))
    app.cue_count = label(nav, "", 10, MUTED, family="Consolas")
    app.cue_count.pack(side="left")
    app.next_cue = ttk.Button(nav, text="Next", width=5, style="StudioPaper.TButton", command=lambda: app.move_cue(1))
    app.next_cue.pack(side="right")
    app.previous_cue = ttk.Button(nav, text="Previous", width=8, style="StudioPaper.TButton", command=lambda: app.move_cue(-1))
    app.previous_cue.pack(side="right", padx=px(4))
    app.cue_words = label(app.cue_panel, "", 18, LIGHT, family="Georgia")
    app.cue_words.configure(anchor="center", justify="center")
    app.cue_words.pack(fill="x", expand=True)
    app.cue_words.bind("<Configure>", lambda e: app.cue_words.configure(wraplength=max(1,e.width-px(8))))

    caption, app.preview = text_box(app.stage_center, 2, ("Georgia", 22), PANEL)
    caption.place(relwidth=1, relheight=1)
    app.preview.configure(state="disabled", highlightthickness=0)
    app.preview.tag_configure("center", justify="center")
    app.stage_hint = label(app.preview, "", 24, LIGHT, family="Georgia")
    app.stage_hint.configure(anchor="center", justify="center")
    app.stage_hint.bind("<Configure>", lambda e: app.stage_hint.configure(wraplength=max(1,e.width-px(12))))
    app.caption_box = caption
    app.tape = tk.Canvas(stage, bg=PANEL, width=1, height=px(12), highlightthickness=0)
    app.tape.place(relx=.18, rely=.80, relwidth=.64, relheight=.055)
    status_line = tk.Frame(stage, bg=PANEL)
    status_line.place(relx=.02, rely=.88, relwidth=.96)
    app.signal = label(status_line, "Mic signal", 9, MUTED)
    app.signal.pack(side="left")
    app.timing = label(status_line, "", 9, SIGNAL, family="Consolas")
    app.timing.pack(side="right")
    app.detail = label(stage, "", 9, MUTED)
    app.detail.configure(anchor="center", justify="center", wraplength=px(430))
    app.detail.place(relx=.21,rely=.13,relwidth=.58)
    app.message.pack(fill="x", before=stage)
    app.update_brief()
