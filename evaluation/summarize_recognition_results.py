"""Summarize completed Phase 3 measurements and preserve trial provenance."""
import csv
import json
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw, ImageFont

from evaluation.benchmark_recognition import OUT


def plot_results(summary, timings):
    image = Image.new("RGB", (1150, 625), "white")
    draw = ImageDraw.Draw(image)
    heading = ImageFont.load_default(size=24)
    body = ImageFont.load_default(size=16)
    draw.text((32, 22), "Corpus word error rate", fill="#20211e", font=heading)
    maximum = max(.01, max(g["wer"] for g in summary.values())) * 1.12
    names = {"clean": "Clean batch", "noise20": "20 dB batch",
             "noise10": "10 dB batch", "incremental": "Clean incremental"}
    for i, (key, group) in enumerate(summary.items()):
        y = 75+i*48
        end = 190+int(group["wer"]/maximum*690)
        draw.text((32, y+3), names[key], fill="#20211e", font=body)
        draw.rectangle((190, y, end, y+25), fill="#9d341e" if key == "incremental" else "#375465")
        draw.text((end+9, y+3), f"{group['wer']:.2%} (n={group['samples']})",
                  fill="#20211e", font=body)

    draw.text((32, 291), "Time to first partial by session", fill="#20211e", font=heading)
    present = [r["first_partial_s"] for r in timings if r["first_partial_s"] is not None]
    limit = max(1, max(present, default=0))
    for y, key, label, color in [(355, "paced_replay", "Paced replay", "#375465"),
                                 (445, "physical_phase_2_2", "Physical microphone", "#9d341e")]:
        selected = [r for r in timings if r["source"] == key]
        values = [r["first_partial_s"] for r in selected if r["first_partial_s"] is not None]
        draw.text((32, y-8), label, fill="#20211e", font=body)
        draw.line((210, y, 1010, y), fill="#b4b4ac", width=2)
        for i, seconds in enumerate(values):
            x = 210+int(800*seconds/limit)
            offset = (i % 3-1)*13
            draw.ellipse((x-5, y+offset-5, x+5, y+offset+5), fill=color)
        draw.text((210, y+26), f"Shown {len(values)} of {len(selected)} sessions", fill="#20211e", font=body)
    for i in range(6):
        x = 210+160*i
        draw.text((x, 516), f"{limit*i/5:.1f} s", fill="#20211e", font=body)
    draw.text((32, 568), "Batch and incremental use the same 24 FLEURS clips. "
              "Sessions without a partial are omitted from the dots.", fill="#20211e", font=body)
    image.save(OUT/"metrics.png")


def main():
    rows = [json.loads(line) for line in (OUT/"predictions.jsonl").read_text(encoding="utf-8").splitlines()]
    summary = json.loads((OUT/"summary.json").read_text())
    assert len(rows) == sum(group["samples"] for group in summary.values())
    fields = ("capture_s", "first_partial_s", "preview_count", "intervals_s", "stop_to_final_s",
              "rejected_frames", "peak_blocks", "overload")
    timings = []
    for row in rows:
        if row["condition"] == "incremental":
            timings.append(dict(source="paced_replay", trial=row["row"], **{k: row[k] for k in fields}))
    physical = Path("results/technical")
    sessions = [(p.stem, json.loads(p.read_text())) for p in sorted((physical/"phase_2_2_live").glob("S*.json"))]
    sessions.append(("quiet_retry", json.loads((physical/"phase_2_2_quiet_retry/phase_2_microphone.json").read_text())))
    for name, data in sessions:
        timings.append(dict(source="physical_phase_2_2", trial=name, capture_s=data["duration_s"],
                            preview_count=len(data["partials_s"]),
                            **{k: data[k] for k in fields if k not in ("capture_s", "preview_count")}))
    with (OUT/"latency.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=("source", "trial", *fields))
        writer.writeheader()
        writer.writerows(timings)
    stats = {}
    for source in ("paced_replay", "physical_phase_2_2"):
        group = [r for r in timings if r["source"] == source]
        metrics = {}
        for key in ("capture_s", "first_partial_s", "preview_count", "intervals_s", "stop_to_final_s"):
            samples = [n for r in group for n in (r[key] if key == "intervals_s" else [r[key]]) if n is not None]
            metrics[key] = dict(n=len(samples), median=median(samples), min=min(samples),
                                max=max(samples)) if samples else dict(n=0)
        stats[source] = dict(sessions=len(group), **metrics,
                             rejected_frames=sum(r["rejected_frames"] for r in group),
                             overloads=sum(r["overload"] for r in group))
    (OUT/"responsiveness.json").write_text(json.dumps(stats, indent=2))
    plot_results(summary, timings)

    selected = []
    for key in ("substitutions", "deletions", "insertions"):
        row = next((r for r in rows if r["condition"] == "clean" and r[key]), None)
        if row:
            selected.append((key.capitalize(), row))
    clean = {r["row"]: r for r in rows if r["condition"] == "clean"}
    def total(r):
        return sum(r[k] for k in ("substitutions", "deletions", "insertions"))
    for condition in ("noise10", "incremental"):
        row = max((r for r in rows if r["condition"] == condition),
                  key=lambda r: total(r)-total(clean[r["row"]]))
        selected.append((condition + " compared with clean", row))
    lines = ["# Observed recognition errors", "",
             "Examples come from the saved alignments. An alignment does not establish a causal mechanism.",
             "No clip-level speech activity labels are available to attribute errors to VAD.", ""]
    for title, row in selected:
        lines.extend([f"## {title} on row {row['row']}", "", f"> Reference — {row['reference']}",
                      f"> Prediction — {row['prediction']}", "",
                      f"S {row['substitutions']}, D {row['deletions']}, I {row['insertions']}.", ""])
        if row["condition"] != "clean":
            baseline = clean[row["row"]]
            lines.extend([f"> Clean prediction — {baseline['prediction']}", "",
                          f"Clean errors {total(baseline)}. Condition errors {total(row)}.", ""])
    (OUT/"error_analysis.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
