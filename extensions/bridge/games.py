"""Run with python3 -B -S -m extensions.bridge.games from the project root.

Sample 1,400 synthetic games with 1 to 4 integer scalars in subintervals of
[-2, 3], up to five signed difference links and 0 to 6 single-use actions.
Each permitted action costs 1 to 8 and can return any integer within its
declared error (0, 1 or 2) of the fixed true scalar, independently each time.

Enumerate every feasible world and every report for each sampled game.
At each history a policy may choose its next action using all past reports.
It may decline if no reference world remains, or pass if no violating world
remains. This finite comparison tests the continuous result on a grid.
It provides no numerical approximation for arbitrary real inputs.
"""

import json
from collections import Counter
from functools import cache
from itertools import product
from math import inf
from random import Random

SEED = 2002
CASES = 1400


def games():
    rng = Random(SEED)
    for trial in range(CASES):
        names = "xyzw"[: rng.randint(1, 4)]
        nodes = {k: [rng.randint(-2, 0), rng.randint(0, 3)] for k in names}
        pivot = {k: rng.randint(*nodes[k]) for k in names}
        links = []
        for _ in range(rng.randrange(6) if len(names) > 1 else 0):
            a, b = rng.sample(names, 2)
            d = pivot[a] - pivot[b]
            links.append(
                dict(left=a, right=b, lower=d - rng.randrange(4), upper=d + rng.randrange(4))
            )
        targets, reference = (
            {
                k: rng.randint(pivot[k], nodes[k][1])
                for k in rng.sample(names, rng.randint(1, len(names)))
            }
            for _ in range(2)
        )
        # The pivot belongs to both classes. Sometimes other reference worlds fail.
        if trial % 3:
            reference.update({k: pivot[k] for k in targets})
        actions = [
            dict(
                id=f"s{i}",
                node=rng.choice(names),
                error=rng.choice([0, 0, 1, 2]),
                cost=rng.randint(1, 8),
                permitted=rng.choice([True, True, True, False]),
            )
            for i in range(rng.randrange(7))
        ]
        yield dict(
            format="fork.bridge/1",
            units="mm",
            nodes=nodes,
            links=links,
            targets=targets,
            reference=reference,
            actions=actions,
            budget=rng.randrange(20),
        )


def adaptive(doc):
    """Solve the finite game directly, without graph closure or coverage sets."""
    nodes = doc["nodes"]
    worlds = []
    for point in product(*(range(a, b + 1) for a, b in nodes.values())):
        x = dict(zip(nodes, point, strict=True))
        if all(e["lower"] <= x[e["left"]] - x[e["right"]] <= e["upper"] for e in doc["links"]):
            worlds.append(x)

    def mask(predicate):
        return sum(1 << i for i, x in enumerate(worlds) if predicate(x))

    bad = mask(lambda x: any(x[k] > v for k, v in doc["targets"].items()))
    reference = mask(lambda x: all(x[k] <= v for k, v in doc["reference"].items()))
    if bad & reference:
        return None, "invalid_reference"

    def reports(k, error):
        lo, hi = nodes[k]
        return [
            mask(lambda x, y=y: abs(x[k] - y) <= error) for y in range(lo - error, hi + error + 1)
        ]

    actions = [a for a in doc["actions"] if a["permitted"]]
    responses = [reports(a["node"], a["error"]) for a in actions]

    @cache
    def price(possible, remaining):
        if not (possible & reference) or not (possible & bad):
            return 0
        best = inf
        for i in remaining:
            worst = max(price(possible & m, remaining - {i}) for m in responses[i])
            best = min(best, actions[i]["cost"] + worst)
        return best

    cost = price((1 << len(worlds)) - 1, frozenset(range(len(actions))))
    if cost == inf:
        return None, "insufficient_menu"
    if not cost:
        return 0, "covered"
    return cost, "over_budget" if cost > doc["budget"] else "needs_evidence"


def run():
    from fork.io import encode, loads, sha

    from .check import check
    from .engine import solve, update

    counts = Counter()
    for i, doc in enumerate(games()):
        expected = adaptive(doc)
        plan = loads(encode(solve(doc)))
        status = plan["status"]
        if (plan["minimum_cost"], status) != expected:
            raise AssertionError((i, doc, expected, plan))
        counts[status] += 1
        if status != "invalid_reference" and check(doc, plan) != status:
            raise AssertionError((i, doc, plan))
        if status == "needs_evidence":
            decision = plan
            previous = sha(plan)
            returns = dict(format="fork.bridge-returns/1", parent=previous, readings=[])
            for key in plan["batch"]:
                returns["readings"].append(
                    dict(id=key, value=plan["common_reports"][key], reference="synthetic game")
                )
                decision = update(doc, plan, returns, previous)
                previous = sha(decision)
            if decision["status"] != "covered" or decision["spent"] != expected[0]:
                raise AssertionError((i, doc, plan, decision))
    print(json.dumps(dict(counts, seed=SEED, cases=CASES), sort_keys=True))


if __name__ == "__main__":
    run()
