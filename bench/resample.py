"""Expose every paired resample and sign permutation used for the 3-identifier comparison."""

from __future__ import annotations

from fractions import Fraction
from itertools import product

from fork.io import plain, q, read, require, write
from tools.cases import ROOT


def report():
    s = read(ROOT / "results/bit/summary.json")
    rows = read(ROOT / "results/bit/scores.json")["rows"]
    out = {}
    names = s["cells"]
    require(len(names) == 3, "The protocol has three assessment identifiers")

    def average(cell, method, metric):
        take = [int(r[metric]) for r in rows if r["method"] == method and r["cell"] == cell]
        return Fraction(sum(take), len(take))

    for method in s["methods"]:
        out[method] = {}
        for metric in ("correct", "cost", "probes"):
            d = [average(c, "Fork", metric) - average(c, method, metric) for c in names]
            reps = [sum(u) / 3 for u in product(d, repeat=3)]
            flips = [
                sum(a * b for a, b in zip(d, seq, strict=True)) / 3
                for seq in product((-1, 1), repeat=3)
            ]
            ref = s["paired_Fork_minus_other"][method][metric]
            p = Fraction(sum(abs(f) >= abs(sum(d) / 3) for f in flips), 8)
            require(
                q(ref["two_sided_sign_p"]) == p
                and abs(q(ref["delta"]) - sum(d) / 3) <= q(".000000501"),
                "Paired effect mismatch",
            )
            require(
                all(
                    abs(q(a) - b) < q(".00000051")
                    for a, b in zip(ref["percentile95"], (min(reps), max(reps)), strict=True)
                ),
                "Cluster interval mismatch",
            )
            out[method][metric] = dict(
                identifier_differences=d,
                paired_mean=sum(d) / 3,
                replicates=reps,
                signed_effects=flips,
                two_sided_sign_p=p,
            )
    return plain(
        dict(
            format="fork.cluster-replay/1",
            orientation="Fork minus comparator. Identifiers equally weighted.",
            cells=names,
            resamples=list(product(names, repeat=3)),
            signs=list(product((-1, 1), repeat=3)),
            results=out,
        )
    )


if __name__ == "__main__":
    d = report()
    write(ROOT / "results/resamples.json", d)
    print(len(d["results"]), "methods", len(d["resamples"]), "resamples", len(d["signs"]), "signs")
