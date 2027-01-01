"""A second formulation of the decision using paired feasible systems.

For each legal set of purchases, optimize an ordered reference and a
perturbed alternative together. They may differ anywhere except where
the old boxes and prospective shared reports constrain them. No cost
threshold, coverage formula or price helper enters these LPs.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction as F
from itertools import combinations, permutations
from random import Random

from scipy.optimize import linprog

from fork import qualify, revisit
from fork.carryover import RETURNS
from fork.io import q, require, sha
from fork.qualify_cli import schedule_csv
from tests.test_revisit import inputs

from ..order_margin.audit import reconstruct
from .panel import assess


def state(p, r):
    z = F(0)
    for x in p:
        z = z * r + max(F(0), x * x - 1)
    return z


def generate(seed):
    """A shared prefix, different tails, posted prices and old meter errors."""
    rng = Random(seed + 76191)
    jobs = {}
    rate = rng.choice([0, F(1, 5), F(1, 2), F(3, 4), 1])
    duration = rng.choice([120, 350, 1000, 2500])
    prefix = [3, rng.choice([2, 3])]
    for k in range(2 + int(seed % 4 == 3)):
        values = [*prefix, rng.randrange(1, 4), 3]
        job = inputs(
            slot_ns=duration,
            retention=[str(rate)] * 2,
            error_mv=rng.choice(["0.005", "0.01", "0.02"]),
            budget=rng.choice([2, 3]),
            service_fraction="0.25",
            try_remaining=True,
        )
        spec = job["spec"]
        spec.update(slot_ns=duration, load_ma=values)
        spec["claim"]["limit"] = rng.choice(["3.25", "3.375", "3.5", "3.75"])
        prior = qualify(spec, job["ask"])
        meter = prior["result"]["request"]
        job["report"].update(
            parent=meter["parent"], drop_mv=meter["command_ma"], delivered_ma=meter["command_ma"]
        )
        job["base"] = qualify(spec, job["ask"], previous=prior, report=job["report"])
        doc = revisit(**job)
        observations = []
        paid = None
        while doc["result"]["status"] == "request":
            action = doc["result"]["request"]
            # The original device has a small saturating law common to all jobs.
            z = state(tuple(map(q, action["prefix_ma"])), rate)
            value = min(F(1, 50), z / 1500)
            y = value * q(action["read_ma"]) + rng.choice([-1, 0, 1]) * q(action["error_mv"])
            observations.append(
                dict(id=action["id"], contrast_mv=str(y), reference="Numerical replica")
            )
            paid = dict(
                format=RETURNS, parent=doc["result"]["plan_id"], readings=observations.copy()
            )
            doc = revisit(**job, previous=doc, returns=paid)
            require(len(observations) <= 3, "Unexpected simulation horizon")
        require(doc["result"]["status"] == "verified", "Generated device lost the initial release")
        jobs[f"u{k}"] = reconstruct(job, doc, paid, schedule_csv(doc["result"]))
    return jobs, rate, {k: rng.randint(1, 9) for k in jobs}


class Pair:
    def __init__(self, jobs, rate, d, s):
        profiles = sorted({p for r in jobs.values() for p in r.task.prefixes})
        levels = {p: state(p, rate) for p in profiles}
        # For each unit and each history use three variables. The first is
        # a zero-residual reference. The second and third are the alternative's
        # ordered component and total resistance. Only the total must transfer.
        self.index = {
            (k, p): 3 * i for i, (k, p) in enumerate((k, p) for k in jobs for p in profiles)
        }
        self.n = 3 * len(self.index)
        self.A = []
        self.B = []
        self.actions = []
        self.targets = []
        for k, r in jobs.items():
            for p in profiles:
                i = self.index[k, p]
                if not any(x > 1 for x in p):
                    for off in range(3):
                        self.limit({i + off: 1}, 0)
                self.limit({i + 1: 1, i + 2: -1}, 0)
                if d is not None:
                    self.limit({i + 2: 1, i + 1: -1}, d)
                if s is not None:
                    for other in jobs:
                        if other == k:
                            continue
                        j = self.index[other, p]
                        for off in (0, 2):
                            self.limit({i + off: 1, j + off: -1}, s)
            for p, u in permutations(profiles, 2):
                if levels[p] <= levels[u]:
                    i, j = self.index[k, p], self.index[k, u]
                    for off in (0, 1):
                        self.limit({i + off: 1, j + off: -1}, 0)
            for j, a, b in r.boxes:
                i = self.index[k, r.task.prefixes[j]]
                for off in (0, 2):
                    self.limit({i + off: 1}, b)
                    self.limit({i + off: -1}, -a)
            for j, t in r.task.offers:
                if j not in r.bought:
                    self.actions.append(
                        (k, r.task.slots[j], self.index[k, t.prefix], 2 * t.error / t.read)
                    )
            for j, slot in enumerate(r.task.slots):
                v = r.task.cold[slot - 1]
                current = r.task.xs[slot - 1]
                b = (r.task.level - v) / current
                self.targets.append((self.index[k, r.task.prefixes[j]] + 2, b))

    def row(self, terms):
        return [terms.get(j, 0) for j in range(self.n)]

    def limit(self, terms, value):
        self.A.append(self.row(terms))
        self.B.append(float(value))

    def suffices(self, subset, counts):
        a, b = self.A.copy(), self.B.copy()
        for _, _, i, diameter in subset:
            a.extend([self.row({i: 1, i + 2: -1}), self.row({i: -1, i + 2: 1})])
            b.extend([float(diameter)] * 2)
        for i, limit in self.targets:
            z = linprog(self.row({i: -1}), A_ub=a, b_ub=b, bounds=(0, None), method="highs")
            counts["lp"] += 1
            if z.status == 3:
                counts["unbounded"] += 1
                return False
            require(z.success, "LP failure or inconsistent starting data")
            if -z.fun > float(limit) + 1e-8:
                return False
        return True


def test(jobs, rate, costs, slack, spread, counts):
    oracle = Pair(
        jobs,
        rate,
        None if slack == "unlimited" else F(slack, 1000),
        None if spread == "unlimited" else F(spread, 1000),
    )
    keep = []
    for n in range(len(oracle.actions) + 1):
        for subset in combinations(oracle.actions, n):
            spent = Counter(k for k, _, _, _ in subset)
            if all(c <= jobs[k].remaining for k, c in spent.items()):
                bill = sum(costs[k] for k, _, _, _ in subset)
                if oracle.suffices(subset, counts):
                    keep.append((bill, sorted((k, t) for k, t, _, _ in subset)))
                counts["legal_subsets"] += 1
    quote = assess(
        jobs,
        basis="Independent paired LP cross-check",
        costs=costs,
        slack_mohm=slack,
        spread_mohm=spread,
        budget=250,
    )
    if not keep:
        require(quote["status"] in ("insufficient_menu", "insufficient_quota"), "False guarantee")
    else:
        price = min(c for c, _ in keep)
        steps = sorted((step["job"], step["slot"]) for step in quote["proposed"])
        require(
            (quote["minimum_cost"], steps) in keep and quote["minimum_cost"] == price,
            "A cheaper sufficient subset exists or a selected set is not sufficient",
        )
    counts[quote["status"]] += 1
    return sha(quote)


def run():
    counts = Counter()
    seen = []
    for seed in range(24):
        jobs, rate, costs = generate(seed)
        for d, s in [(120, 10), (200, 0), (200, 40), ("unlimited", "unlimited")]:
            seen.append(test(jobs, rate, costs, d, s, counts))
        if seed % 6 == 5:
            print(seed + 1, dict(counts), flush=True)
    require(
        sha(seen) == "71b913d801af2dd1ac921afef423f833602c95a54882851bb21f45ed33c74321",
        "Quote decisions changed. Recheck the regression fixture.",
    )
    require(
        (
            counts["legal_subsets"],
            counts["retained"],
            counts["needs_evidence"],
            counts["insufficient_quota"],
        )
        == (1408, 26, 47, 23),
        "Comparison totals changed",
    )
    print("Quote digest", sha(seen))
    return dict(counts)


if __name__ == "__main__":
    run()
