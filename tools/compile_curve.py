"""Check all sampled and critical prices again using the ordinary proof format."""

from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path

from fork import check
from fork.contact import compile_price
from fork.expand import compile_series
from fork.io import q, read, require, sha, write

from .cases import ROOT


def run(out, generate=False):
    root = ROOT / "results"
    parent = read(root / "contact/receipt.json")
    radii = {q(read(p)["radius"]) for p in (root / "contact/samples").glob("*.json")}
    radii.update(q(v["radius"]) for v in read(root / "critical/summary.json")["cases"])
    require(len(radii) == 23, "Expected 14 original and 9 additional radii")
    rows = []
    for i, r in enumerate(sorted(radii)):
        path = out / f"radius-{i:02}.json"
        if generate and not path.exists():
            write(path, compile_price(parent, r))
        cert = read(path)
        inputs = compile_series(parent, r) if r else parent["inputs"]
        result = check(cert, **inputs)
        p = result["plan"]
        require(
            p["fixed_minimum"] == p["adaptive_lower"] and p["adaptive_minimum"], "Proof incomplete"
        )
        require(all(q(x) == 0 for x in result["claim"]["gap_upper"].values()), "Nonzero gap")
        rows.append(
            dict(
                radius_mohm=str(r),
                price=p["fixed_minimum"],
                width_mW=p["upper_crossing_width"],
                proof=sha(cert),
                file=path.name,
                world_pairs=len(p["adaptive_cuts"]),
            )
        )
        if generate:
            print(
                i,
                str(r),
                p["fixed_minimum"],
                p["upper_crossing_width"],
                len(p["adaptive_cuts"]),
                flush=True,
            )
    summary = dict(
        format="fork.compiled-prices/1",
        source="After the primary comparison. The general checker validates analytical certificates without numerical search.",
        rows=rows,
    )
    if generate:
        write(out / "summary.json", summary)
    require(sha(summary) == sha(read(out / "summary.json")), "Compiled curve changed")
    print("Generic certificates with matching upper and adaptive lower", len(rows), flush=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "results/compiled")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.out, a.generate)
