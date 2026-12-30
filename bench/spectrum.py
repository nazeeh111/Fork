"""Post-score radius audit using all 41 shared frequencies, including hidden targets.

This study has no predictive status. Its reference is a noisy spectrum. It asks
how much simultaneous discrepancy a proposed envelope must tolerate to explain it.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from fork.io import q, read, require, sha, write
from fork.margin import check_margin, margin
from tools.cases import ROOT, archive_rows

from .adequacy import all_common

OUT = ROOT / "results/spectrum"


def inputs(record, expanded):
    x = all_common(record)
    for v in x["evidence"]["observations"]:
        v["error"] = 0
    x["evidence"]["reference"] = (
        "BIT-EIS. Post-score common sweep, includes reserved frequencies. Zero base radius to estimate total discrepancy."
    )
    if expanded:
        x["design"]["plant"]["blocks"].append(
            dict(id="lossy-lead", mode="RL", pole_hz=["0.1", 100000], cap=12, stage=2)
        )
    return x


def run(folder, group, expanded, generate):
    ex = archive_rows(group)
    style = "lead" if expanded else "base"
    rows = []
    for name, record in ex.items():
        i = inputs(record, expanded)
        path = folder / style / (name + ".json")
        if not path.exists():
            require(generate, "Missing radius certificate")
            doc = margin(**i, grid=32, steps=16)
            write(path, doc)
        d = read(path)
        outcome = check_margin(d, **i)
        lo, hi = outcome["extra_error"]
        label = (
            "excluded"
            if q(lo) > q(".32")
            else "compatible"
            if hi and q(hi) <= q(".32")
            else "inconclusive"
        )
        rows.append(
            dict(
                run=name,
                cell=record[0]["cell"],
                status=label,
                distance=[lo, hi],
                sha256=d["sha256"],
            )
        )
        if generate:
            print(style, name, label, lo, hi, flush=True)
    hi = [float(q(x["distance"][1])) for x in rows if x["distance"][1] is not None]
    lo = [float(q(x["distance"][0])) for x in rows]
    cfg = dict(
        format="fork.spectrum/1",
        experiment="Post-score appendix. 41-frequency panel. No prediction claims.",
        deviation_mohm="0.32",
        split=group,
        variant=style,
        counts=dict(Counter(x["status"] for x in rows)),
        median_enclosure=[str(median(lo)), str(median(hi)) if len(hi) == len(lo) else None],
        rows=rows,
    )
    info = folder / (group + "-" + style + ".json")
    if generate:
        write(info, cfg)
    else:
        require(sha(read(info)) == sha(cfg), "Spectrum aggregate changed")
    print(group, style, cfg["counts"], cfg["median_enclosure"], flush=True)
    return cfg


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=OUT)
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    for exp in (False, True):
        for s in ("assessment", "development"):
            run(a.folder, s, exp, a.generate)
