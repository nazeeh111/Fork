"""Second implementation of the 61-job history experiment. No fork imports.

Read the archived cold upper bounds as premises. Build the order matrix
by independent Bernstein interval enclosures. Enumerate every candidate
subset at increasing cardinality, reconstruct all actual contrasts by
rational arithmetic, and check each opportunistic lower limit. This control
does not reconstruct the original circuit or validate a hardware model.
"""

from __future__ import annotations

import json
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from .carryover_controls import at, compare

ROOT = Path(__file__).resolve().parents[1]
INF = F(10**12)  # Above all relevant levels in this experiment only.


def verify(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(key):
    return json.loads((ROOT / key).read_bytes())


def heat(prefix):
    s = (at(prefix, F(1, 10)) + at(prefix, F(9, 10))) / 2
    return min(F(1, 4), max(F(0), (s - 2200) / 10000))


def observation(prefix, read, error, y):
    exact = read * heat(prefix)
    verify(abs(y - exact) <= F(1, 10**8) < error, "Different numerical contrast")
    return prefix, (y - error) / read, (y + error) / read


@lru_cache(maxsize=32000)
def dominates(a, b, ordered):
    if ordered:
        decision = compare(b, (a,), F(1, 10), F(9, 10), "one_mode")
        verify(decision is not None, "Inconclusive polynomial comparison")
        return decision
    if not any(i > 10 for i in b):
        return True

    def normalize(x):
        start = next((j for j, q in enumerate(x) if q), len(x))
        return x[start:]

    return normalize(a) == normalize(b)


def lower_bound(sets, need):
    useful = sorted({m & need for m in sets.values() if m & need})
    for n in range(len(useful) + 1):
        for group in combinations(useful, n):
            left = need
            for subset in group:
                left &= ~subset
            if not left:
                return n
    return None


class Replay:
    def __init__(self, order, early, probes, model):
        self.ordered = model == "ordered"
        x = tuple(map(F, order["profile_ma"]))
        verify(len(x) == 16 and max(x) <= 35 and F(order["limit_mv"]) == 17, "New study domain")
        self.profile = x
        v = tuple(map(F, order["cold_upper_mv"]))
        self.active = {
            f"slot-{t + 1}": (x[:t], (17 - v[t]) / u)
            for t, u in enumerate(x)
            if u and any(w > 10 for w in x[:t])
        }
        obs = [((), F(0), F(0))]
        for step in early["acquisitions"]:
            row = step["returns"]["readings"][-1]
            offer = probes[row["id"]]
            obs.append(
                observation(
                    tuple(map(F, offer["prefix_ma"])),
                    F(offer["read_ma"]),
                    F(offer["error_mv"]),
                    F(row["contrast_mv"]),
                )
            )
        self.obs = obs
        self.seen = set()
        self.err = F(3, 10000)  # ±0.003 mV with a 10 mA read.
        self.keys = list(self.active)

    def measured(self, row):
        k = row["id"]
        verify(k not in self.seen and k in self.active, "Outside or reused slot")
        prefix = self.active[k][0]
        self.seen.add(k)
        self.obs.append(observation(prefix, 10, F(3, 1000), F(row["contrast_mv"])))

    def bounds(self, p):
        lo = max([F(0), *(low for s, low, _ in self.obs if dominates(p, s, self.ordered))])
        hi = min([INF, *(high for s, _, high in self.obs if dominates(s, p, self.ordered))])
        verify(lo <= hi, "The reported states have no fit")
        return lo, hi

    def missing(self):
        return [k for k, (p, c) in self.active.items() if self.bounds(p)[1] > c]

    def achievable(self, optimistic):
        need = 0
        sets = {}
        for j, k in enumerate(self.keys):
            x, allow = self.active[k]
            if self.bounds(x)[1] > allow:
                need |= 1 << j
        for name, (p, _) in self.active.items():
            if name in self.seen:
                continue
            lo, hi = self.bounds(p)
            if optimistic:
                edge = lo
            else:
                allowed = min(
                    [hi, *(t / 2 for y, t in self.active.values() if dominates(y, p, self.ordered))]
                )
                if lo > allowed:
                    return "no_reference"
                edge = allowed + 2 * self.err
            covered = 0
            for j, k in enumerate(self.keys):
                x, cap = self.active[k]
                if edge <= cap and dominates(p, x, self.ordered):
                    covered |= 1 << j
            sets[name] = covered
        return lower_bound(sets, need)


def run():
    d = "results/carryover/"
    orders, observed, standard, follow = [
        load(d + k + ".json") for k in ("orders", "score", "revisit", "opportunity")
    ]
    probes = {p["id"]: p for p in load("research/carryover-probes.json")["offers"]}
    verify(
        len(observed["records"]) == 61
        and set(observed["records"]) == set(standard["records"]) == set(follow["records"]),
        "Cohorts differ",
    )
    counts = Counter()
    audit = {
        m: {g: Counter() for g in ("all", "earlier_refusals")} for m in ("ordered", "independent")
    }
    for key, y in observed["records"].items():
        order = orders["records"][key]["result"]
        for model in ("ordered", "independent"):
            trial = Replay(order, y["delayed"], probes, model)
            baseline = standard["records"][key][model]
            extended = follow["records"][key][model]
            price = trial.achievable(False)
            expected = baseline["independent_count"]
            if not trial.missing():
                verify(
                    expected == price == 0
                    and baseline["terminal"] == "verified"
                    and not baseline["readings"],
                    "Unneeded test",
                )
            elif price is None:
                verify(expected == "insufficient", "A completeness bound differs")
            elif price == "no_reference":
                verify(expected is None, "Price without a compatible reference")
            else:
                verify(
                    expected == price and len(baseline["readings"]) <= price,
                    "Guaranteed count differs",
                )
            counts[model + "_prices"] += 1
            old = baseline["readings"]
            for scope in (
                ("all",) if y["delayed"]["terminal"] == "verified" else ("all", "earlier_refusals")
            ):
                bill = audit[model][scope]
                numeric = type(price) is int
                bill["guaranteed"] += int(numeric)
                bill["positive_price"] += int(numeric and price > 0)
                bill["immediately_verified"] += int(price == 0)
                bill["no_guarantee"] += int(not numeric)
                bill["early_stops"] += int(numeric and len(old) < price)
                bill["additional"] += len(old)
                bill["n"] += 1
            acquired = extended["readings"]
            verify(
                len(acquired) <= 15 and acquired[: len(old)] == old, "Different guaranteed branch"
            )
            states = extended["states"]
            verify(len(acquired) + 1 == len(states), "Missing decision")
            for i, state in enumerate(states):
                if i == len(old):
                    verify(
                        (not trial.missing()) == (baseline["terminal"] == "verified"),
                        "Different primary release",
                    )
                if state["best"] is not None:
                    verify(
                        i >= len(old) and trial.achievable(True) == state["best"],
                        "Incorrect favorable count",
                    )
                    counts["optional_prices"] += 1
                if i < len(acquired):
                    verify(state["status"] == "request", "Purchase without an order")
                    trial.measured(acquired[i])
                    counts[model + "_contrasts"] += 1
            end = extended["terminal"]
            verify((not trial.missing()) == (end == "verified"), "Different optional release")
            if end == "no_opportunity":
                verify(trial.achievable(True) is None, "Unused opportunity")
            if end == "verified":
                verify(not y["delayed"]["above_limit"], "Simulated unsafe pass")
                counts[model + "_verified"] += 1
    for model, scopes in audit.items():
        for name, bill in scopes.items():
            expected = standard["summary"][model][name]
            verify(
                all(expected[k] == n for k, n in bill.items()),
                "History totals differ from per-job reconstruction",
            )
            verify(
                bill["immediately_verified"] + bill["positive_price"] + bill["no_guarantee"]
                == bill["n"],
                "Incomplete partition",
            )
        counts[model + "_early_stops"] = scopes["all"]["early_stops"]
    print(
        "Independent coverage, exposure, measurement and decision checks", dict(counts), flush=True
    )
    return dict(counts)


if __name__ == "__main__":
    run()
