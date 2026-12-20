import unittest
from threading import Event
from unittest.mock import patch

import numpy as np

from app.streaming_engine import Session, microphone

VOICE = np.full(800, 0.25, np.float32)


class EngineTests(unittest.TestCase):
    def test_vad_uses_fixed_frames_and_preserves_preroll(self):
        sizes = []
        received = []

        class Gate:
            frame_size = 512

            def __call__(self, x):
                sizes.append(len(x))
                return np.max(x) > .1

        def decode(x):
            received.append(x.copy())
            return "speech"

        session = Session(lambda e: None, decode, vad=Gate()).start()
        for block in [VOICE*0]*20+[VOICE]*3+[VOICE*0]*2:
            self.assertTrue(session.feed(block))
        self.assertEqual(session.stop(), "speech")
        self.assertTrue(all(n == 512 for n in sizes[:-1]))
        self.assertEqual(sum(sizes), 25*800)
        self.assertGreater(np.argmax(received[0] > .1), 3500)
        self.assertEqual(np.count_nonzero(received[0]), 2400)
        self.assertTrue(np.all(received[0][-1600:] == 0))

    def test_vad_suppresses_high_energy_without_speech_decision(self):
        class Gate:
            frame_size = 512

            def __call__(self, x):
                return False

        decoder = unittest.mock.Mock()
        session = Session(lambda e: None, decoder, vad=Gate()).start()
        for _ in range(40):
            self.assertTrue(session.feed(VOICE))
        self.assertEqual(session.stop(), "")
        decoder.assert_not_called()

    def test_vad_continuous_speech_across_window_boundary(self):
        class Gate:
            frame_size = 512

            def __call__(self, x):
                return True

        lengths = []
        def decode(x):
            lengths.append(len(x))
            return "segment"

        session = Session(lambda e: None, decode, vad=Gate(), window=1, update=.5).start()
        for _ in range(41):
            self.assertTrue(session.feed(VOICE))
        self.assertEqual(session.stop(), "segment segment segment")
        self.assertEqual(lengths.count(16000), 2)
        self.assertEqual(lengths[-1], 800)

    def test_calibrated_gate_preserves_quiet_onset_and_tail(self):
        quiet = VOICE * .006
        background = VOICE * .002
        decoded = []
        def decode(samples):
            decoded.append(samples.copy())
            return "quiet speech"

        events = []
        session = Session(events.append, decode, threshold=.001).start()
        for block in (background, quiet, quiet, background):
            self.assertTrue(session.feed(block))
        self.assertEqual(session.stop(), "quiet speech")
        np.testing.assert_array_equal(decoded[0], np.concatenate(
            [background, quiet, quiet, background]))
        self.assertEqual(events[-1]["kind"], "final")

    def test_calibrated_gate_rejects_low_noise_and_spike(self):
        noise = np.random.default_rng(42).normal(0, .0005, 800).astype(np.float32)
        decoder = unittest.mock.Mock()
        session = Session(lambda e: None, decoder, threshold=.001).start()
        for block in (noise, VOICE, noise, noise):
            self.assertTrue(session.feed(block))
        self.assertEqual(session.stop(), "")
        decoder.assert_not_called()

    def test_silence_and_isolated_spike_skip_decode(self):
        for blocks in ([VOICE*0]*20, [VOICE*.02]*20, [VOICE*0, VOICE, VOICE*0]):
            decoder = unittest.mock.Mock(return_value="unexpected")
            session = Session(lambda e: None, decoder).start()
            for block in blocks:
                session.feed(block)
            self.assertEqual(session.stop(), "")
            decoder.assert_not_called()

    def test_quiet_input_preserves_edges_and_pauses(self):
        calls = []
        def decode(x):
            calls.append(x.copy())
            return "speech"
        quiet = VOICE*.04
        silence = VOICE*0
        session = Session(lambda e: None, decode, silence=.15).start()
        for block in [silence, quiet, quiet, silence, silence, silence,
                      quiet, quiet, silence]:
            session.feed(block)
        self.assertEqual(session.stop(), "speech speech")
        self.assertEqual(len(calls), 2)
        np.testing.assert_array_equal(calls[0][:2400], np.concatenate([silence, quiet, quiet]))
        np.testing.assert_array_equal(calls[1][-800:], silence)

    def test_live_replacement_and_final(self):
        events = []
        ready = Event()

        def record(event):
            events.append(event)
            ready.set()

        session = Session(record, lambda x: str(len(x)), update=.05, onset=0).start()
        try:
            for _ in range(2):
                ready.clear()
                session.feed(VOICE)
                self.assertTrue(ready.wait(2))
        finally:
            text = session.stop()
        self.assertEqual(text, "1600")
        self.assertEqual([e["kind"] for e in events], ["partial", "partial", "commit", "final"])
        self.assertFalse(session.worker.is_alive())
        self.assertEqual(session.stop(), text)
        self.assertEqual(len(events), 4)

    def test_long_continuous(self):
        sizes = []
        def decode(x):
            sizes.append(len(x))
            return "yes"
        session = Session(lambda e: None, decode, window=30, update=29.99, capacity=1300).start()
        for _ in range(1201):
            self.assertTrue(session.feed(VOICE))
        self.assertEqual(session.stop(), "yes yes yes")
        self.assertEqual(sizes, [480000, 480000, 800])

    def test_silence(self):
        session = Session(lambda e: None, lambda x: "unexpected", silence=.1).start()
        for _ in range(5):
            session.feed(VOICE * 0.001)
        self.assertEqual(session.stop(), "")

    def test_pause_and_flush(self):
        session = Session(lambda e: None, lambda x: "hi", silence=.1, onset=0).start()
        for x in (VOICE, VOICE*0, VOICE*0, VOICE):
            session.feed(x)
        self.assertEqual(session.stop(), "hi hi")

    def test_capture_during_decode_and_overload(self):
        entered, release = Event(), Event()
        events = []
        def slow(x):
            entered.set()
            release.wait(3)
            return "ok"
        session = Session(events.append, slow, update=.05, onset=0, capacity=2).start()
        try:
            session.feed(VOICE)
            self.assertTrue(entered.wait(2))
            self.assertTrue(session.feed(VOICE))
            self.assertTrue(session.feed(VOICE))
            self.assertFalse(session.feed(VOICE))
        finally:
            release.set()
        with self.assertRaisesRegex(RuntimeError, "queue full"):
            session.stop()
        self.assertEqual((session.peak, session.rejected), (2, 800))
        self.assertEqual(events[-1]["kind"], "error")

    def test_inference_failure(self):
        def broken(x):
            raise ValueError("decoder failed")
        session = Session(lambda e: None, broken, onset=0).start()
        session.feed(VOICE)
        with self.assertRaisesRegex(RuntimeError, "decoder failed"):
            session.stop()
        self.assertFalse(session.worker.is_alive())

    def test_isolation(self):
        first = Session(lambda e: None, lambda x: "old", onset=0).start()
        first.feed(VOICE)
        self.assertEqual(first.stop(), "old")
        with self.assertRaises(RuntimeError):
            first.start()
        with self.assertRaises(RuntimeError):
            first.feed(VOICE)
        self.assertEqual(Session(lambda e: None, str).start().stop(), "")

    def test_limits(self):
        for settings in [dict(window=31), dict(update=0), dict(capacity=0)]:
            with self.assertRaises(ValueError):
                Session(print, str, **settings)
        session = Session(lambda e: None, str).start()
        self.assertFalse(session.feed(np.zeros(801)))
        with self.assertRaises(RuntimeError):
            session.stop()

    def test_resampled_tail(self):
        lengths = []
        def decode(x):
            lengths.append(len(x))
            return "word"
        session = Session(lambda e: None, decode, rate=48000, onset=0).start()
        session.feed(np.full((2400, 2), 15000, np.int16))
        session.stop()
        self.assertEqual(lengths, [800])

    @patch("sounddevice.query_devices", return_value={"default_samplerate": 16000})
    @patch("sounddevice.InputStream")
    def test_device_lifecycle(self, stream, query):
        session = microphone(lambda e: None, decode=str)
        session.stop()
        stream.return_value.close.assert_called_once()
        stream.return_value.start.side_effect = PermissionError("denied")
        with self.assertRaisesRegex(RuntimeError, "denied"):
            microphone(lambda e: None, decode=str)
        self.assertEqual(stream.return_value.close.call_count, 2)

    @patch("sounddevice.query_devices", return_value={"default_samplerate": 16000})
    @patch("sounddevice.InputStream")
    def test_disconnect(self, stream, query):
        events = []
        session = microphone(events.append, decode=str)
        stream.call_args.kwargs["finished_callback"]()
        with self.assertRaisesRegex(RuntimeError, "disconnected"):
            session.stop()
        self.assertTrue(events[-1]["incomplete"])
        stream.return_value.close.assert_called_once()

    @patch("sounddevice.query_devices", side_effect=ValueError("missing"))
    def test_no_device(self, query):
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            microphone(print, decode=str)

    @patch("sounddevice.query_devices", return_value={"default_samplerate": 16000})
    @patch("sounddevice.InputStream")
    def test_device_overflow(self, stream, query):
        import sounddevice as sd
        session = microphone(lambda e: None, decode=str)
        callback = stream.call_args.kwargs["callback"]
        with self.assertRaises(sd.CallbackAbort):
            callback(VOICE, len(VOICE), None, "input overflow")
        with self.assertRaisesRegex(RuntimeError, "input overflow"):
            session.stop()
        self.assertEqual(session.accepted, 0)

    def test_stop_during_decode(self):
        entered, release = Event(), Event()
        events = []
        def slow(x):
            entered.set()
            release.wait(2)
            return str(len(x))
        session = Session(events.append, slow, update=.05, onset=0).start()
        session.feed(VOICE)
        self.assertTrue(entered.wait(2))
        session.feed(VOICE)
        release.set()
        self.assertEqual(session.stop(), "1600")
        self.assertEqual(events[-1], dict(kind="final", text="1600"))
