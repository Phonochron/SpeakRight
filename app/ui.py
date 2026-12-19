"""SpeakRight desktop. The dial shows transport state and the meter shows input level."""
import ctypes
import sys
from math import cos, sin, pi, exp
from time import perf_counter
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

BG = "#e7e5de"
CARD = "#faf9f4"
INK = "#20211e"
SOFT = "#60615b"
RED = "#d83916"
LINE = "#c6c5bc"
FONT = "Segoe UI"
SPEED = {"Off": 0, "Slow": .48, "Normal": 1, "Fast": 1.6}


def enable_high_dpi():
    """Set process awareness before creating the first Windows window."""
    if sys.platform == "win32":
        user = ctypes.windll.user32
        if hasattr(user, "SetProcessDpiAwarenessContext"):
            if user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
                return
        user.SetProcessDPIAware()


def window_dpi(root):
    if sys.platform == "win32" and hasattr(ctypes.windll.user32, "GetDpiForWindow"):
        dpi = ctypes.windll.user32.GetDpiForWindow(ctypes.c_void_p(root.winfo_id()))
        if dpi:
            return dpi
    return round(root.winfo_fpixels("1i"))


def monogram(scale):
    image = Image.new("RGB", (192, 168), BG)
    draw = ImageDraw.Draw(image)
    for shape in ((10,3, 46,3, 39,11, 13,11, 10,17, 24,17, 30,23, 20,39,
                   0,39, 6,31, 16,31, 20,25, 6,25, 0,18),
                  (31,14, 44,14, 44,22, 36,27, 46,39, 34,39, 26,28, 35,21, 27,21)):
        draw.polygon([v*4 for v in shape], fill=RED)
    return image.resize((round(48*scale), round(42*scale)), Image.Resampling.LANCZOS)


class Reel(tk.Canvas):
    def __init__(self, parent, speed):
        super().__init__(parent, bg=BG, highlightthickness=0, width=240, height=226)
        self.speed = speed
        self.state = "IDLE"
        self.phase = self.level = self.peak = self.velocity = 0
        self.last = perf_counter()
        self.face = self.create_image(0, 0, anchor="nw")
        self.timer = self.after(16, self.animate)

    def resize(self, scale):
        # Draw the fixed details once at high resolution, then reuse them per frame.
        self.size = round(240*scale), round(226*scale)
        self.configure(width=self.size[0], height=self.size[1])
        self.base = Image.new("RGB", (960, 904), BG)
        draw = ImageDraw.Draw(self.base)
        for j in range(100):
            a = j*pi/50
            r = 404 if j % 5 else 384
            draw.line((480+r*cos(a), 432+r*sin(a), 480+420*cos(a), 432+420*sin(a)),
                      fill=SOFT if j % 5 else INK, width=4 if j % 5 else 8)
        for r, color in [(90, "#bdbcb5"), (88, INK), (84, "#30302c"), (81, INK),
                         (69, "#363631"), (68, INK), (41, "#393933"), (40, INK),
                         (34, RED), (9, "#a32b13"), (7, BG)]:
            draw.ellipse((480-r*4, 432-r*4, 480+r*4, 432+r*4), fill=color)
        draw.polygon((460, 0, 500, 0, 480, 48), fill=RED)
        self.photo = ImageTk.PhotoImage("RGB", self.size, master=self)
        self.itemconfigure(self.face, image=self.photo)
        self.rotate()

    def rotate(self):
        frame = self.base.copy()
        draw = ImageDraw.Draw(frame)
        for i in range(3):
            start = self.phase*180/pi - 89 + i*120
            draw.arc((220, 172, 740, 692), start, start+68, fill=BG, width=64)
        x, y = 480+92*sin(self.phase), 432-92*cos(self.phase)
        draw.ellipse((x-12, y-12, x+12, y+12), fill=CARD)
        self.photo.paste(frame.resize(self.size, Image.Resampling.BILINEAR))

    def animate(self):
        now = perf_counter()
        dt, self.last = min(now-self.last, .08), now
        speed = SPEED[self.speed.get()]
        moving = self.state in ("LISTENING", "INITIALIZING", "FINALIZING")
        active = self.winfo_viewable() and (moving or self.level > .001 or self.velocity > .005)
        if active:
            target = self.peak if self.state == "LISTENING" else 0
            decay = 24 if target > self.level else 7
            self.level = target if not speed else target+(self.level-target)*exp(-dt*decay)
            rate = 1.1 + self.level*2 if self.state == "LISTENING" else .48
            target_rate = rate*speed if moving else 0
            self.velocity = (target_rate + (self.velocity-target_rate)*exp(-dt*10)) if speed else 0
            if self.velocity:
                self.phase = (self.phase + dt*self.velocity) % (2*pi)
                self.rotate()
            for i, bar in enumerate(self.bars):
                color = (RED if i >= 20 else INK) if i < round(self.level*24) else LINE
                if self.meter.itemcget(bar, "fill") != color:
                    self.meter.itemconfigure(bar, fill=color)
        self.timer = self.after(16 if active and speed else 90, self.animate)

    def destroy(self):
        self.after_cancel(self.timer)
        super().destroy()


def label(parent, text, size=10, color=INK, bold=False, font=FONT):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color, anchor="w",
                    font=(font, size, "bold" if bold else "normal"), bd=0)


def text_area(parent, rows, color, expand=True):
    box = tk.Frame(parent, bg=CARD)
    box.pack(fill="both", expand=expand)
    text = tk.Text(box, height=rows, width=1, wrap="word", state="disabled",
                   font=("Georgia", 15 if expand else 12), spacing2=5, fg=color, bg=CARD, bd=0,
                   highlightthickness=0, selectbackground=INK, selectforeground=CARD)
    scroll = ttk.Scrollbar(box, command=text.yview)
    def position(first, last):
        if float(first) <= 0 and float(last) >= 1:
            scroll.pack_forget()
        elif not scroll.winfo_manager():
            scroll.pack(side="right", fill="y", before=text)
        scroll.set(first, last)
    text.configure(yscrollcommand=position)
    text.pack(fill="both", expand=True)
    return text


def row(parent, **options):
    frame = tk.Frame(parent, bg=parent["bg"])
    frame.pack(fill="x", **options)
    return frame


def build(app, extra=None):
    root = app.root
    root.configure(bg=BG)

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), background=BG, foreground=INK)
    style.configure("TCombobox", padding=6, arrowcolor=INK, bordercolor=LINE,
                    lightcolor=BG, darkcolor=BG, arrowsize=13)
    style.map("TCombobox", fieldbackground=[("readonly", BG)], background=[("readonly", BG)],
              foreground=[("disabled", SOFT), ("readonly", INK)],
              selectbackground=[("readonly", BG)], selectforeground=[("readonly", INK)])
    for name, base, hover, fg in [("Start", "#c93514", "#aa290d", CARD),
                                   ("Stop", INK, "#454640", CARD),
                                   ("Quiet", CARD, BG, INK)]:
        key = name + ".TButton"
        style.configure(key, font=(FONT, 10, "bold"), padding=(11, 9), borderwidth=0,
                        background=base, foreground=fg, focuscolor=fg)
        style.map(key, background=[("disabled", "#d7d5cd" if name != "Quiet" else CARD),
                                   ("pressed", "#85260f"), ("active", hover)],
                  foreground=[("disabled", "#84857b"), ("pressed", CARD)])
    body = tk.Frame(root, bg=BG, padx=25, pady=17)
    body.pack(fill="both", expand=True)
    header = row(body, pady=(0, 15))
    mark = tk.Label(header, bg=BG, bd=0, padx=0, pady=0)
    mark.pack(side="left", padx=(0, 9))
    label(header, "SpeakRight", 24, bold=True).pack(side="left")
    app.speed = ttk.Combobox(header, values=list(SPEED), state="readonly", width=8)
    app.speed.set("Normal")
    app.speed.pack(side="right")
    label(header, "Reel speed", color=SOFT).pack(side="right", padx=10)
    tk.Frame(body, bg=INK, height=2).pack(fill="x")
    controls = row(body, pady=(16, 6))
    label(controls, "Microphone", 10, INK, True).pack(side="left", padx=(0, 12))
    app.selector = ttk.Combobox(controls, state="readonly", width=35)
    app.selector.pack(side="left", fill="x", expand=True)
    app.message = label(body, "", 10, "#a52f18")
    app.message.configure(justify="left")
    app.message.pack(fill="x")
    foot = row(body, side="bottom", pady=(14, 0))
    label(foot, "SpeakRight transcribes on this device and doesn’t save your audio.", 9, SOFT).pack(side="left")
    left = tk.Frame(body, bg=BG)
    left.pack(side="left", fill="y", padx=(0, 24))
    top = row(left)
    app.status = label(top, "", 12, bold=True)
    app.status.pack(side="left")
    app.clock = label(top, "00:00", 15, INK, True, "Consolas")
    app.clock.pack(side="right")
    app.ribbon = Reel(left, app.speed)
    app.ribbon.pack(pady=4)
    meter = tk.Canvas(left, bg=BG, width=240, height=12, highlightthickness=0)
    meter.pack()
    app.ribbon.meter = meter
    app.ribbon.bars = [meter.create_rectangle(i*10, 1, i*10+7, 11, fill=LINE, outline="")
                       for i in range(24)]
    label(left, "Mic level", 10, SOFT).pack(anchor="w", pady=(4, 15))
    transport = row(left)
    app.stop_button = ttk.Button(transport, text="■  Stop", width=7, style="Stop.TButton", command=app.stop)
    app.stop_button.pack(side="right")
    app.start_button = ttk.Button(transport, text="●  Start recording", width=15, style="Start.TButton",
                                  command=app.start)
    app.start_button.pack(side="left", expand=True, fill="x", padx=(0, 7))
    app.detail = label(left, "", 10, SOFT)
    app.detail.configure(wraplength=235, justify="left")
    app.detail.pack(anchor="w", pady=(9, 4))
    app.timing = label(left, "", 10, SOFT)
    app.timing.pack(anchor="w")

    paper = tk.Frame(body, bg=CARD, padx=23, pady=16)
    paper.pack(fill="both", expand=True)
    tools = row(paper, pady=(0, 10))
    app.heading = label(tools, "Transcript", 16, bold=True)
    app.heading.pack(side="left")
    app.copy_button = ttk.Button(tools, text="Copy", style="Quiet.TButton", command=app.copy)
    app.copy_button.pack(side="right")
    app.clear_button = ttk.Button(tools, text="Clear", style="Quiet.TButton", command=app.clear)
    app.clear_button.pack(side="right")
    tk.Frame(paper, bg=LINE, height=1).pack(fill="x", pady=(0, 16))
    app.text = text_area(paper, 7, INK)
    app.hint = label(app.text, "", 12, SOFT, font="Georgia")
    app.hint.configure(justify="left", wraplength=355)
    app.text.bind("<Configure>", lambda e: app.hint.configure(wraplength=max(1, e.width-10)))
    tk.Frame(paper, bg=LINE, height=1).pack(fill="x", pady=13)
    app.preview_label = label(paper, "Live preview", 11, "#aa3115", True)
    app.preview_label.pack(anchor="w", pady=(0, 8))
    app.preview = text_area(paper, 3, SOFT, False)

    if extra is not None:
        extra(header, left, paper, tools)

    # Store original logical measurements to avoid rounding drift on monitor changes.
    padding = []
    fonts = []
    def collect(parent):
        for widget in parent.winfo_children():
            if widget.winfo_manager() == "pack":
                info = widget.pack_info()
                for key in ("padx", "pady"):
                    value = info[key]
                    values = value if isinstance(value, tuple) else (int(value),)
                    if any(values):
                        padding.append((widget, key, values))
            if isinstance(widget, (tk.Label, tk.Text)) and widget is not mark:
                family, size, *weight = root.tk.splitlist(widget.cget("font"))
                fonts.append((widget, family, int(size), weight))
            collect(widget)

    collect(root)
    current = None

    def rescale(event=None):
        nonlocal current
        if event is not None and event.widget is not root:
            return
        dpi = window_dpi(root)
        if current == dpi:
            return
        current = dpi
        scale = dpi / 96
        def px(value):
            return round(value*scale)

        root.tk.call("tk", "scaling", dpi/72)
        root.minsize(px(790), px(630))
        for widget, key, values in padding:
            widget.pack_configure(**{key: tuple(map(px, values))})
        for widget, family, size, weight in fonts:
            widget.configure(font=(family, -round(size*dpi/72), *weight))
        font = (FONT, -round(10*dpi/72))
        style.configure(".", font=font)
        style.configure("TCombobox", padding=px(6), arrowsize=px(13))
        for combo in (app.speed, app.selector):
            combo.configure(font=font)
        for name in ("Start", "Stop", "Quiet"):
            style.configure(name+".TButton", font=(*font, "bold"), padding=(px(11), px(9)))
        body.configure(padx=px(25), pady=px(17))
        paper.configure(padx=px(23), pady=px(16))
        app.detail.configure(wraplength=px(235))
        app.message.configure(wraplength=px(720))
        mark.photo = ImageTk.PhotoImage(monogram(scale), master=root)
        mark.configure(image=mark.photo)
        app.ribbon.resize(scale)
        meter.configure(width=px(240), height=px(12))
        for i, bar in enumerate(app.ribbon.bars):
            meter.coords(bar, px(i*10), px(1), px(i*10+7), px(11))

    rescale()
    root.bind("<Configure>", rescale, add="+")
