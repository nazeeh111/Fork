"""Post-score, declared starting-grid comparison on irregular separated tones."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from random import Random
from statistics import median
from time import process_time_ns

from fork import check, verify
from fork.io import q, read, require, sha, write
from fork.model import build
from tools.cases import ROOT
from tools.octaves import instance, proof

from .scaling import reset, snapshot

PLAN = ROOT / "research/seeding-plan.json"


def scenario(n, seed):
    x = instance(n, 40)
    p = x["design"]["plant"]
    rng = Random(seed)
    f = q(10)
    keys = sorted(p["tones_hz"])
    for i, k in enumerate(keys):
        if i:
            f *= q(rng.randint(200, 230)) / 100
        p["tones_hz"][k] = str(f)
    p["blocks"][0]["pole_hz"] = [10, str(f)]
    x["design"]["id"] = f"separated-{n}-{seed}"
    x["design"]["condition"] = x["evidence"]["condition"] = "Irregular separated test"
    m = build(**x)
    weight = proof(n, 40)["construction"]["per_tank_peak_mohm"]
    world = [["loss", v, weight] for v in p["tones_hz"].values()]
    require(
        m.value(m.validate(world)) > m.limit and m.value(m.validate([])) < m.limit,
        "Lost analytical counterexample",
    )
    return x


def one(folder, n, seed, rule, generate):
    file = folder / f"{n}-{seed}-{rule}.json"
    x = scenario(n, seed)
    if generate and not file.exists():
        stats = {}
        reset()
        t = process_time_ns()
        d = verify(**x, grid=n - 1, steps=8, support=rule, random_state=seed, diagnostics=stats)
        dt = process_time_ns() - t
        reset()
        t = process_time_ns()
        check(d, **x)
        v = process_time_ns() - t
        write(
            file,
            dict(
                certificate=d,
                stats=stats,
                method=rule,
                seed=seed,
                n=n,
                solver_ms=round(dt / 1e6, 5),
                checker_ms=round(v / 1e6, 5),
            ),
        )
    info = read(file)
    r = check(info["certificate"], **x)
    require(
        info["method"] == rule and info["seed"] == seed and info["n"] == n, "Assignment changed"
    )
    require(
        r["status"] in ("ambiguous", "unresolved", "counterexample"), "Incorrect universal claim"
    )
    return dict(
        n=n,
        seed=seed,
        rule=rule,
        sha256=sha(info),
        calls=info["stats"]["lp_calls"],
        solver_ms=info["solver_ms"],
        checker_ms=info["checker_ms"],
        status=r["status"],
        gap=r["claim"]["gap_upper"].get("max"),
    )


def statistics(rows, config):
    stats = {}
    for rule in config["rules"]:
        table = [x for x in rows if x["rule"] == rule]
        stats[rule] = dict(
            status=dict(Counter(x["status"] for x in table)),
            calls=sum(x["calls"] for x in table),
            generation_ms=median(float(x["solver_ms"]) for x in table),
            check_ms=median(float(x["checker_ms"]) for x in table),
            n=len(table),
        )
        paired = []
        for r in table:
            other = next(
                x
                for x in rows
                if x["rule"] == "workload" and x["n"] == r["n"] and x["seed"] == r["seed"]
            )
            if r["status"] == other["status"] == "ambiguous":
                paired.append(float(r["solver_ms"]) / float(other["solver_ms"]))
        stats[rule]["matched"] = len(paired)
        stats[rule]["median_paired_time_over_workload"] = (
            round(median(paired), 5) if paired else None
        )
    return stats


def run(folder, generate):
    config = read(PLAN)
    if generate:
        write(folder / "config.json", dict(plan=sha(config), runtime=snapshot()))
        # Import and initialize the LP backend outside the timed section.
        verify(**instance(2, 40), steps=1)
    require(read(folder / "config.json")["plan"] == sha(config), "Study configuration changed")
    rows = []
    for n in config["counts"]:
        for seed in config["seeds"]:
            order = list(config["rules"])
            Random(10 * n + seed).shuffle(order)
            for rule in order:
                entry = one(folder, n, seed, rule, generate)
                rows.append(entry)
                if generate:
                    print(n, seed, rule, entry["status"], entry["solver_ms"], flush=True)
    report = dict(plan=sha(config), results=statistics(rows, config), rows=rows)
    if generate:
        write(folder / "summary.json", report)
    require(sha(read(folder / "summary.json")) == sha(report), "Study record changed")
    print(report["results"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "results/seeding")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.folder, a.generate)
