"""One session per recording. Call stop from the controller, outside the worker."""
from queue import Empty, Full, Queue
from threading import Event, Lock, Thread
from time import perf_counter

import numpy as np

from .audio_processing import RATE, mono, resampler


class Session:
    def __init__(self, emit, decode=None, *, rate=RATE, window=12, update=1,
                 silence=0.8, threshold=0.008, capacity=200, onset=0.08, vad=None):
        if not (0.05 <= update < window <= 30 and 0 < silence <= 30
                and 0 <= threshold < 1 and 0 <= onset <= window
                and isinstance(capacity, int) and capacity > 0):
            raise ValueError("Invalid streaming settings")
        self.converter = resampler(rate)
        self.vad = vad
        self.vad_tail = np.empty(0, dtype=np.float32)
        if decode is None:
            from inference import transcribe
            decode = transcribe
        self.emit, self.decode = emit, decode
        self.rate, self.block = rate, rate // 20
        self.audio = np.empty(round(window * RATE), dtype=np.float32)
        self.step = round(update * RATE)
        self.pause, self.threshold = round(silence * RATE), threshold
        self.onset = round(onset * RATE)
        if vad is not None:
            frame = vad.frame_size
            self.preroll_limit = 4096 + max(frame, (self.onset+frame-1)//frame*frame) - 1
        self.queue = Queue(capacity)
        self.done = Event()
        self.capture = Lock()
        self.worker = Thread(target=self._run, name="SpeakRight")
        self.stream = None
        self.error = None
        self.peak = self.rejected = self.accepted = 0
        self.latest_block = None
        self.segment = self.size = self.quiet = self.last = 0
        self.voiced = False
        self.continuing = False
        self.above = 0
        self.committed = []

    def start(self):
        if self.done.is_set() or self.worker.ident is not None:
            raise RuntimeError("Create a new session for each recording")
        self.worker.start()
        return self

    def fail(self, reason):
        self.error = self.error or str(reason) or "Stream failed"
        self.done.set()

    def feed(self, block):
        if self.worker.ident is None:
            raise RuntimeError("Session is inactive")
        if not self.capture.acquire(blocking=False):
            self.fail("Concurrent capture, audio lost")
            return False
        try:
            if self.done.is_set():
                raise RuntimeError("Session is inactive")
            return self._enqueue(block)
        finally:
            self.capture.release()

    def _enqueue(self, block):
        if not (isinstance(block, np.ndarray) and block.ndim in (1, 2)
                and 1 <= len(block) <= self.block
                and block.size <= self.block * 2 and block.dtype.itemsize <= 8):
            self.fail("Invalid capture block")
            return False
        try:
            snapshot = block.copy()
            self.queue.put_nowait(snapshot)
            self.latest_block = snapshot
        except Full:
            self.rejected += len(block)
            self.fail("Capture queue full, audio lost")
            return False
        self.accepted += len(block)
        self.peak = max(self.peak, self.queue.qsize())
        return True

    def stop(self):
        with self.capture:
            self.done.set()
            self.latest_block = None
        if self.worker.ident is not None:
            self.worker.join()
        if self.error:
            raise RuntimeError(self.error)
        return " ".join(self.committed)

    def _publish(self, kind):
        start = perf_counter()
        text = self.decode(self.audio[:self.size]).strip()
        elapsed = perf_counter() - start
        if kind == "commit" and text:
            self.committed.append(text)
        self.preview = text
        self.last = self.size
        self.emit(dict(kind=kind, segment=self.segment, text=text,
                       audio_s=self.size / RATE, inference_s=elapsed,
                       backlog=self.queue.qsize()))

    def _finish(self, continuous=False):
        carry = continuous and self.voiced and self.quiet == 0
        if self.voiced:
            if self.last == self.size:
                if self.preview:
                    self.committed.append(self.preview)
                self.emit(dict(kind="commit", segment=self.segment, text=self.preview))
            else:
                self._publish("commit")
            self.segment += 1
        self.size = self.last = self.quiet = 0
        self.voiced = False
        self.continuing = carry
        self.above = 0

    def _consume(self, x, decision=None):
        while len(x):
            n = min(800, len(x), len(self.audio) - self.size)
            chunk, x = x[:n], x[n:]
            self.audio[self.size:self.size+n] = chunk
            self.size += n
            loud = (np.sqrt(np.mean(chunk ** 2)) > self.threshold
                    if decision is None else decision)
            if loud:
                self.above += n
                self.voiced |= self.continuing or self.above >= self.onset
                self.quiet = 0
            else:
                self.above = 0
                self.continuing = False
                self.quiet += n
            if self.vad is not None and not self.voiced and self.size > self.preroll_limit:
                # Keep room for the confirmed onset plus 256 ms of earlier audio.
                start = self.size - self.preroll_limit
                self.audio[:self.preroll_limit] = self.audio[start:self.size].copy()
                self.size = self.preroll_limit
            if self.size == len(self.audio) or (self.quiet >= self.pause and
                                                 (self.voiced or self.vad is None)):
                self._finish(continuous=self.size == len(self.audio))
            elif (loud and self.voiced and self.size - self.last >= self.step
                  and self.queue.empty() and not self.done.is_set()):
                self._publish("partial")

    def _process(self, x, final=False):
        if self.vad is None:
            self._consume(x)
            return
        wave = np.concatenate((self.vad_tail, x))
        step = self.vad.frame_size
        end = len(wave) if final else len(wave)//step*step
        for start in range(0, end, step):
            frame = wave[start:start+step]
            self._consume(frame, self.vad(frame))
        self.vad_tail = wave[end:].copy()

    def _run(self):
        try:
            while not self.done.is_set() or not self.queue.empty():
                try:
                    x = mono(self.queue.get(timeout=0.05))
                except Empty:
                    continue
                if self.converter:
                    x = self.converter.resample_chunk(x).clip(-1, 1)
                self._process(x)
            if self.converter:
                tail = self.converter.resample_chunk(np.empty(0, np.float32), last=True)
            else:
                tail = np.empty(0, dtype=np.float32)
            self._process(tail.clip(-1, 1), final=True)
            self._finish()
        except Exception as exc:
            self.fail(exc)
        finally:
            if self.stream is not None:
                try:
                    self.stream.close()
                except Exception as exc:
                    self.fail(exc)
            if self.error:
                self.emit(dict(kind="error", text=self.error, incomplete=True))
            else:
                self.emit(dict(kind="final", text=" ".join(self.committed)))


def microphone(emit, device=None, **settings):
    import sounddevice as sd

    try:
        info = sd.query_devices(device, "input")
    except (ValueError, sd.PortAudioError) as exc:
        raise RuntimeError(f"Microphone unavailable: {exc}") from exc
    session = Session(emit, rate=int(info["default_samplerate"]), **settings)

    def callback(data, frames, timing, status):
        if status:
            session.fail(f"Microphone status: {status}")
        if session.done.is_set():
            raise sd.CallbackAbort
        try:
            accepted = session.feed(data)
        except RuntimeError:
            raise sd.CallbackAbort from None
        if not accepted:
            raise sd.CallbackAbort

    def finished():
        if not session.done.is_set():
            session.fail("Microphone disconnected")

    try:
        session.stream = sd.InputStream(
            device=device, samplerate=session.rate, channels=1, dtype="float32",
            blocksize=session.block, callback=callback, finished_callback=finished)
        session.start()
        session.stream.start()
    except Exception as exc:
        session.fail(exc)
        if session.worker.ident is None:
            if session.stream is not None:
                session.stream.close()
            raise
        session.stop()
    return session
