"""Compare bridge prices with exhaustive fixed probe sets on synthetic sensor networks.

Run with python -B -m extensions.bridge.compare. This numerical check tests the
price against fixed sets. It does not independently rule out adaptive savings.
"""

import json
from collections import Counter
from fractions import Fraction
from itertools import combinations
from random import Random

import numpy as np
from scipy.optimize import linprog

SEED = 819357
CASES = 120


def number(value):
    return float(Fraction(value))


def worst(doc, probes):
    """Maximize each alternative target with one common reading per selected probe."""
    nodes = doc["nodes"]
    n = len(nodes)
    basis = np.eye(2 * n + len(probes))
    ref = dict(zip(nodes, basis[:n], strict=True))
    alt = dict(zip(nodes, basis[n : 2 * n], strict=True))
    bounds = [tuple(map(number, pair)) for pair in nodes.values()]
    bounds = bounds * 2 + [(None, None)] * len(probes)
    rows, rhs = [], []

    def interval(row, low, high):
        rows.extend((row, -row))
        rhs.extend((high, -low))

    for name, cap in doc["reference"].items():
        rows.append(ref[name])
        rhs.append(number(cap))
    for world in (ref, alt):
        for link in doc["links"]:
            delta = world[link["left"]] - world[link["right"]]
            interval(delta, number(link["lower"]), number(link["upper"]))
        for probe, reading in zip(probes, basis[2 * n :], strict=True):
            error = number(probe["error"])
            interval(world[probe["node"]] - reading, -error, error)

    maxima = {}
    for target in doc["targets"]:
        result = linprog(-alt[target], A_ub=rows, b_ub=rhs, bounds=bounds, method="highs")
        if not result.success:
            raise RuntimeError(result.message)
        maxima[target] = -result.fun
    return maxima


def exhaustive(doc, counts):
    actions = [a for a in doc["actions"] if a["permitted"]]
    sufficient = {}
    for size in range(len(actions) + 1):
        for probes in combinations(actions, size):
            maxima = worst(doc, probes)
            counts["subsets"] += 1
            counts["linear_programs"] += len(maxima)
            # The generated bounds lie on a quarter mΩ grid, far above this tolerance.
            if all(maxima[k] <= number(cap) + 1e-8 for k, cap in doc["targets"].items()):
                batch = tuple(sorted(a["id"] for a in probes))
                sufficient[batch] = sum(a["cost"] for a in probes)
    return sufficient


def networks():
    """Simulate signed resistance offsets and uneven bounds on pairwise drift."""
    rng = Random(SEED)
    for case in range(CASES):
        scale = 1 if case % 2 else 4

        def unit(value, scale=scale):
            return value if scale == 1 else str(Fraction(value, scale))

        names = [f"x{i}" for i in range(rng.randint(3, 6))]
        nominal = {x: rng.randint(-16, 16) for x in names}
        nodes = {
            x: [unit(v - rng.randint(2, 10)), unit(v + rng.randint(8, 16))]
            for x, v in nominal.items()
        }
        links = []
        for i, right in enumerate(names):
            for j, left in enumerate(names[i + 1 :]):
                if j and rng.random() < 0.55:
                    continue
                d = nominal[left] - nominal[right]
                links.append(
                    dict(
                        left=left,
                        right=right,
                        lower=unit(d - rng.randrange(6)),
                        upper=unit(d + rng.randrange(4)),
                    )
                )

        # The nominal vector witnesses feasibility. Guard every target directly
        # except in the transfer cases, where the x0 guard limits unprobed x1.
        targets = {}
        reference = {}
        for x in rng.sample(names, rng.randint(1, 3)):
            margin = rng.randrange(13)
            targets[x] = unit(nominal[x] + margin)
            reference[x] = unit(nominal[x] + rng.randint(0, margin))
        actions = [
            dict(
                id=f"t{i}",
                node=x,
                error=unit(rng.randrange(5)),
                cost=rng.randint(1, 8),
                permitted=rng.random() > 0.2,
            )
            for i, x in enumerate([*names, rng.choice(names)])
        ]
        if case % 5 == 0:
            drift, error = rng.randrange(4), rng.randrange(3)
            links[0]["upper"] = unit(nominal["x1"] - nominal["x0"] + drift)
            reference = {"x0": unit(nominal["x0"])}
            targets = {"x1": unit(nominal["x1"] + drift + 2 * error)}
            actions[0].update(permitted=True, error=unit(error))
            for action in actions:
                if action["node"] == "x1":
                    action["permitted"] = False
        yield dict(
            format="fork.bridge/1",
            units="mohm",
            nodes=nodes,
            links=links,
            targets=targets,
            reference=reference,
            actions=actions,
            budget=rng.randrange(12),
        )


def run():
    from extensions.bridge.engine import solve

    counts = Counter()
    for i, doc in enumerate(networks()):
        sufficient = exhaustive(doc, counts)
        price = min(sufficient.values(), default=None)
        counts["cases"] += 1
        if price is None:
            counts["impossible"] += 1
            status = "insufficient_menu"
        elif price == 0:
            counts["free"] += 1
            status = "covered"
        elif price > doc["budget"]:
            counts["over_budget"] += 1
            status = "over_budget"
        else:
            counts["paid_within_budget"] += 1
            status = "needs_evidence"
        result = solve(doc)
        batch = tuple(sorted(result["batch"]))
        actual = result["minimum_cost"], result["status"]
        if actual != (price, status) or sufficient.get(batch) != price:
            raise AssertionError(
                f"Case {i}: LP {(price, status)}, solver {actual}, batch {batch}, {json.dumps(doc)}"
            )
    print(json.dumps(dict(counts, seed=SEED), sort_keys=True))


if __name__ == "__main__":
    run()
