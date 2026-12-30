"""Post-score diagnostic. Expose all 41 common complex points, including the targets."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from fork.io import q, read, require, sha, write
from fork.margin import check_margin, margin
from tools.cases import ROOT, archive_rows, cell, observation


def all_common(record):
    inputs = cell(record)
    rows = record[1]
    require(len(rows) >= 41, "Missing common frequencies")
    inputs["design"]["plant"]["tones_hz"] = {f"f{i}": rows[i]["frequency_hz"] for i in range(41)}
    e = inputs["evidence"]
    e["reference"] = (
        "Post-score BIT-EIS common 1 Hz to 10 kHz sweep. Includes both reserved responses. Original radius 0.32 mOhm."
    )
    e["observations"] = [
        v
        for i, row in enumerate(rows[:41])
        for v in observation(f"f{i}", row["re_mohm"], row["im_mohm"], "0.32")
    ]
    inputs["budget"]["actions"] = []
    return inputs


def run(out, split, generate):
    examples = archive_rows(split)
    records = []
    for k, rec in examples.items():
        path = out / split / (k + ".json")
        data = all_common(rec)
        if path.is_file():
            doc = read(path)
        else:
            require(generate, "No margin for " + k)
            doc = margin(**data, grid=32, steps=14)
            write(path, doc)
        r = check_margin(doc, **data)
        row = dict(
            run=k,
            cell=rec[0]["cell"],
            status=r["status"],
            bounds=r["extra_error"],
            conflict=r["limiting_channels"],
            id=sha(doc),
        )
        records.append(row)
        if generate:
            print(k, row["status"], row["bounds"], flush=True)

    def middle(j):
        a = [float(q(x["bounds"][j])) for x in records if x["bounds"][j] is not None]
        return round(median(a), 7) if len(a) == len(records) else None

    result = dict(
        scope="Post-score full common sweep. No selector had access to these complete sweeps during the assessment.",
        format="fork.adequacy/1",
        split=split,
        n=len(records),
        original_mohm="0.32",
        median_extra_mohm=[middle(0), middle(1)],
        counts=dict(Counter(x["status"] for x in records)),
        rows=records,
    )
    if generate:
        write(out / (split + ".json"), result)
    else:
        require(sha(result) == sha(read(out / (split + ".json"))), "Diagnostic summary changed")
    print(split, result["counts"], result["median_extra_mohm"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "results/adequacy")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    for group in ["assessment", "development"]:
        run(a.folder, group, a.generate)
