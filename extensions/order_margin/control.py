"""Independent order-audit calculation for the published workload cohort.

No imports from fork, the main audit implementation or the report generator.
Treat the verified cold contacts as premises. The separate history reference
checks the observed contrasts by rational dynamics and Bernstein enclosures.
Here a shortest-path closure and exhaustive subset check replace the
sitewise tolerance and cost formulas. No simulated trial is run on hardware.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from bench.history_reference import Replay, dominates, load, verify

HERE = Path(__file__).parent


def close(edges):
    """Shortest paths with nonnegative integer weights and absent edges."""
    for k, row in enumerate(edges):
        for source in edges:
            if k not in source:
                continue
            for j, cost in row.items():
                path = source[k] + cost
                if j not in source or source[j] > path:
                    source[j] = path
    return edges


def number(x):
    return F(x) if x is not None else None


def minimum(options, want):
    """Test every subset and intersect all minimum choices."""
    checks = 1 << len(options)
    covers = [0]
    for mask in options:
        covers.extend([a | mask for a in covers])
    answers = [i for i, covered in enumerate(covers) if covered & want == want]
    if not answers:
        return None, [], checks
    n = min(i.bit_count() for i in answers)
    required = checks - 1
    for i in answers:
        if i.bit_count() == n:
            required &= i
    return n, [j for j in range(len(options)) if required & (1 << j)], checks


def evaluate(order, old, probes, ended, result, levels):
    trial = Replay(order, old, probes, "ordered")
    for row in ended["readings"]:
        trial.measured(row)
    verify(not trial.missing(), "The source commitment is not qualified")
    slot = [int(k[5:]) for k in trial.active]
    sites = [x for x, _ in trial.active.values()]
    caps = [y for _, y in trial.active.values()]
    n = len(sites)
    sites.extend(p for p, _, _ in trial.obs)
    # Edge i -> j of length d means that i exceeds j by at most d.
    # Zero for identical histories, one unit for a stress comparison.
    edges = close(
        [
            {
                j: int(not dominates(y, x, False))
                for j, y in enumerate(sites)
                if dominates(y, x, True)
            }
            for x in sites
        ]
    )

    def limits(slip):
        return [
            min(
                (
                    h + d * (slip or 0)
                    for j, (_, _, h) in enumerate(trial.obs, n)
                    if (d := edges[i].get(j)) is not None and (not d or slip is not None)
                ),
                default=None,
            )
            for i in range(n)
        ]

    largest = limits(F(0))
    verify(
        all(g is not None and g <= b for g, b in zip(largest, caps, strict=True)),
        "Reference upper response fails",
    )
    # Verify the exact breakpoint with two directional tests. At a finite
    # breakpoint a tight slot must depend only on positive-slope paths.
    radius = number(result["tolerance_mohm"])
    boundary = limits(radius / 1000 if radius is not None else None)
    verify(
        all(g is not None and g <= b for g, b in zip(boundary, caps, strict=True)),
        "Tolerance is too large",
    )
    if radius is not None:
        direct = limits(None)
        verify(
            radius >= 0
            and any(
                g == c and (z is None or z > c)
                for g, c, z in zip(boundary, caps, direct, strict=True)
            ),
            "Tolerance is not sharp",
        )
    verify(len(trial.seen) == result["matched_spent"], "Paid count differs")
    offers = [i for i, name in enumerate(trial.active) if name not in trial.seen]
    checks = 0
    for level in levels:
        report = result["scenarios"][level]
        slack = None if level == "unlimited" else F(level) / 1000
        maximum = limits(slack)
        exposed = [i for i, g in enumerate(maximum) if g is None or g > caps[i]]
        verify([slot[i] for i in exposed] == report["exposed_slots"], "Exposed set differs")
        if None in maximum:
            verify(report["peak_upper_mv"] is None, "Unbounded peak was capped")
        else:
            profile = list(map(F, order["cold_upper_mv"]))
            for u, h in zip(slot, maximum, strict=True):
                profile[u - 1] += h * trial.profile[u - 1]
            verify(max(profile) == F(report["peak_upper_mv"]), "Peak differs")
            if exposed:
                verify(max(profile) == F(report["breach_peak_mv"]), "Non-sharp example")
        masks = []
        for i in offers:
            worst = largest[i] + F(6, 10000)
            masks.append(
                sum(
                    1 << j
                    for j in exposed
                    if i in edges[j]
                    and (slack is not None or edges[j][i] == 0)
                    and worst + (slack or 0) * edges[j][i] <= caps[j]
                )
            )
        need = sum(1 << j for j in exposed)
        count, required, size = minimum(masks, need)
        checks += size
        verify(count == report["minimum_extra_contrasts"], "Exhaustive price differs")
        if count is not None:
            verify(
                [slot[offers[i]] for i in required] == report["necessary_matches"],
                "Different mandatory purchases",
            )
        budget = 15 - len(trial.seen)
        status = (
            "insufficient_menu"
            if count is None
            else "over_budget"
            if count > budget
            else "needs_evidence"
            if count
            else "retained"
        )
        verify(status == report["status"] and budget == report["unused_budget"], "Bad stop state")
    return checks


def run():
    for module in ("audit", "witness", "study"):
        verify(
            not any(
                k == "fork" or k.startswith("fork.") or k.endswith("order_margin." + module)
                for k in sys.modules
            ),
            "Use a separate process for the independent calculation",
        )
    report = json.loads((HERE / "study.json").read_text())
    levels = json.loads((HERE / "plan.json").read_text())["levels_mohm"]
    orders, scores, final = [
        load("results/carryover/" + name + ".json")["records"]
        for name in ("orders", "score", "opportunity")
    ]
    probes = {p["id"]: p for p in load("research/carryover-probes.json")["offers"]}
    chosen = {k for k, v in final.items() if v["ordered"]["terminal"] == "verified"}
    verify(
        len(final) == 61 and set(report["cases"]) == chosen and len(chosen) == 29, "Missing case"
    )
    actual = Counter(x["ordered"]["terminal"] for x in final.values())
    verify(dict(actual) == report["original"], "Cohort counts differ")
    checks = pairs = boundary = 0
    counts = {z: Counter() for z in levels}
    for k in sorted(chosen):
        result = report["cases"][k]
        checks += evaluate(
            orders[k]["result"], scores[k]["delayed"], probes, final[k]["ordered"], result, levels
        )
        boundary += result["tolerance_mohm"] is not None
        for z in levels:
            r = result["scenarios"][z]
            counts[z][r["status"]] += 1
            pairs += bool(r["exposed_slots"])
            if r["status"] == "needs_evidence":
                counts[z]["additional_contrasts"] += r["minimum_extra_contrasts"]
                counts[z]["reset_runs"] += 3 * r["minimum_extra_contrasts"]
    verify(
        counts == report["scenarios"]
        and pairs == report["constructed_pairs"]
        and boundary == report["extra_boundary_pairs"],
        "Table differs from workload records",
    )
    print(
        f"Checked {len(chosen)} thresholds, {len(levels) * len(chosen)} scenarios, "
        f"{checks} subsets including repeats across scenarios, {pairs} exposed cases."
    )


if __name__ == "__main__":
    run()
