"""Rational search and independent decision checks for a seven-block excitation.

The checker replays every nonzero-lag cancellation, every signed corner
of the six-block obstruction and complete physical examples at three
different cheaper portfolios. A failed search is never an optimality proof.
"""

from __future__ import annotations

import argparse
from itertools import combinations_with_replacement, product

from fork.io import Q, plain, q, read, require, sha, write
from fork.work import coefficients, from_rows, parse, replay_amplitudes, work
from fork.work_attack import attack, verify
from fork.work_check import check
from fork.work_design import plan
from fork.work_six import select, signature
from fork.work_spice import netlist, simulate

from .work_cases import E, R, artifact
from .work_profile import word
from .work_records import validate_row

FOLDER = E / "prices/3"


def candidate(a, b, c, d):
    e = c + Q(d * d - b * b, 2 * a)
    f = (c + e) * Q(2 * a + c - e, 2 * d)
    energy = 4 * a * a + 2 * (b * b + c * c + d * d + e * e) + f * f
    return 16 * Q(139, 125) * (max(a, b, c) ** 2 + max(a, d, abs(e), abs(f)) ** 2) / energy


def search():
    """Bounded search in a three-parameter slice, reported as a construction."""
    for d in range(1, 40):
        for a in range(1, d + 1):
            for c in range(1, a + 1):
                radius = candidate(a, a, c, d)
                if radius < 3:
                    return (a, a, c, d), radius
    raise ArithmeticError("No seven-block code in this slice")


def support(s, z):
    p = parse(s)
    batch = from_rows(p, z["proof"]["batch"])
    keys = [a.key for a in batch]
    x, y = [replay_amplitudes(p, r.drive) for r in batch]
    a, b = [q(z["proof"]["weights"][k]) for k in keys]
    require(
        len(x) == len(y) == 7 and all(not v or Q(1, 2) <= abs(v) <= 1 for v in (*x, *y)),
        "Gain bound failed",
    )

    def total(t, lag):
        return sum(t[i] * t[j] for i in range(7) for j in range(7) if i - j == lag)

    exact = [a * total(x, k) + b * total(y, k) for k in range(7)]
    require(exact == [16, 0, 0, 0, 0, 0, 0], "Nonzero lag after combination")
    require((a + b) * Q(139, 125) < 3, "No strict clearance")
    return plain(
        dict(signals=[x, y], weights=[a, b], lag_vector=exact, noise=(a + b) * Q(139, 125))
    )


def sign_check():
    """Do not use the production correlation or sign reduction for this count."""
    pool = {}
    for w in product((-1, 1), repeat=6):
        s = tuple(sum(x * y for x, y in zip(w[:-i], w[i:], strict=True)) for i in range(1, 6))
        require(signature(w) == s, "Different signed correlation")
        pool[s] = w
    rows = 0
    for x, y in combinations_with_replacement(pool, 2):
        candidate = select(x, y)
        require(
            sum(map(abs, candidate)) == 2
            and min(sum(a * b for a, b in zip(z, candidate, strict=True)) for z in (x, y)) >= 2,
            "Invalid cut",
        )
        rows += 1
    require(rows == 210, "Different signature count")
    return rows


def portfolios():
    yield "six-six", [[1, 1, 1, 1, -1, -1], [-1, -1, -1, 1, -1, 1], [1]]
    yield "six-seven", [[1, 1, 1, 1, 1, 1], [1, 1, -1, 1, -1, 1, -1]]
    yield "sparse", [["1/2", 1, 0, 1, -1, -1, 1, -1, "3/4", 1, 1, 1, 1, "-1/2"]]


def simulate_one(case, query, s, probe, device, make, fresh):
    p = parse(s)
    target = work(p, coefficients(p, device), probe)
    out = R / "seven" / case / (query + ".json")
    if fresh or make:
        new = simulate(s, device, probe)
        require(abs(q(new["ngspice_pj"]) - target) < Q(1, 100000), "Fresh work disagrees")
        if make:
            write(out, new)
    z = read(out)
    validate_row(z, netlist(s, device, probe), target)
    return z["ngspice_pj"]


def run(make=False, *, spice=False, full=True):
    s, z, previous = [read(FOLDER / (k + ".json")) for k in ("spec", "certificate", "unrefined")]
    v = check(s, z)
    first = check(s, previous)
    require(
        v["minimum_slots"] == 244
        and first["adaptive_lower_slots"] == 212
        and first["sufficient_slots"] == 276,
        "Changed pricing frontier",
    )
    p = parse(s)
    grant = support(s, z)
    parameters, radius = search()
    require(q(grant["noise"]) == radius, "Independent construction differs")
    if full:
        require(
            plan(s) == z and plan(s, refine=False) == previous, "New plan on the previous example"
        )
    evidence = {}
    simulated = 0
    for case, data in portfolios():
        rows = [word(p, f"word{i}", t) for i, t in enumerate(data)]
        query = dict(format="fork.work-attempt/1", certificate=sha(z), trials=rows)
        doc = attack(s, z, query)
        result = verify(s, z, query, doc)
        require(
            result["cost_slots"] < 244 and result["target_pj"] == ["287", "293"], "Bad obstruction"
        )
        artifact(FOLDER / case / "attempt.json", query, make)
        artifact(FOLDER / case / "attack.json", doc, make)
        recorded = {}
        for name, device in doc["ports"].items():
            artifact(FOLDER / case / (name + ".json"), device, make)
            recorded[name] = {}
            for i, probe in enumerate(
                [*from_rows(p, rows), p.desired, *from_rows(p, z["proof"]["batch"])]
            ):
                value = simulate_one(case, f"{name}-{i}", s, probe, device, make, spice)
                recorded[name][probe.key] = value
                simulated += 1
        evidence[case] = dict(checked=result, simulated_pj=recorded)
        print("Continuous replay", case, result["cost_slots"], result["target_pj"], flush=True)
    report = plain(
        dict(
            format="fork.seven/1",
            superseded_interval=[212, 276],
            minimum=244,
            parameters=parameters,
            probes=grant,
            sign_pairs=sign_check(),
            simulations=simulated,
            examples=evidence,
            scope="Simulated pulses. Exact price for this authorized amplitude menu, reset charge, target and error contract.",
        )
    )
    artifact(R / "seven.json", report, make)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--save", action="store_true")
    p.add_argument("--spice", action="store_true")
    a = p.parse_args()
    print(sha(run(a.save, spice=a.spice)))
