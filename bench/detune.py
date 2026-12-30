"""Registered check for a search speedup that may depend on pole alignment."""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median
from time import process_time_ns

from fork import check, verify
from fork.io import Q, plain, q, read, require, sha, write
from fork.model import build
from fork.search import Oracle
from fork.seeding import seed as reposition
from tools.cases import ROOT
from tools.octaves import instance

from .scaling import reset, snapshot

PIN = "985aa2c6a36c6ee5e028432cb28aaae035b9c542f47ac5997bd5d259dc7e5dab"
PLAN = ROOT / "research/detuning-plan.json"
DEST = ROOT / "results/detune"


def scenario(seed, mode):
    x = instance(8, 40)
    p = x["design"]["plant"]
    rng = Random(seed)
    f = Q(100)
    hz = []
    for i, k in enumerate(sorted(p["tones_hz"])):
        if i:
            f *= Q(rng.randint(165, 235), 100)
        p["tones_hz"][k] = str(f)
        hz.append(f)
    p["blocks"][0]["pole_hz"] = ["90", str(hz[-1] * 11 / 10)]
    x["design"]["id"] = f"offset-{seed}-{mode}"
    x["evidence"].update(
        condition="Irregular frequency stress", reference="Two compatible synthetic networks"
    )
    x["design"]["condition"] = x["evidence"]["condition"]
    freq = hz
    if mode == "shifted":
        freq = [f * (1 + rng.choice((-1, 1)) * Q(rng.randint(40, 49), 10000)) for f in hz]
        x["claim"]["limit"] = "14.2"

    def truths(w):
        return [["loss", str(t), w] for t in freq]

    if mode == "shifted":
        m = build(**x)
        v = m.predictions(truths("0.855"))
        x["evidence"]["observations"] = [
            dict(channel=k, value=str(round(z, 5)), error="0.15")
            for k, z in zip(m.channels, v, strict=True)
        ]
    m = build(**x)
    pair = [truths(w) for w in ("0.72", "0.99")]
    lower, upper = [m.value(m.validate(z)) for z in pair]
    require(lower < m.limit < upper, "The signed control is not a pair")
    return x, pair


def one(folder, seed, mode, rule, x, make):
    path = folder / mode / f"{seed}-{rule}.json"
    m = build(**x)
    o = Oracle(m, grid=9)
    reposition(o, m, x["design"]["plant"], rule, seed)
    require(len(o.sites[m.groups[0]]) == 10, "Unequal starting support")
    if make and not path.exists():
        stats = {}
        reset()
        t = process_time_ns()
        d = verify(**x, grid=9, steps=8, support=rule, random_state=seed, diagnostics=stats)
        cpu = process_time_ns() - t
        reset()
        t = process_time_ns()
        check(d, **x)
        check_ns = process_time_ns() - t
        write(
            path,
            dict(
                receipt=d,
                stats=stats,
                seed=seed,
                rule=rule,
                mode=mode,
                cpu_ns=cpu,
                check_ns=check_ns,
            ),
        )
    r = read(path)
    require((r["seed"], r["rule"], r["mode"]) == (seed, rule, mode), "Different assignment")
    result = check(r["receipt"], **x)
    require(
        result["status"] in ("ambiguous", "counterexample", "unresolved"),
        "Contradicts constructed truth",
    )
    return dict(
        seed=seed,
        rule=rule,
        case=mode,
        cpu_ns=r["cpu_ns"],
        checker_ns=r["check_ns"],
        status=result["status"],
        outer_gap=result["claim"]["gap_upper"],
        lp_calls=r["stats"]["lp_calls"],
        hash=sha(r),
    )


def summarize(table, cfg):
    result = {}
    for mode in ("broad", "shifted"):
        scores = {}
        for rule in cfg["rules"]:
            rows = [r for r in table if r["rule"] == rule and r["case"] == mode]
            ratios = {}
            for other in cfg["rules"]:
                a = []
                for i in rows:
                    b = next(
                        r
                        for r in table
                        if r["rule"] == other and r["case"] == mode and r["seed"] == i["seed"]
                    )
                    if i["status"] == b["status"] == "ambiguous":
                        a.append(Q(b["cpu_ns"], i["cpu_ns"]))
                ratios[other] = dict(n=len(a), median=str(median(a)) if len(a) >= 2 else None)
            hit = sum(r["status"] == "ambiguous" for r in rows)
            scores[rule] = dict(
                success=hit,
                n=len(rows),
                calls=sum(r["lp_calls"] for r in rows),
                median_ms=str(Q(median([Q(r["cpu_ns"]) for r in rows]), 10**6)),
                ratios=ratios,
            )
        result[mode] = scores
    return result


def run(folder, generate=False):
    require(sha256(PLAN.read_bytes()).hexdigest() == PIN, "Different stress plan")
    cfg = read(PLAN)
    if generate:
        write(folder / "runtime.json", dict(plan=PIN, context=snapshot()))
        verify(**instance(2, 40), steps=1)
    runtime = read(folder / "runtime.json")
    require(runtime["plan"] == PIN, "Invalid schedule")
    assignments = []
    for seed in cfg["seeds"]:
        todo = [(mode, rule) for mode in ("broad", "shifted") for rule in cfg["rules"]]
        Random(seed * 31).shuffle(todo)
        for mode, rule in todo:
            x, pair = scenario(seed, mode)
            control = folder / mode / f"{seed}-control.json"
            if generate:
                write(control, pair)
            require(read(control) == pair, "Different construction")
            r = one(folder, seed, mode, rule, x, generate)
            assignments.append(r)
            if generate:
                print(
                    seed, mode, rule, r["status"], r["lp_calls"], int(r["cpu_ns"] / 1e6), flush=True
                )
    summary = plain(dict(runtime=runtime, rows=assignments, statistics=summarize(assignments, cfg)))
    if generate:
        write(folder / "summary.json", summary)
    require(sha(summary) == sha(read(folder / "summary.json")), "Detuning records changed")
    for mode, methods in summary["statistics"].items():
        for rule, o in methods.items():
            rel = o["ratios"]["geometric"]
            print(
                mode,
                rule,
                o["success"],
                o["calls"],
                "matched",
                rel["n"],
                "ratio",
                float(q(rel["median"])) if rel["median"] else "-",
            )
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.folder, a.generate)
