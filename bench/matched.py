"""Account for an original endpoint-rounding defect with paired regeneration.

The initial-site bug affected the five assignments listed below identically
across all three rules. Keep the first analysis and replace only those
groups in the corrected comparison. Reject every count or method mismatch.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
from random import Random

from fork.io import read, require, sha, write
from fork.model import build
from fork.search import Oracle
from fork.seeding import seed as relocate

from .seeding import PLAN, ROOT, one, scenario, statistics

FIRST = ROOT / "results/seeding"
CORRECTED = ROOT / "results/matched"
AFFECTED = {(6, 8294), (8, 7163), (8, 5031), (10, 7163), (12, 7163)}
ORIGINAL = "aa859b7b51626480ed1bd39413d0bed928b58d46cb08ecd0240b38ab4d6ca772"


def verify_counts(n, seed, rule):
    x = scenario(n, seed)
    m = build(**x)
    group = m.groups[0]
    a, b = group.lo, group.hi
    # The historical geometric grid rounded both endpoints before inserting
    # the exact endpoints. Reconstruct only the number of distinct sites.
    from fractions import Fraction as Q

    initial = [Q(format(float(a) * float(b / a) ** (i / (n - 1)), ".10g")) for i in range(n)]
    original = len({a, b} | {v for v in initial if a < v < b})
    require(original == n + int((n, seed) in AFFECTED), "Unexpected original grid")
    oracle = Oracle(m, grid=n - 1)
    relocate(oracle, m, x["design"]["plant"], rule, seed)
    sites = oracle.sites[group]
    require(
        len(sites) == n and min(sites) == a and max(sites) == b, "New grid count or range changed"
    )
    return original


def run(first, out, generate=False, repairs_only=False):
    old = ROOT / "results/seeding-sources.zip"
    require(sha256(old.read_bytes()).hexdigest() == ORIGINAL, "Original benchmark snapshot changed")
    config = read(PLAN)
    rows = []
    hits = []
    if generate:
        from fork import verify
        from tools.octaves import instance

        from .scaling import snapshot

        write(
            out / "config.json",
            dict(runtime=snapshot(), plan=sha(config), affected=sorted(AFFECTED), source=ORIGINAL),
        )
        verify(**instance(2, 40), steps=1)
    cfg = read(out / "config.json")
    require(
        cfg["affected"] == [list(z) for z in sorted(AFFECTED)]
        and cfg["plan"] == sha(config)
        and cfg["source"] == ORIGINAL,
        "Correction changed",
    )
    if not repairs_only:
        require(
            read(first / "config.json")["runtime"] == cfg["runtime"], "Mismatched numerical runtime"
        )
    for n in config["counts"]:
        for key in config["seeds"]:
            affected = (n, key) in AFFECTED
            if repairs_only and not affected:
                continue
            order = list(config["rules"])
            Random(10 * n + key).shuffle(order)
            for rule in order:
                count = verify_counts(n, key, rule)
                d = one(out if affected else first, n, key, rule, generate and affected)
                d.update(first_grid=count, corrected_grid=n, regenerated=affected)
                rows.append(d)
                if generate:
                    print(n, key, rule, count, n, d["status"], d["solver_ms"], flush=True)
    if repairs_only:
        return
    for rule in config["rules"]:
        for ref in rows:
            if ref["rule"] != rule:
                continue
            base = next(
                r
                for r in rows
                if r["seed"] == ref["seed"] and r["n"] == ref["n"] and r["rule"] == "workload"
            )
            if ref["status"] == base["status"] == "ambiguous":
                hits.append(
                    dict(
                        n=ref["n"],
                        seed=ref["seed"],
                        rule=rule,
                        ratio=round(float(ref["solver_ms"]) / float(base["solver_ms"]), 5),
                    )
                )
    result = dict(
        format="fork.support-cost/1",
        plan=sha(config),
        original=sha(read(first / "summary.json")),
        results=statistics(rows, config),
        matched_ratios=hits,
        rows=rows,
    )
    if generate:
        write(out / "summary.json", result)
    require(sha(read(out / "summary.json")) == sha(result), "Corrected record changed")
    print(result["results"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--first", type=Path, default=FIRST)
    p.add_argument("--out", type=Path, default=CORRECTED)
    p.add_argument("--generate", action="store_true")
    p.add_argument("--repairs-only", action="store_true")
    args = p.parse_args()
    run(args.first, args.out, args.generate, args.repairs_only)
