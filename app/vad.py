"""Local, stateful Silero inference on 32 ms frames."""
from pathlib import Path
from time import perf_counter

import numpy as np

MODEL = Path(__file__).resolve().parents[1] / "model" / "silero" / "silero_vad.jit"


class Silero:
    frame_size = 512

    def __init__(self, probability=.5, gain=1.0):
        import torch

        self.torch = torch
        self.model = torch.jit.load(str(MODEL), map_location="cpu").eval()
        self.model.reset_states()
        self.probability = probability
        self.gain = gain
        self.elapsed = 0.
        self.frames = 0

    def __call__(self, frame):
        return self.score(frame) >= self.probability

    def score(self, frame):
        start = perf_counter()
        if len(frame) < self.frame_size:
            frame = np.pad(frame, (0, self.frame_size-len(frame)))
        if self.gain != 1:
            frame = np.clip(frame*self.gain, -1, 1)
        with self.torch.inference_mode():
            score = self.model(self.torch.from_numpy(frame), 16000).item()
        self.elapsed += perf_counter()-start
        self.frames += 1
        return score
