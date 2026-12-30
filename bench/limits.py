"""Verify the frontier independently at its exact switch points, including the narrow nine-credit band."""

from __future__ import annotations

import argparse
from pathlib import Path

from fork.expand import expand, replay
from fork.frontier import frontier
from fork.io import q, read, require, sha, write
from tools.cases import ROOT


def run(folder, generate=False):
    parent = read(ROOT / "results/contact/receipt.json")
    curve = frontier(parent)
    breaks = [q(r["through"]) for r in curve["stages"][:-1]]
    radii = sorted([q("0.125"), *(r + delta for r in breaks for delta in (0, q("1e-6")))])
    summary = []
    for i, r in enumerate(radii):
        path = folder / f"limit-{i}.json"
        if generate and not path.exists():
            write(path, expand(parent, r))
        doc = read(path)
        result = replay(parent, r, doc)
        plan = result["plan"]
        correct = frontier(parent, radius=r)["query"]["selection"]["minimum"]
        require(
            plan["fixed_minimum"] in (None, correct)
            and plan["adaptive_lower"] != "infinite"
            and plan["adaptive_lower"] <= correct,
            "The two proof methods contradict one another",
        )
        record = dict(
            radius=str(r),
            minimum=correct,
            generic_status=plan["status"],
            generic_fixed=plan["fixed_minimum"],
            generic_lower=plan["adaptive_lower"],
            digest=doc["certificate_sha256"],
        )
        summary.append(record)
        if generate:
            print(
                str(r),
                correct,
                plan["status"],
                plan["fixed_minimum"],
                plan["adaptive_lower"],
                flush=True,
            )
    results = dict(
        format="fork.critical-prices/1",
        parent=parent["certificate_sha256"],
        purpose="Post-review test at every closed endpoint, a millionth of a mOhm above each, and a ninth point inside the nine-credit band.",
        cases=summary,
    )
    if generate:
        write(folder / "summary.json", results)
    require(sha(results) == sha(read(folder / "summary.json")), "Changed critical points")
    print(
        "Additional critical cases",
        len(summary),
        sum(v["minimum"] == v["generic_fixed"] == v["generic_lower"] for v in summary),
        "matched",
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "results/critical")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.folder, a.generate)
