"""Rehearsal setup and transcript review windows."""
from collections import Counter
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

from . import studio_ui as view, desktop_ui as ui
from .main import IDLE, ERROR
from .rehearsal import MAX_SCRIPT_WORDS, compare, vocabulary, words


def dialog_for(app, title):
    dialog = tk.Toplevel(app.root)
    dialog.title(title)
    dialog.transient(app.root)
    dialog.configure(bg=view.PAPER)
    scale = ui.window_dpi(app.root)/96
    dialog.minsize(round(550*scale), round(360*scale))
    dialog.grab_set()
    dialog.bind("<Escape>", lambda _: dialog.destroy())
    panel = tk.Frame(dialog, bg=view.PAPER, padx=22, pady=16)
    panel.pack(fill="both", expand=True)
    return dialog, panel

def setup(app):
    if app.state not in (IDLE, ERROR):
        return
    dialog, panel = dialog_for(app, "Prepare your rehearsal")
    view.label(panel, "Rehearsal script", 16, bold=True).pack(anchor="w")
    view.label(panel, "Optional. Compare your words with the script after recording.", color=view.SOFT).pack(anchor="w", pady=(2, 8))
    script_area, script = view.text_box(panel, 8, ("Georgia", 12), view.EDITOR)
    script_area.pack(fill="both", expand=True)
    script.insert("1.0", app.script)
    view.label(panel, "Vocabulary hints", 12, bold=True).pack(anchor="w", pady=(12, 0))
    view.label(panel, "Separate terms with commas, for example hedgehog, habitat.", color=view.SOFT).pack(anchor="w", pady=(2, 6))
    terms = ttk.Entry(panel)
    terms.insert(0, ", ".join(app.terms))
    terms.pack(fill="x")
    error = view.label(panel, "", color=view.RED)
    error.pack(fill="x", pady=5)
    def save_setup():
        text = app.value(script).strip()
        try:
            if len(words(text)) > MAX_SCRIPT_WORDS:
                raise ValueError(f"Use up to {MAX_SCRIPT_WORDS} words per rehearsal.")
            hints = vocabulary(terms.get())
        except ValueError as exc:
            error.configure(text=str(exc))
            return
        app.script, app.terms = text, hints
        app.update_brief()
        dialog.destroy()
    buttons = ui.row(panel)
    ttk.Button(buttons, text="Save setup", style="StudioPrimary.TButton", command=save_setup).pack(side="right")
    ttk.Button(buttons, text="Cancel", style="StudioPaper.TButton", command=dialog.destroy).pack(side="right", padx=6)
    script.focus_set()

def review(app):
    if app.state not in (IDLE, ERROR) or not app.original:
        return
    dialog, panel = dialog_for(app, "Review your rehearsal")
    view.label(panel, "Rehearsal review", 17, bold=True).pack(anchor="w")
    total = len(words(app.original))
    view.label(panel, f"{total} recognized words over {app.review_duration:.1f} s of recording", color=view.SOFT).pack(anchor="w", pady=(2, 10))
    tabs = ttk.Notebook(panel, style="Studio.TNotebook")
    tabs.pack(fill="both", expand=True)
    editor_panel = tk.Frame(tabs, bg=view.PAPER, padx=12, pady=10)
    comparison = tk.Frame(tabs, bg=view.PAPER, padx=12, pady=10)
    tabs.add(editor_panel, text="Edit transcript")
    tabs.add(comparison, text="Script comparison")
    view.label(editor_panel, "Edit misheard words before copying or exporting.", color=view.SOFT).pack(anchor="w", pady=(0, 8))
    edit_area, edit = view.text_box(editor_panel, 9, ("Georgia", 12), view.EDITOR)
    edit_area.pack(fill="both", expand=True)
    edit.insert("1.0", app.value(app.text))
    actions = ui.row(editor_panel, pady=(10, 0))
    notice = view.label(panel, "", color=view.SOFT)
    notice.pack(fill="x", pady=(8, 0))
    def restore():
        edit.delete("1.0", "end")
        edit.insert("1.0", app.original)
        notice.configure(text="Original Whisper transcript restored in the editor.")
    def apply():
        app.write(app.text, app.value(edit).strip())
        app.show(app.state)
        dialog.destroy()
    def export():
        value = app.value(edit).strip()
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
                   style="StudioPrimary.TButton" if name=="Apply edits" else "StudioPaper.TButton").pack(side="right", padx=(7, 0))
    try:
        alignment = compare(app.take_script, app.original) if app.take_script.strip() else []
    except ValueError as exc:
        alignment = []
        view.label(comparison, str(exc), color=view.RED).pack(anchor="w")
    if alignment:
        counts = Counter(x.kind for x in alignment)
        view.label(comparison, "Original recognition compared with your script", 12, bold=True).pack(anchor="w")
        totals = "  ·  ".join(f"{counts[k]} {k.lower()}" for k in ("Match", "Changed", "Missing", "Extra"))
        view.label(comparison, totals, color=view.SOFT).pack(anchor="w", pady=(2, 8))
        table = ttk.Treeview(comparison, columns=("reference","recognized"), height=7,
                             style="Studio.Treeview")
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
    elif not app.take_script.strip():
        view.label(comparison, "Add a script in Practice setup before your next recording.", color=view.SOFT).pack(anchor="w")
    edit.focus_set()
