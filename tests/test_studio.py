import gc
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

import numpy as np

from app.main import IDLE, LISTENING
from app.streaming_engine import Session
from app.studio import Studio


def descendants(widget, kind):
    result = []
    for child in widget.winfo_children():
        if isinstance(child, kind):
            result.append(child)
        result.extend(descendants(child, kind))
    return result


class StudioTests(unittest.TestCase):
    def setUp(self):
        gc.collect()
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = Studio(self.root, self.source, inputs=lambda: {"Test input": 0},
                          results=Path(self.temp.name))

    def source(self, send, device):
        self.session = Session(send, lambda _: "The head shot sleeps.", onset=0, update=.05).start()
        return self.session

    def wait(self, condition):
        deadline = perf_counter()+5
        while not condition():
            self.root.update()
            if perf_counter() >= deadline:
                self.fail("Studio did not reach the expected state")
            sleep(.01)

    def tearDown(self):
        self.app.close()
        self.root.mainloop()

    def button(self, title):
        return next(b for b in descendants(self.root, ttk.Button) if b.cget("text") == title)

    def test_script_record_edit_export_and_session_reset(self):
        app = self.app
        app.setup()
        dialog = descendants(self.root, tk.Toplevel)[0]
        descendants(dialog, tk.Text)[0].insert("1.0", "The hedgehog sleeps.")
        descendants(dialog, ttk.Entry)[0].insert(0, "hedgehog, habitat")
        self.button("Save setup").invoke()
        self.assertEqual(app.terms, ("hedgehog", "habitat"))
        self.assertIn("Script ready", app.brief.cget("text"))
        app.start()
        self.wait(lambda: app.state == LISTENING)
        self.assertTrue(app.setup_button.instate(["disabled"]))
        self.session.feed(np.ones(800, dtype=np.float32)/3)
        self.wait(lambda: app.value(app.preview) == "The head shot sleeps.")
        app.stop()
        self.wait(lambda: app.state == IDLE)
        self.assertEqual(app.take_script, "The hedgehog sleeps.")
        app.setup()
        dialog = descendants(self.root, tk.Toplevel)[0]
        next_script = descendants(dialog, tk.Text)[0]
        next_script.delete("1.0", "end")
        next_script.insert("1.0", "A different presentation.")
        self.button("Save setup").invoke()
        self.assertEqual(app.script, "A different presentation.")
        self.assertEqual(app.take_script, "The hedgehog sleeps.")
        app.review_button.invoke()
        dialog = descendants(self.root, tk.Toplevel)[0]
        comparison = descendants(dialog, ttk.Treeview)[0]
        self.assertIn("hedgehog", [comparison.item(row, "values")[0] for row in comparison.get_children()])
        edit = descendants(dialog, tk.Text)[0]
        edit.delete("1.0", "end")
        edit.insert("1.0", "The hedgehog sleeps.")
        output = Path(self.temp.name)/"transcript.txt"
        with patch("app.studio_dialogs.filedialog.asksaveasfilename", return_value=str(output)):
            self.button("Export text").invoke()
        self.assertEqual(output.read_text(encoding="utf-8"), "The hedgehog sleeps.\n")
        self.button("Apply edits").invoke()
        self.assertEqual(app.value(app.text), "The hedgehog sleeps.")
        self.assertEqual(app.original, "The head shot sleeps.")
        app.review_button.invoke()
        dialog = descendants(self.root, tk.Toplevel)[0]
        self.button("Restore original").invoke()
        self.assertEqual(app.value(descendants(dialog, tk.Text)[0]), app.original)
        dialog.destroy()
        app.clear()
        self.assertEqual(app.value(app.text), "")
        self.assertEqual(app.original, "")
        self.assertEqual(app.terms, ("hedgehog", "habitat"))

    def test_compact_layout_keeps_primary_controls_visible(self):
        self.root.deiconify()
        width, height = self.root.minsize()
        self.root.geometry(f"{width}x{height}")
        self.root.update()
        for widget in (self.app.speed, self.app.profile, self.app.selector,
                       self.app.start_button, self.app.stop_button, self.app.setup_button,
                       self.app.review_button, self.app.text, self.app.preview):
            with self.subTest(widget=widget):
                self.assertTrue(widget.winfo_ismapped())
                self.assertGreater(widget.winfo_height(), 1)
                self.assertLessEqual(widget.winfo_rooty()+widget.winfo_height(),
                                     self.root.winfo_rooty()+self.root.winfo_height())
        self.assertEqual(self.app.speed.get(), "Normal")
        self.app.speed.set("Off")
        self.assertEqual(self.app.ribbon.speed.get(), "Off")

    def test_cues_remain_navigable_during_recording(self):
        app = self.app
        app.script = "The hedgehog sleeps. It wakes when the garden is quiet."
        app.update_brief()
        app.cue_button.invoke()
        self.assertEqual(app.cue_count.cget("text"), "Cue 1 of 2")
        app.start()
        self.wait(lambda: app.state == LISTENING)
        app.next_cue.invoke()
        self.assertEqual(app.cue_count.cget("text"), "Cue 2 of 2")
        self.assertTrue(app.next_cue.instate(["disabled"]))
        self.session.feed(np.ones(800, dtype=np.float32) / 3)
        self.wait(lambda: app.value(app.preview) == "The head shot sleeps.")
        app.previous_cue.invoke()
        self.assertIn("hedgehog", app.cue_words.cget("text"))
        self.assertEqual(app.value(app.preview), "The head shot sleeps.")
        app.cue_button.invoke()
        self.assertFalse(app.cue_panel.winfo_manager())
        app.stop()
        self.wait(lambda: app.state == IDLE)
        self.assertEqual(app.value(app.text), "The head shot sleeps.")
