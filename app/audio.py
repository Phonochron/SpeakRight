import numpy as np
import soxr

RATE = 16000


def mono(block):
    x = np.asarray(block)
    if x.ndim not in (1, 2) or not x.size or (x.ndim == 2 and x.shape[1] > 2):
        raise ValueError("Expected nonempty mono or stereo audio")
    if x.dtype == np.int16:
        x = x.astype(np.float32) / 32768
    elif x.dtype.kind != "f":
        raise ValueError("Expected PCM16 or floating point")
    if not np.isfinite(x).all() or np.max(np.abs(x)) > 1:
        raise ValueError("Invalid amplitude")
    x = x.astype(np.float32, copy=False)
    return x if x.ndim == 1 else x.mean(axis=1)


def resampler(rate):
    if not isinstance(rate, int) or not 8000 <= rate <= 192000:
        raise ValueError("Unsupported sample rate")
    if rate != RATE:
        return soxr.ResampleStream(rate, RATE, 1, dtype="float32")
