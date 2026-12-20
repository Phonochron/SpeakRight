import unittest

import numpy as np

from app.audio_processing import mono, resampler


class AudioTests(unittest.TestCase):
    def test_float_and_pcm_share_amplitude_convention(self):
        pcm = np.array([-32768, -100, 0, 100, 32767], dtype=np.int16)
        normalized = pcm.astype(np.float32) / 32768
        np.testing.assert_array_equal(mono(pcm), normalized)
        np.testing.assert_array_equal(mono(normalized[:, None]), normalized)

    def test_pcm_stereo(self):
        x = mono(np.array([[-32768, -32768], [-16384, 16384]], np.int16))
        self.assertEqual(x.dtype, np.float32)
        np.testing.assert_array_equal(x, [-1, 0])

    def test_invalid(self):
        for x in [[], [np.nan], [np.inf], [1.01], [-2.], [5], np.zeros((3, 3)),
                  np.zeros((2, 1, 1))]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                mono(x)
        with self.assertRaises(ValueError):
            resampler(0)

    def test_conversion(self):
        for rate in (44100, 48000, 8000):
            x = np.sin(np.arange(rate)*2*np.pi*440/rate).astype("float32")
            stream = resampler(rate)
            y = np.concatenate([stream.resample_chunk(x[:1234]),
                                stream.resample_chunk(x[1234:], last=True)])
            self.assertEqual(len(y), 16000)
            self.assertEqual(np.argmax(abs(np.fft.rfft(y))), 440)
