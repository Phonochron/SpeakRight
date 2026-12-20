"""Play a public, low-level FLEURS clip through the actual Tk rehearsal workflow."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import pyarrow.parquet as pq

from app.main import ERROR, IDLE, LISTENING, tk, ui
from app.rehearsal import prepare_decoder
from app.streaming_engine import Session
from app.studio import Studio
from app.voice_activity import Silero
from evaluation.calibrate_gate import load_audio
from evaluation.benchmark_recognition import SHARD, errors
from evaluation.validate_studio import OUT


def main(output=OUT, review_hold=1200, cues=False, capture=False):
    row = 361
    table = pq.read_table(SHARD, columns=["audio", "raw_transcription"])
    clip = load_audio(table, row)
    reference = table["raw_transcription"][row].as_py()
    decoder = prepare_decoder(())
    audio_session = None

    def source(emit, device):
        nonlocal audio_session
        audio_session = Session(emit, decode=decoder, vad=Silero()).start()
        return audio_session

    ui.enable_high_dpi()
    root = tk.Tk()
    app = Studio(root, source=source, inputs=lambda: {"FLEURS replay": 0}, results=output)
    app.script = reference
    app.update_brief()
    if cues:
        app.toggle_cues()
    offset = 0
    previews = set()
    observations = {}
    deadline = perf_counter()+100

    def tick():
        nonlocal offset
        if app.state == ERROR or perf_counter() > deadline:
            observations["error"] = app.message.cget("text") or "Timed out"
            app.close()
            return
        if app.state == LISTENING:
            text = app.value(app.preview)
            if text and app.preview.winfo_ismapped():
                previews.add(text)
                observations["cues_visible_during_preview"] = bool(app.cue_panel.winfo_ismapped())
                if capture and "live_screenshot" not in observations:
                    from PIL import ImageGrab
                    handle = int(root.wm_frame(), 0)
                    try:
                        root.update_idletasks()
                        ImageGrab.grab(window=handle).save(output/"live_stage.png")
                        observations["live_screenshot"] = True
                    except OSError as exc:
                        observations["live_screenshot"] = False
                        observations["screenshot_error"] = str(exc)
            elapsed = perf_counter()-app.started
            while offset < len(clip):
                block = clip[offset:offset+audio_session.block]
                if (offset+len(block))/16000 > elapsed:
                    break
                if not audio_session.feed(block):
                    break
                offset += len(block)
            if offset == len(clip):
                app.stop_button.invoke()
        elif app.state == IDLE and app.final_at is not None:
            observations.update(row=row, accepted_samples=offset,
                                distinct_visible_previews=len(previews), prediction=app.original,
                                engine_released=not audio_session.worker.is_alive(),
                                **errors(reference, app.original))
            app.review_button.invoke()
            observations["review_opened"] = root.grab_current() is not None
            root.after(review_hold, app.close)
            return
        root.after(16, tick)

    output.mkdir(parents=True, exist_ok=True)
    root.after(300, app.start_button.invoke)
    root.after(350, tick)
    root.mainloop()
    (output/"desktop_replay.json").write_text(json.dumps(observations, indent=2), encoding="utf-8")
    print(observations, flush=True)
    assert not observations.get("error") and observations["review_opened"]
    assert observations["distinct_visible_previews"] > 0 and observations["prediction"]
    if cues:
        assert observations["cues_visible_during_preview"]
    if capture:
        assert observations["live_screenshot"]
    assert observations["engine_released"] and offset == len(clip)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--review-hold", type=int, default=1200, help="Delay in milliseconds before closing review.")
    parser.add_argument("--cues", action="store_true", help="Verify the script cue panel during replay.")
    parser.add_argument("--capture", action="store_true", help="Capture the Windows stage during a live preview.")
    args = parser.parse_args()
    main(args.output, max(0, args.review_hold), args.cues, args.capture)
