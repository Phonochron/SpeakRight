import gc
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from time import perf_counter, sleep
from unittest.mock import patch

import numpy as np

from app.main import App, ERROR, IDLE, INITIALIZING, LISTENING, FINALIZING
from app.streaming_engine import Session


class DesktopTests(unittest.TestCase):
    def setUp(self):
        # Collect previous Tk interpreters on the UI thread before starting workers.
        gc.collect()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = App(self.root, self.open_input, lambda: {"Test": 0}, Path(temp.name))

    def open_input(self, send, device):
        self.session = Session(send, lambda x: str(len(x)), update=.05, onset=0).start()
        return self.session

    def wait(self, condition):
        deadline = perf_counter() + 5
        while not condition():
            self.root.update()
            sleep(.01)
            self.assertLess(perf_counter(), deadline)

    def tearDown(self):
        self.app.close()
        self.root.mainloop()
        if self.app.controller:
            self.assertFalse(self.app.controller.is_alive())

    def test_start_stop_final_clear(self):
        app = self.app
        app.stop()
        self.assertEqual(app.state, IDLE)
        self.assertEqual(app.status.cget("text"), "Ready")
        app.start_button.invoke()
        self.assertEqual(app.state, INITIALIZING)
        app.start()
        self.wait(lambda: app.state == LISTENING)
        self.assertEqual(app.status.cget("text"), "Listening")
        self.assertTrue(app.selector.instate(["disabled"]))
        self.assertTrue(app.start_button.instate(["disabled"]))
        self.assertTrue(app.clear_button.instate(["disabled"]))
        self.session.feed(np.ones(800, np.float32))
        self.wait(lambda: app.value(app.preview) == "800")
        app.clear()
        self.assertEqual(app.value(app.preview), "800")
        app.stop_button.invoke()
        self.assertEqual(app.state, FINALIZING)
        self.wait(lambda: app.state == IDLE)
        self.assertEqual(app.value(app.text), "800")
        with patch.object(self.root, "clipboard_clear"), patch.object(
                self.root, "clipboard_append") as append:
            app.copy_button.invoke()
            append.assert_called_once_with("800")
            self.assertEqual(app.copy_button.cget("text"), "Copied")
        self.assertEqual(app.value(app.preview), "")
        self.assertFalse(self.session.worker.is_alive())
        app.clear_button.invoke()
        self.assertEqual(app.copy_button.cget("text"), "Copy")
        self.assertEqual(app.value(app.text), "")

    def test_stale_session(self):
        app = self.app
        app.start()
        self.wait(lambda: app.state == LISTENING)
        old = app.generation
        app.stop()
        self.wait(lambda: app.state == IDLE)
        app.start()
        app.events.put((old, dict(kind="commit", text="old")))
        self.wait(lambda: app.state == LISTENING and app.events.empty())
        self.assertEqual(app.value(app.text), "")

    def test_start_failure(self):
        def denied(send, device):
            raise PermissionError("Access denied")
        self.app.source = denied
        self.app.start()
        self.wait(lambda: self.app.state == ERROR)
        self.assertIn("Access denied", self.app.message.cget("text"))
        self.assertTrue(self.app.start_button.instate(["!disabled"]))

    def test_capture_failure(self):
        self.app.start()
        self.wait(lambda: self.app.state == LISTENING)
        self.session.fail("input overflow")
        self.wait(lambda: self.app.state == ERROR)
        self.assertIn("overflow", self.app.message.cget("text"))

    def test_close_initializing(self):
        self.app.start()
        self.app.close()
        self.assertEqual(self.app.state, FINALIZING)

    def test_motion_controls(self):
        app = self.app
        self.assertEqual(app.speed.get(), "Normal")
        app.speed.set("Off")
        phase = app.ribbon.phase
        self.root.update()
        self.assertEqual(app.ribbon.phase, phase)
        self.assertEqual(app.state, IDLE)

    def test_dpi_round_trip(self):
        self.root.update_idletasks()
        with patch("app.desktop_ui.window_dpi") as dpi:
            for value in (96, 120, 144, 192, 120, 96):
                dpi.return_value = value
                self.root.event_generate("<Configure>")
                self.root.update_idletasks()
                factor = value / 96
                self.assertEqual(self.app.ribbon.size, (round(240*factor), round(226*factor)))
                self.assertEqual(self.root.minsize(), (round(790*factor), round(630*factor)))
                self.assertEqual(self.app.ribbon.meter.coords(self.app.ribbon.bars[-1])[2],
                                 round(237*factor))
                self.assertEqual(self.app.state, IDLE)

    def test_meter_tracks_input_without_retaining_audio(self):
        app = self.app
        app.start()
        self.wait(lambda: app.state == LISTENING)
        self.session.feed(np.full(800, .05, np.float32))
        self.wait(lambda: app.ribbon.peak > 0)
        self.assertAlmostEqual(app.ribbon.peak, .5, places=5)
        self.session.feed(np.zeros(800, np.float32))
        self.wait(lambda: app.ribbon.peak == 0)
        app.stop()
        self.wait(lambda: app.state == IDLE)
        self.assertIsNone(self.session.latest_block)

    def test_no_inputs(self):
        other = tk.Toplevel(self.root)
        app = App(other, self.open_input, lambda: {})
        self.assertEqual(app.state, ERROR)
        self.assertTrue(app.start_button.instate(["disabled"]))
        self.assertIn("No input", app.message.cget("text"))
        app.close()
        self.wait(lambda: not other.winfo_exists())
