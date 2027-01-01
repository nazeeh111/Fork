"""Fresh small jobs through the stock qualification and reassessment APIs.

Uses SciPy as a numerical cross-check, never as evidence for a proof. The
optimizer takes the earlier partial order and cold response as premises.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction as F
from random import Random

from scipy.optimize import linprog

from fork import qualify, revisit
from fork.carryover import RETURNS
from fork.io import q, require, sha
from fork.qualify_cli import schedule_csv
from tests.test_revisit import inputs

from .audit import assess, reconstruct
from .witness import predict


def design(seed):
    r = Random(14259 + seed)
    length = 4 + seed % 8
    load = [3, *(r.randrange(4) for _ in range(length - 2)), 3]
    clock = r.choice([250, 375, 1200, 2500, 10000])
    interval = [[0, 0], [1, 1], [0, 1], ["1/8", "7/8"], ["2/5", "3/5"]][seed % 5]
    job = inputs(
        slot_ns=clock,
        budget=length - 1,
        max_prefix_slots=length,
        error_mv=r.choice(["0.01", "0.02", "0.025"]),
        retention=interval,
        try_remaining=True,
    )
    spec, ask = job["spec"], job["ask"]
    spec.update(load_ma=load, slot_ns=clock)
    spec["history"][0].update(current_ma=[1] + [0] * (length - 1), drop_mv=[1] + [0] * (length - 1))
    spec["claim"]["limit"] = r.choice(["3.375", "3.5", "3.75", "4"])
    ask["finish_slot"] = length
    start = qualify(spec, ask)
    meter = start["result"]["request"]
    job["report"].update(
        parent=meter["parent"], drop_mv=meter["command_ma"], delivered_ma=meter["command_ma"]
    )
    job["base"] = qualify(spec, ask, previous=start, report=job["report"])
    d, record, rows = revisit(**job), None, []
    while d["result"]["status"] == "request":
        action = d["result"]["request"]
        # Nonnegative saturating response of two states. Meter errors include both boundaries.
        states = []
        for rate in map(q, interval):
            value = F(0)
            for x in map(q, action["prefix_ma"]):
                value = rate * value + max(0, x * x - 1)
            states.append(value)
        g = min(F(1, 25), sum(states) * F(1, 1600))
        y = q(action["read_ma"]) * g + r.choice([-1, 0, 1]) * q(action["error_mv"])
        rows.append(dict(id=action["id"], contrast_mv=str(y), reference="Synthetic state bank"))
        record = dict(format=RETURNS, parent=d["result"]["plan_id"], readings=rows.copy())
        d = revisit(**job, previous=d, returns=record)
        require(len(rows) < length, "Extra measurement")
    require(d["result"]["status"] == "verified", "Reference was not served")
    return reconstruct(job, d, record, schedule_csv(d["result"]))


def optimize(r, delta):
    t = r.task
    n = len(t.prefixes)
    constraints = []
    upper = []

    # Variables are the ordered resistance g and the residual h at each
    # distinct prefix. Observations constrain g+h at that prefix.
    def add(coeff, rhs):
        constraints.append([coeff.get(i, 0) for i in range(2 * n)])
        upper.append(float(rhs))

    require(len(set(t.prefixes)) == n, "Duplicate prefix in generated fixture")
    for i in range(n):
        for j in range(n):
            if i != j and t.precedes[i][j]:
                add({i: 1, j: -1}, 0)
    for i, a, b in r.boxes:
        add({i: 1, i + n: 1}, b)
        add({i: -1, i + n: -1}, -a)
    for i in range(n - 1):
        result = linprog(
            [-int(j in (i, i + n)) for j in range(2 * n)],
            A_ub=constraints,
            b_ub=upper,
            bounds=[(0, None)] * n + [(0, float(delta))] * (n - 1) + [(0, 0)],
            method="highs",
        )
        require(result.success, "Independent LP failed")
        yield -result.fun


def run():
    counts = Counter()
    margins = []
    delta_max = 0
    histories = set()
    for seed in range(40):
        r = design(seed)
        histories.add((r.task.period, r.task.xs, r.retention))
        for level in (0, 50, 125, 250, 1000):
            doc = assess(r, level)
            z = doc["result"]
            counts[z["status"]] += 1
            values = list(optimize(r, F(level, 1000)))
            for value, row in zip(values, z["rows"], strict=True):
                error = abs(value - float(F(row["upper_ohm"])))
                require(error <= 1e-8, "LP upper differs from exact resistance")
                delta_max = max(error, delta_max)
                counts["pointwise"] += 1
            if doc["models"] is not None:
                _, left, right = predict(doc["models"])
                require(
                    max(left) <= r.task.level < max(right) == F(z["peak_upper_mv"]),
                    "Serialized executable model fails",
                )
            margins.append(
                [r.decision, level, z["tolerance_mohm"], z["necessary_matches"], z["peak_upper_mv"]]
            )
        if seed % 10 == 9:
            print("Completed", seed + 1, "generated jobs", flush=True)
    require(len(histories) == 40, "Generated duplicate")
    print(
        "Fresh design/clock/retention tuples",
        len(histories),
        dict(counts),
        "maximum difference",
        delta_max,
    )
    digest = sha(margins)
    require(
        digest == "50f27ebc5d121a5f4b62a1b9174a1d4d513d687127bce5d681c0deda6acf8407",
        "Different stress results",
    )
    print("Exact output digest", digest)


if __name__ == "__main__":
    run()
