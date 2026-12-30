"""Guaranteed service and favorable readings are distinct endpoints.

All rules receive the same feasibility table in the comparison. A
successful proof never relies on the numerical optimizer's status.
"""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from fork.io import plain, q, read, require, sha, write
from fork.portfolio import READINGS, check, run

from .current_study import ASK
from .reset_oracle import execute, portfolios
from .reset_ports import HERE, MENU, PLAN, evolution, protocol, verify
from .reset_study import archive, inputs

PINS = {
    "orders": "7c09e5433c4ea6f13d0b0dc547f65c184ce858062087333d7bb1e4950c6b5957",
    "oracle": "cce705257d711c058a4e9ad6973b66a705e9b3f4cedcabcee165dc8a524677a6",
    "designs": "fb8ed531e4be305d29a4e487fca128f53fe231b82cc7994d98b0d8baa4d0da25",
    "imported": "0f02126312cdbafad5ec03b055108908f2fb66e92e3497250509bc87435d834c",
}


def determinant(chosen, upper):
    """Exact determinant of I+V'V via the Gram matrix of at most two rows."""
    vec = []
    for r in chosen:
        noise = F(r["error_mv"]) + upper * min(F(r["delivery_ma"]), F(r["readback_error_ma"]))
        vec.append([max(0, F(r["command_ma"]) - k) / (10 * noise) for k in (10, 18, 26)])

    def dot(x, y):
        return sum(u * v for u, v in zip(x, y, strict=True))

    if not vec:
        return F(1)
    a = 1 + dot(vec[0], vec[0])
    if len(vec) == 1:
        return a
    require(len(vec) == 2, "Only the registered two-trial budget is supported")
    return a * (1 + dot(vec[1], vec[1])) - dot(*vec) ** 2


def candidates(job, order, menu, cells):
    options = portfolios(menu)
    prices = {k: sum(r["cost"] for r in z) for k, z in options.items()}
    upper = (F(job["history"][0]["drop_mv"][0]) + F("0.02")) / 10
    d_best = min(options, key=lambda k: (-determinant(options[k], upper), prices[k], k))
    capable = {k for k, x in cells.items() if x is not None}
    minimum = min((prices[k] for k in capable), default=None)
    actual = "+".join(order["tests"]) or "empty"
    require(
        order["status"] in ("insufficient_menu", "request", "verified")
        and minimum == order["price"]
        and ((actual in capable) == (minimum is not None)),
        "The two feasibility checks disagree",
    )
    single = min(
        (k for k in capable if len(options[k]) <= 1), key=lambda k: (prices[k], k), default="empty"
    )
    choices = {
        "Fork": [actual],
        "One with feasibility table": [single],
        "No test": ["empty"],
        "Largest precision": ["reference"],
        "Largest cheap": ["wide"],
        "D-optimal": [d_best],
        "Uniform": [k for k in options if k != "empty"],
    }
    rules = {}
    for rule, keys in choices.items():
        n = len(keys)
        rules[rule] = dict(
            guaranteed=F(sum(k in capable for k in keys), n),
            credits=F(sum(prices[k] for k in keys), n),
            tests=F(sum(len(options[k]) for k in keys), n),
        )
    return rules, d_best, single


def process(key, job, initial, menu, slope):
    rail = key[0]
    doc = initial
    rows = []
    r = doc["result"]
    reports = None
    while r["request"]:
        t = r["request"]
        y = evolution(rail, [t["command_ma"]], slope)[0]
        rows.append(
            dict(
                id=t["id"],
                reference="Nominal synthetic meter, analytical slot mean",
                readback_ma=t["command_ma"],
                drop_mv=str(round(y, 9)),
            )
        )
        reports = dict(format=READINGS, parent=r["plan_id"], readings=rows.copy())
        doc = run(job, ASK, menu, previous=doc, report=reports)
        r = check(job, ASK, menu, doc, report=reports)
    release = r["status"] == "verified"
    if not slope:
        require(release, "Reference class was not served")
    proposal = initial["result"]["contingent_ma"]
    original = max(evolution(rail, proposal, slope))
    applied = max(evolution(rail, r["verified_profile_ma"], slope)) if release else None
    if release:
        require(applied <= float(q(r["peak_bound_mv"])) + 1e-9, "Incorrect voltage ceiling")
    summary = dict(
        tested=1,
        attempts=len(rows),
        credits=r["spent"],
        released=int(release),
        release_errors=int(release and applied > 17),
        contingent_failures=int(original > 17),
        refused_good_contingent=int(original <= 17 and not release),
        changed=int(release and list(map(q, proposal)) != list(map(q, r["verified_profile_ma"]))),
    )
    return summary, dict(
        returns=reports,
        decision=sha(doc),
        status=r["status"],
        contingent_peak_mv=str(round(original, 8)),
        released_peak_mv=str(round(applied, 8)) if release else None,
    )


def run_study(*, dest=None):
    for name, pin in PINS.items():
        require(
            sha(read(HERE / (name + ".json"))) == pin, "Different archived instrument study " + name
        )
    menu = protocol()
    orders = archive()
    independent = execute(orders)
    designs = verify("designs", HERE / "designs.json", sha(orders))
    measured = read(HERE / "imported.json")
    require(len(measured["records"]) == 62, "Incomplete waveform import")
    records = {}
    totals = {}
    outcomes = {}
    counts = Counter()
    for key, job in inputs():
        d = orders["records"][key]
        old = read(HERE / "proofs" / (key + ".json"))
        groups = ("all", key[0], "added" if key[0] in "EF" else "exposed")
        predicted = old["proof"]["core"]["trace"]["result"]
        if key[0] in "EF":
            vals = designs["records"][key]["mean_mv"]
            height = max(map(F, vals))
            lo, high = map(F, predicted["exact_outer"])
            counts["new_designs"] += 1
            counts["inside"] += int(lo <= height <= high)
            counts["wrong"] += int(
                (d["original"] == "verified" and height > 17)
                or (d["original"] == "falsified" and height <= 17)
            )
            counts[d["original"]] += 1
        rules, d_best, single = candidates(job, d, menu, independent["cases"][key])
        for group in groups:
            aggregate = totals.setdefault(group, {})
            for rule, metrics in rules.items():
                aggregate.setdefault(rule, Counter()).update(metrics)
        row = dict(d_optimal=d_best, cheapest_single=single, guarantees=rules)
        if d["status"] == "request":
            counts["two_required"] += int(len(d["tests"]) > 1)
            for k, slope in (("linear", 0), ("knee", 0.65)):
                score, report = process(key, job, old, menu, slope)
                row[k] = report
                for group in groups:
                    outcomes.setdefault(group, {}).setdefault(k, Counter()).update(score)
        records[key] = row
        if dest:
            print("Scored", key, d_best, single, flush=True)
    result = plain(
        dict(
            format="fork.reset-results/1",
            plan=PLAN,
            menu=MENU,
            pins=PINS,
            totals=totals,
            returns=outcomes,
            checks=counts,
            records=records,
            scope="Simulated and mathematical outcomes on repeated inputs. Only the planned policy was run on returned voltages. Uniform is an expectation, not a sample.",
        )
    )
    if dest:
        write(dest, result)
    require(read(dest or HERE / "summary.json") == result, "Changed comparative evidence")
    print("Summary", sha(result))
    print("Checks", result["checks"])
    print("Cost", result["totals"]["all"])
    print("Outcomes", result["returns"]["all"])
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--save", type=Path)
    a = p.parse_args()
    run_study(dest=a.save)
