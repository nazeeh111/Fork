"""Separate exact check of all portfolio price jumps and the worked pair.

Uses the public derived tables, a prior independent Bernstein order checker
and Python fractions. Imports no code from fork or the portfolio planner.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from bench.history_reference import Replay, dominates, load, verify

HERE = Path(__file__).parent


def table(name):
    return json.loads((HERE / (name + ".json")).read_text())


def norm(p):
    first = next((i for i, v in enumerate(p) if v), len(p))
    return p[first:]


def groups():
    probes = {p["id"]: p for p in load("research/carryover-probes.json")["offers"]}
    orders, old, follow = [
        load("results/carryover/" + k + ".json")["records"]
        for k in ("orders", "score", "opportunity")
    ]
    grouped = defaultdict(dict)
    for k, saved in follow.items():
        t = saved["ordered"]
        if t["terminal"] != "verified":
            continue
        run = Replay(orders[k]["result"], old[k]["delayed"], probes, "ordered")
        for row in t["readings"]:
            run.measured(row)
        grouped[k[0]][k] = run
    verify(sum(map(len, grouped.values())) == 29 and len(grouped) == 6, "New cohort")
    return grouped, orders


def histories(group):
    obs = [(k, norm(p), lo, hi) for k, r in group.items() for p, lo, hi in r.obs]
    needs = defaultdict(dict)
    available = defaultdict(list)
    for k, r in group.items():
        for slot, (p, cap) in r.active.items():
            p = norm(p)
            verify(k not in needs[p], "Repeated profile site")
            needs[p][k] = cap
            if slot not in r.seen:
                available[p].append(k)
    for p, clients in needs.items():
        donors = [(k, p == u, hi) for k, u, _, hi in obs if dominates(u, p, True)]
        verify(donors, "A workload lacks a calibration")
        yield p, clients, tuple(available[p]), donors


# All mandatory thresholds in this archive are below 1 ohm.
# None indicates arbitrarily large spread. -1 means failure even at zero.
def capacity(bound, terms):
    best = F(-1)
    for intercept, slope in terms:
        if intercept > bound:
            continue
        if not slope:
            return None
        best = max(best, (bound - intercept) / slope)
    return best


def useful_max(vals):
    return None if None in vals else max(vals)


def common_min(vals):
    return min((x for x in vals if x is not None), default=None)


def rate(target, cap, donors, chosen, d):
    # An affine bound through an older observation has slope 0 or 1.
    # A new worst-case report adds another possible change of replica.
    prior = [
        (upper + (0 if identical else d), int(k != target))
        for k, identical, upper in donors
        if d is not None or identical
    ]
    fresh = [
        (upper + F(6, 10000), int(j != target) + int(j != k))
        for j in chosen
        for k, _, upper in donors
    ]
    return capacity(cap, prior + fresh)


def breakpoints(cohort, d):
    # A minimum across clients and a maximum across subsets at a fixed
    # price gives the largest valid spread for each affordable subset size.
    base = 0
    jumps = Counter()
    subsets = 0
    for units in cohort.values():
        for _, clients, offers, donors in histories(units):
            for size in range(len(offers) + 1):
                tested = []
                for picked in combinations(offers, size):
                    subsets += 1
                    tested.append(
                        common_min([rate(i, b, donors, picked, d) for i, b in clients.items()])
                    )
                high = useful_max(tested)
                if high is None:
                    break
                if high < 0:
                    base += 1
                else:
                    jumps[high * 1000] += 1
            else:
                raise ValueError("No price serves all spreads")
    return base, jumps, subsets


@lru_cache(maxsize=16384)
def state(p, r):
    current = F(0)
    for u in p:
        current = r * current + max(0, u * u - 100)
    return current


def response(pair, k, p):
    levels = []
    for value, conditions in pair["base"]["terms"]:
        checks = []
        for rate, start, stop in conditions:
            r, a, b = F(rate), F(start), F(stop)
            verify(F(1, 10) <= r <= F(9, 10) and a < b and F(value) >= 0, "Unphysical ramp")
            checks.append(min(F(1), max(0, (state(p, r) - a) / (b - a))))
        levels.append(F(value) * min(checks))
    reference = max(levels)
    tent = pair["devices"][k]["residual"]
    center = tuple(map(F, tent["center_ma"]))
    buf = ([F(0)] * len(center) + list(p))[-len(center) :]
    diff = max(abs(x - y) for x, y in zip(center, buf, strict=True))
    offset = F(tent["height_ohm"]) * max(F(0), 1 - diff / F(tent["radius_ma"]))
    return (reference, reference + offset)


def check_pair(cohort, orders):
    pair = table("pair")
    g = cohort["C"]
    verify(set(g) == set(pair["devices"]), "Different devices")
    tent = [x["residual"] for x in pair["devices"].values()]
    height = [F(x["height_ohm"]) for x in tent]
    verify(
        F(0) <= min(height) and max(height) <= F(1, 20) and max(height) - min(height) <= F(1, 500),
        "Model violates a resistance ceiling",
    )
    verify(
        all(
            x["center_ma"] == ["0"] * 5 + ["25"] * 10 and F(x["radius_ma"]) == F(5, 2) for x in tent
        ),
        "Different residual geometry",
    )
    old = 0
    for k, trial in g.items():
        for p, lo, hi in trial.obs:
            verify(
                all(lo <= y <= hi for y in response(pair, k, p)),
                "Prior observation rules out a replica",
            )
            old += int(bool(p))
        actual = orders[k]["result"]
        verify(
            pair["devices"][k]["cold"] == actual["cold_contact"]
            and tuple(map(F, pair["devices"][k]["load_ma"])) == trial.profile,
            "Different frozen cold input",
        )
        for c, name in enumerate(("ordered_mv", "alternative_mv")):
            seen = []
            for t, (u, v) in enumerate(zip(trial.profile, actual["cold_upper_mv"], strict=True)):
                seen.append(F(v) + u * response(pair, k, trial.profile[:t])[c])
            verify(seen == list(map(F, pair["trajectories"][k][name])), "Slot trajectory mismatch")
            verify((max(seen) > 17) == (k == "C-4-2" and c == 1), "Changed decision")
    verify(old == pair["paid_boxes_c"], "Wrong number of old contrasts")
    script = pair["hypothetical_shared_script"]
    selected = defaultdict(list)
    for row in script:
        k, slot = row["job"], "slot-" + str(row["slot"])
        run = cohort[k[0]][k]
        verify(slot not in run.seen and slot in run.active, "Ineligible purchase")
        p = norm(run.active[slot][0])
        selected[k[0], p].append(k)
        if k[0] == "C":
            a, b = response(pair, k, p)
            verify(
                a * 10 == F(row["ordered_mv"]) and b * 10 == F(row["alternative_mv"]),
                "Wrong prediction at a proposed read",
            )
        verify(
            all(
                abs(F(row["contrast_mv"]) - F(row[field])) <= F(3, 1000)
                for field in ("ordered_mv", "alternative_mv")
            ),
            "An arm separates the pair",
        )
    verify(len(script) == len(selected) == 35, "Wrong set of shared purchases")
    for network, units in cohort.items():
        for p, clients, offers, donors in histories(units):
            bought = selected[network, p]
            verify(all(k in offers for k in bought), "Ineligible choice")
            for i, b in clients.items():
                w = rate(i, b, donors, bought, F(1, 20))
                verify(
                    w is None or w >= 0, "Original script failed to cover the exact-sharing case"
                )
            for k in bought:
                anchor = min(h for _, _, h in donors)
                row = next(
                    r
                    for r in script
                    if r["job"] == k and norm(units[k].active["slot-" + str(r["slot"])][0]) == p
                )
                verify(
                    F(row["ordered_mv"]) == 10 * anchor
                    and F(row["contrast_mv"]) == 10 * anchor + F(3, 1000),
                    "Different common transcript",
                )
                if network != "C":
                    verify(F(row["alternative_mv"]) == 10 * anchor, "Other network changed")
    extra = pair["extra_match"]
    prior = tuple(map(F, pair["preceding_profile_ma"]))
    a, b = response(pair, extra["job"], prior)
    error = F(extra["whole_contrast_error_mv"])
    verify(
        F(extra["current_ma"]) == 10
        and error == F(3, 1000)
        and extra["job"] == "C-4-2"
        and extra["slot"] == 11
        and prior == g["C-4-2"].profile[:10],
        "Changed extra contrast",
    )
    for value, name in ((a, "ordered_interval_mv"), (b, "alternative_interval_mv")):
        verify(
            [10 * value - error, 10 * value + error] == list(map(F, extra[name])),
            "Wrong separation interval",
        )
    verify(10 * a + error < 10 * b - error, "Additional observation insufficient")
    return old


def run():
    verify(
        not any(
            k == "fork" or k.startswith("fork.") or k.endswith("order_prices.transfer")
            for k in sys.modules
        ),
        "Use a fresh interpreter for control",
    )
    cohort, orders = groups()
    totals = Counter()
    study = table("transfers")
    for level, out in study["counts"].items():
        d = None if level == "unlimited" else F(level) / 1000
        base, jumps, n = breakpoints(cohort, d)
        verify(out["curve"]["exact"] == base, "Wrong zero-spread price")
        expected = {F(x["above_mohm"]): x["extra"] for x in out["curve"]["jumps"]}
        verify(
            len(expected) == len(out["curve"]["jumps"]) and expected == jumps,
            "Wrong price function",
        )
        for s, bill in out["bills"].items():
            actual = base + sum(
                value for cut, value in jumps.items() if s == "unlimited" or cut < F(s)
            )
            verify(bill == actual, "Different listed price")
        totals.update(dict(subsets=n, jumps=len(jumps), levels=1, checks=len(out["bills"])))
    old = check_pair(cohort, orders)
    print("Checked every curve with an affine-capacity enumeration", dict(totals))
    print(
        "Replayed", old, "C observations, 35 proposed reports and the disjoint resolving intervals"
    )


if __name__ == "__main__":
    run()
