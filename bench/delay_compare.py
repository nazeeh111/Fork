"""Independent all-delay comparison. The primary six-rail study stays frozen."""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from fork.io import plain, read, require, sha, write
from fork.tradeoffs import check, run
from tools.cases import ROOT

from .current_study import ASK
from .reset_oracle import corners, lookup, portfolios, solve
from .reset_ports import HERE, protocol
from .reset_score import PINS
from .reset_study import inputs


def register():
    orders = read(HERE / "orders.json")
    require(sha(orders) == PINS["orders"], "The original decisions have changed")
    return orders["records"], sha(read(ROOT / "research/latency-plan.json"))


def independent(dest):
    _, plan = register()
    menu = protocol()
    subsets = portfolios(menu)
    require(len(subsets) == 12, "Expected the twelve registered options")
    costs = {k: sum(t["cost"] for t in m) for k, m in subsets.items()}
    cases = {}
    calls = 0
    for key, s in inputs():
        h = corners(s)
        x = s["load_ma"]
        tables = {k: lookup(t, h) for k, t in subsets.items()}
        answers = []
        for d in range(15):
            feasible = []
            for name, t in tables.items():
                if solve(x, h, t, d) is not None:
                    feasible.append(costs[name])
                calls += 1
            answers.append(min(feasible, default=None))
        controls = []
        for d in (3, 14):
            controls.append([solve(x, h, [F(0)] * (k + 1), d) is not None for k in (34, 50)])
            calls += 2
        cases[key] = dict(prices=answers, diagnostics=controls)
        print(key, calls, answers, flush=True)
    result = dict(
        format="fork.delay-reference/1",
        plan=plan,
        solves=calls,
        cases=cases,
        scope="Post hoc. Every portfolio and delay solved separately by direct integer allocation. No numerical status is a premise of the price proof.",
    )
    write(dest, result)
    print("Reference", sha(result), flush=True)
    return result


def replay(folder=HERE, *, generate=False):
    orders, plan = register()
    menu = protocol()
    groups = {}
    cases = {}
    for key, s in inputs():
        path = folder / "latency" / (key + ".json")
        if generate and not path.exists():
            write(path, run(s, ASK, menu))
        doc = read(path)
        result = check(s, ASK, menu, doc)
        require(result["status"] == "analyzed", "Unresolved latency job")
        prices = [
            r["minimum_credits"] for r in result["ranges"] for _ in range(r["first"], r["last"] + 1)
        ]
        require(len(prices) == 15 and prices[3] == orders[key]["price"], "Different primary price")
        diagnostics = result["diagnostics"]
        counters = Counter(
            jobs=1,
            proofs=result["proof_points"],
            feasible_three=int(prices[3] is not None),
            feasible_relaxed=int(prices[-1] is not None),
            cheaper_if_relaxed=int(prices[3] is not None and prices[-1] < prices[3]),
            total_original=prices[3] or 0,
            total_relaxed=prices[-1] or 0,
            new_if_relaxed=int(prices[3] is None and prices[-1] is not None),
        )
        for item in diagnostics:
            counters[str(item["delay"]) + "_" + item["limiting_factor"]] += 1
        cases[key] = dict(
            proof=sha(doc),
            prices=prices,
            diagnostics=[[r["perfect"]["feasible"], r["linear"]["feasible"]] for r in diagnostics],
        )
        for group in ("all", key[0]):
            groups.setdefault(group, Counter()).update(counters)
        if generate:
            print(key, prices, flush=True)
    result = plain(
        dict(
            format="fork.delay-study/1",
            plan=plan,
            orders=PINS["orders"],
            cases=cases,
            groups=groups,
            scope="Retrospective sensitivity only. The fixed completion date and energy demand are unchanged. No actuation.",
        )
    )
    if generate:
        write(folder / "latency.json", result)
    require(read(folder / "latency.json") == result, "Changed price curves")
    print("Trade-offs", sha(result), groups["all"], flush=True)
    return result


def compare(result, reference):
    require(
        set(result["cases"]) == set(reference["cases"])
        and reference["solves"] == 17664
        and reference["plan"] == result["plan"]
        and sha(reference) == "437e73795423364fc5e77a6eab83b6811bf9ecfffa5b0efced55006940313a3d",
        "Incomplete numerical cross-check",
    )
    for key, row in reference["cases"].items():
        actual = result["cases"][key]
        require(
            row["prices"] == actual["prices"] and row["diagnostics"] == actual["diagnostics"],
            "Independent delay comparison mismatch for " + key,
        )
    print("Matched every price and idealized control", sha(reference), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--solve", type=Path)
    g.add_argument("--generate", type=Path)
    a = p.parse_args()
    if a.solve:
        independent(a.solve)
    elif a.generate:
        replay(a.generate, generate=True)
    else:
        compare(replay(), read(HERE / "latency-oracle.json"))
