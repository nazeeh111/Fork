"""Price arbitrary charge-constrained histories and compare rectangular pulses.

Known interval test endpoints come from the independent Bernstein control.
Replay uses the cold inputs and the two small optional evidence blocks in
each stored price. The reference solver never supplies a proof to Fork.
"""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from fork.carryover import check
from fork.io import plain, q, read, require, sha, write
from tools.cases import ROOT

from .carryover_controls import at, sufficient
from .carryover_orders import DEST, cases

PLAN = ROOT / "research/conditioning-plan.json"
FIXTURE = ROOT / "research/conditioning-fixture.json"


def rectangular(job, fixture):
    """Check each length by monotone bisection on the integer current."""
    profile = tuple(map(F, job["profile_ma"]))
    cold = tuple(map(F, job["cold_upper_mv"]))
    a, b = map(F, fixture["retention"])
    candidates = []
    require(
        fixture["permitted"] and fixture["quantum_ma"] == 1 and job["limit_mv"] == "17",
        "The control is for this fixed integer-grid study",
    )

    def compare(sequence):
        query = dict(read_ma=fixture["read_ma"], prefix_ma=sequence, error_mv=fixture["error_mv"])
        return sufficient(profile, cold, [query], a, b, "mixtures")

    def search(n, limit, drive):
        k = 0
        top = limit
        while k < top:
            m = (k + top) // 2
            ok = compare(drive(m))
            if ok is None:
                return "unresolved"
            if ok:
                top = m
            else:
                k = m + 1
        ans = compare(drive(k))
        if ans is None:
            return "unresolved"
        if not ans:
            return None
        return (k * n, n, k)

    length = fixture["max_prefix_slots"]
    peak = fixture["peak_ma"]

    def filled(m):
        v = [0] * length
        for t in range(length - 1, -1, -1):
            v[t] = min(m, peak)
            m -= v[t]
        return v

    block = search(1, peak * length, filled)
    if block == "unresolved":
        return {"status": "unresolved"}
    key = job["conditioning_quanta"]
    require(
        (block[0] if block is not None else None) == key, "Independent packed comparison differs"
    )
    if block is None:
        return dict(status="impossible")
    for length_i in range(1, length + 1):
        opt = search(length_i, peak, lambda m, n=length_i: [m] * n)
        if opt == "unresolved":
            return dict(status="unresolved")
        if opt is not None:
            candidates.append(opt)
    total, n, i = min(candidates)
    cost = 2 * (total + fixture["read_ma"]) * fixture["slot_ns"] if total else 0
    require(q(job["minimum_cost"]) <= cost, "Uniform drive claimed cheaper than optimum")
    return dict(status="checked", uniform_ma=i, uniform_length=n, uniform_pc=cost)


def adverse(job):
    """Independently propagate the recorded lower witness and its loss."""
    w = job["charge_lower_bound"]
    if not w:
        return
    z = w["alternative"]
    atoms = [(F(r), F(m)) for r, m in z["retention_mass"]]
    points = [(F(x), F(y)) for x, y in z["stress_to_ohm"]]

    def predicted(seq):
        state = sum(m * at(seq, r) for r, m in atoms)
        x, y = points[0]
        for u, v in points[1:]:
            if state <= u:
                return y + (v - y) * (state - x) / (u - x)
            x, y = u, v
        return y

    xs = list(map(F, job["profile_ma"]))
    voltage = [
        F(t) + x * predicted(xs[:i])
        for i, (t, x) in enumerate(zip(job["cold_upper_mv"], xs, strict=True))
    ]
    require(
        max(voltage) > 17 and list(map(F, z["drop_mv"])) == voltage, "Recheck opponent dynamics"
    )
    require(
        predicted(list(map(F, w["prefix_ma"]))) * 10 <= 2 * F(w["common_contrast_mv"]),
        "Witness cannot mimic the zero response",
    )


def study(path, *, create=False):
    controls = read(FIXTURE)
    require(controls["read_ma"] == 10 and controls["slot_ns"] == 200000, "Different fixture")
    records = {}
    counts = Counter()
    prior = None if create else read(path)
    for key, data in cases():
        if data is None:
            continue
        trial = dict(data, probes=controls)
        if create:
            from fork.carryover_search import run

            decision = run(**trial)
        else:
            decision = prior["records"][key]["decision"]
        z = check(**trial, document=decision)
        counts[z["status"]] += 1
        if z["status"] == "unresolved":
            comparison = {"status": "unresolved"}
        else:
            adverse(z)
            comparison = rectangular(z, controls)
        counts["control_" + comparison["status"]] += 1
        if comparison["status"] == "checked":
            cost = q(z["minimum_cost"])
            require(cost.denominator == 1, "Nonintegral study cost")
            counts["uniform_pc"] += comparison["uniform_pc"]
            counts["packed_pc"] += int(cost)
            counts["strict"] += int(cost < comparison["uniform_pc"])
        records[key] = dict(decision=decision, comparison=comparison)
        if create:
            print(key, z["status"], z.get("minimum_cost"), comparison, flush=True)
    require(len(records) == 61, "Unexpected study size")
    rows = plain(
        dict(
            format="fork.conditioning-results/1",
            plan=sha(read(PLAN)),
            fixture=sha(controls),
            records=records,
            summary=dict(counts),
        )
    )
    if create:
        write(path, rows)
    require(read(path) == rows, "Different history designs")
    print("Charge", sha(rows), dict(counts), flush=True)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    study(args.save or DEST / "charge.json", create=args.save is not None)
