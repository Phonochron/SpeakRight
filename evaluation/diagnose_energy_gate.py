"""Check which FLEURS clips could satisfy the original live speech gate."""
import csv
import io
import json

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from evaluation.benchmark_recognition import OUT, SHARD


def main():
    with (OUT/"dataset_manifest.csv").open(encoding="utf-8") as stream:
        manifest = list(csv.DictReader(stream))
    table = pq.read_table(SHARD, columns=["audio"])
    with (OUT/"predictions.jsonl").open(encoding="utf-8") as stream:
        predictions = {r["row"]: r for r in map(json.loads, stream)
                       if r["condition"] == "incremental"}
    diagnostics = []
    for item in manifest:
        row = int(item["row"])
        audio, _ = sf.read(io.BytesIO(table["audio"][row].as_py()["bytes"]), dtype="float32")
        levels = [float(np.sqrt(np.mean(audio[i:i+800]**2))) for i in range(0, len(audio), 800)]
        consecutive = longest = 0
        for level in levels:
            consecutive = consecutive+1 if level > .008 else 0
            longest = max(longest, consecutive)
        diagnostics.append(dict(row=row, role=item["role"], max_rms=max(levels),
                                longest_run_blocks=longest,
                                empty=not predictions[row]["prediction"] if row in predictions else None))
    (OUT/"gate_diagnostics.json").write_text(json.dumps(diagnostics, indent=2))


if __name__ == "__main__":
    main()
