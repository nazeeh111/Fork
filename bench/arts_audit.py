"""Offline replay of sealed Samsung assignments, intervals and scores.

The compact interval checker in this file is independent of both the online
monitor and the forecast generator. An integer greedy slope construction
tries to attain each endpoint. A lower observation and a supporting pair
must preclude even a small improvement. It also counts primary decisions
anew from the locked rows. Full mode reopens all raw files, regenerates all
policies and outcomes, and checks all other comparisons including controls.
"""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations

from fork.io import Q, read, require, sha
from tools.cases import ROOT

DIR = ROOT / "results/arts"
LOCK = "86f6823bc4bfbeace4d987f17d1e4e89b6cc3ce483767a0756c06862ce1e294f"
SCORE = "77b93215e3a57b4cbc0be2ead72a3b33837cfc39cdf8ff1e78da9f38a83c743e"
PRIMARY = "floor3650-e5"
ACTIONS = (0, *range(2, 10))


def check_files():
    from .arts import setup
    from .arts_source import register

    locks = read(DIR / "locks.json")
    require(sha(locks) == LOCK, "ARTS lock changed")
    source = (ROOT / "bench/arts_score.py").read_bytes()
    require(sha256(source).hexdigest() == locks["scorer"], "ARTS scorer changed")
    records = read(DIR / "score.json")
    tags = {key: read(DIR / f"{key}.json") for key in ("assignments", "forecasts")}
    names = set(register())
    for stage, index in tags.items():
        require(
            sha(index) == locks[stage] and index["settings"] == setup(), "Input or code changed"
        )
        require(set(index["files"]) == names, "ARTS run set differs")
        for name, pin in index["files"].items():
            require(sha(read(DIR / stage / (name + ".json"))) == pin, "Changed ARTS prediction")
    require(
        sha(records) == SCORE
        and set(records["records"]) == names
        and tags["forecasts"]["pilots"] == locks["assignments"]
        and records["forecast"] == locks["forecasts"],
        "Detached ARTS experiment",
    )
    return records


def attainable(boxes):
    """Walk forward to the steepest remaining lower ray, clamping at zero.

    Each ray is forced by some lower box. Interpolation through every box
    crossed before its contact is checked without division. A flat tail
    handles drops whose remaining lower bounds are all below the last knot.
    """
    i = 0
    x = 0
    while i + 1 < len(boxes):
        t = boxes[i][0]
        stop = len(boxes) - 1
        dx = 0
        dt = boxes[stop][0] - t
        for j in range(i + 1, len(boxes)):
            u, lo, _ = boxes[j]
            if (lo - x) * dt >= dx * (u - t):
                dx, dt, stop = lo - x, u - t, j
        for u, lo, hi in boxes[i + 1 : stop + 1]:
            height = x * dt + dx * (u - t)
            if not lo * dt <= height <= hi * dt:
                return False
        x += dx
        i = stop
    return True


def sharp(values, e, entry):
    """Check a recorded interval with a rational denominator on the upper end."""
    data = [(0, 0, 0), *((t, x - e, x + e) for t, x in values)]
    if entry is None:
        require(not attainable(data), "A compatible pulse was discarded")
        return
    left, right, den = entry[:3]
    require(den > 0 and left * den <= right, "Malformed interval")
    lo, hi = left + e, right - e * den
    require(any(z[1] == lo for z in data), "No sharp lower proof")
    support = {
        (a, b)
        for (a, floor, _), (b, _, u) in combinations(data, 2)
        if (10 - a) * (u - floor) * den == (hi - floor * den) * (b - a)
    }
    require(support, "No sharp upper proof")
    if len(entry) == 6:
        i, a, b = entry[3:]
        require(data[i][1] == lo and (a, b) in support, "Wrong named supporting observations")
    scaled = [(t, floor * den, u * den) for t, floor, u in data]
    require(
        attainable([*data, (10, lo, lo)]) and attainable([*scaled, (10, hi, hi)]),
        "An interval endpoint cannot be attained",
    )


def status(interval, limit):
    if interval is None:
        return "inconsistent"
    lo, n, d = interval[:3]
    if n <= d * limit:
        return "verified"
    if lo > limit:
        return "falsified"
    return "ambiguous"


def validate(frames):
    counts = Counter()
    totals = Counter()
    for file, ledger in frames["records"].items():
        assignments, forecasts = [
            read(DIR / part / (file + ".json")) for part in ("assignments", "forecasts")
        ]
        require(set(ledger) == set(assignments) == set(forecasts), "Different unit labels")
        for key, target in ledger.items():
            pred = forecasts[key]
            assignment = assignments[key]
            first, pilot = assignment["pilot"]
            limit = first - 3650000
            k = min(9, target["observed_rows"])
            require(
                k >= 1 and set(pred["intermediate"]) == set(map(str, range(2, k + 1))),
                "Rows past censoring",
            )
            history = [
                (1, first - pilot),
                *((j, first - pred["intermediate"][str(j)]) for j in range(2, k + 1)),
            ]
            for e in (5000, 25000):
                for j in range(1, k + 1):
                    sparse = pred["single"][str(e)][str(j if j > 1 else 0)]
                    sharp([history[0], history[j - 1]] if j > 1 else history[:1], e, sparse)
                    full = pred["prefix"][str(j)][str(e)]
                    sharp(history[:j], e, full)
                    counts["sparse"] += 1
                    counts["prefix"] += 1
            goal = target["endpoint_uv"]
            require((goal is None) == (target["observed_rows"] < 10), "Wrong target availability")
            z = assignment["questions"][PRIMARY]
            event = target["5000"]
            t = z["choice"]["Transport"]
            require(t == event["at"] and t in ACTIONS, "Wrong decision request")
            curve = pred["single"]["5000"]
            decision = status(curve[str(t)], limit) if t <= k else "missing"
            require(
                status(curve["0"], limit) == z["prior"] and decision == event["status"],
                "Compact verdict differs",
            )
            totals["starts"] += 1
            totals["reads"] += int(t != 0)
            totals["wait"] += max(0, t - 1)
            totals["unavailable"] += int(t > k)
            totals["censored"] += int(goal is None)
            if goal is None:
                continue
            totals["observed"] += 1
            out_of_spec = goal < 3650000
            totals["violations"] += out_of_spec
            totals["missed"] += out_of_spec and decision != "falsified"
            totals["false_pass"] += out_of_spec and decision == "verified"
            totals["false_rejection"] += not out_of_spec and decision == "falsified"
            totals["unresolved"] += decision not in ("falsified", "verified")
            totals["correct"] += decision == ("falsified" if out_of_spec else "verified")
            if t <= k and curve[str(t)]:
                lo, n, d = curve[str(t)]
                totals["finite"] += 1
                totals["covered"] += lo <= first - goal <= Q(n, d)
                totals["total_width_uv"] += Q(n, d) - lo
            observed = [*history, (10, first - goal)]
            delta = Q(target["deviation_uv"])
            allowed = delta + 5000
            require(
                delta >= 0
                and attainable([(0, 0, 0), *((j, v - allowed, v + allowed) for j, v in observed)]),
                "Claimed tolerance does not suffice",
            )
            if delta:
                from fork.shape import solve

                from .arts import shape_input

                spec = shape_input((first, pilot), 3650000, 5000, [first - v for _, v in observed])
                spec.update(horizon=11, budget=0)
                decision2 = solve(spec)["result"]
                require(
                    decision2["status"] == "inconsistent"
                    and Q(decision2["minimum_additional_error"]) == delta,
                    "Excess correction",
                )
                totals["contradicted_later"] += decision in ("verified", "falsified")
                counts["conflicts"] += 1
    totals["loss"] = (
        totals["unresolved"]
        + 10 * totals["false_pass"]
        + 5 * totals["false_rejection"]
        + Q(totals["wait"], 40)
    )
    expected = frames["results"][PRIMARY]["aggregate"]["Transport"]["raw"]
    for key, v in totals.items():
        require(Q(expected[key]) == v, "Mismatched primary " + key)
    print(
        f"Attainment and sharpness checks passed for {counts['sparse']} sparse and "
        f"{counts['prefix']} full forecasts, {counts['conflicts']} full-record incompatibilities",
        flush=True,
    )
    print(
        "Independently counted",
        totals["correct"],
        "correct,",
        totals["unresolved"],
        "unresolved,",
        totals["wait"],
        "wait units,",
        totals["reads"],
        "requests",
        flush=True,
    )
    return totals


def verify(full=False):
    frames = check_files()
    totals = validate(frames)
    if full:
        from .arts import forecasts, freeze
        from .arts_score import score

        pilots = freeze(DIR, False)
        print("All assignments regenerated from original files", flush=True)
        table = forecasts(DIR, pilots, False)
        print("All eligible observations, branch stops and forecasts regenerated", flush=True)
        require(sha(score(DIR, sha(table))) == SCORE, "Score changed from source")
        print("All file, cell, allocation and resampling results reproduced", flush=True)
    return totals


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", action="store_true")
    verify(p.parse_args().full)
