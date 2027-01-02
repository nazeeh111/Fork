"""Exploratory BIT-EIS archive replay. Run python3 -B -S -m extensions.bridge.archive.

Only the recorded real impedances come from the study. Limits, allowable
measurements and uncertainties are constructed. This is no hardware validation.
See data/bit/README.md for provenance and the original license.
"""

import csv
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path

from fork.io import encode, q, require, sha

from . import engine

PINS = {
    "development": "0b062c646c5b8c46fed03285036fcf381496bf00a029f7f4d868ef44f90798f6",
    "assessment": "c4afd1a50d8128904fcd67485329cf8a647c03db8f4ff59d1089ecd268790aa6",
}
NODES = tuple(f"r{i:02d}" for i in range(21))
PILOTS, PROBES, TARGETS = NODES[::20], NODES[1::2], NODES[2:20:2]
ERROR, CAP, GUARD = map(q, ("0.04", "19.5", "19.15"))


def sweeps(split, count, frequencies):
    path = Path(__file__).resolve().parents[2] / "data" / "bit" / f"{split}.csv"
    data = path.read_bytes()
    require(sha256(data).hexdigest() == PINS[split], "Unexpected BIT-EIS archive")
    runs = defaultdict(dict)
    for row in csv.DictReader(data.decode("ascii").splitlines()):
        i = int(row["index"])
        if 0 <= i < len(NODES):
            freq = q(row["frequency_hz"])
            require(frequencies.setdefault(i, freq) == freq, "Frequency grid changed")
            run = runs[row["run"]]
            require(NODES[i] not in run, "Repeated frequency")
            run[NODES[i]] = q(row["re_mohm"])
    require(len(runs) == count and all(len(s) == 21 for s in runs.values()), "Incomplete split")
    return runs


def fit(training):
    for a, b in combinations(NODES, 2):
        values = [s[a] - s[b] for s in training]
        lo, hi = min(values), max(values)
        yield a, b, (hi + lo) / 2, (hi - lo) / 2


def request(links, pilots):
    nodes = {k: [0, 100] for k in NODES}
    for k, y in pilots.items():
        nodes[k] = [max(0, y - ERROR), min(100, y + ERROR)]
    return dict(
        format="fork.bridge/1",
        units="mohm",
        nodes=nodes,
        links=links,
        targets=dict.fromkeys(TARGETS, CAP),
        reference=dict.fromkeys(TARGETS, GUARD),
        actions=[dict(id=k, node=k, error=ERROR, cost=1, permitted=True) for k in PROBES],
        budget=10,
    )


def replay(doc, plan, sweep):
    record = dict(format="fork.bridge-returns/1", parent=sha(plan), readings=[])
    result = plan
    while result["status"] in ("needs_evidence", "incomplete"):
        k = result["next"]["id"]
        record["readings"].append(dict(id=k, value=sweep[k], reference="Archived real impedance"))
        result = engine.update(doc, plan, record, sha(result))
    return result["status"], result.get("spent", 0)


def spaced(count):
    # Nearest permitted indices to equal subdivisions between the two pilots.
    # Multiplication by count+1 avoids rounding. The lower index wins ties.
    return tuple(
        NODES[min(range(1, 20, 2), key=lambda i: abs(i * (count + 1) - 20 * j))]
        for j in range(1, count + 1)
    )


def baseline(model, keys, sweep):
    lo, hi, error = engine.intersection(model, [(k, sweep[k]) for k in keys])
    if error:
        return "inconsistent"
    if all(hi[k] <= CAP for k in TARGETS):
        return "covered"
    if any(lo[k] > CAP for k in TARGETS):
        return "forced_failure"
    return "unresolved"


def score(counts, status, safe, outside):
    counts[status] += 1
    counts["undecided"] += status not in ("covered", "forced_failure")
    counts["false_release"] += status == "covered" and not safe
    counts["false_reject"] += status == "forced_failure" and safe
    if status in ("covered", "forced_failure"):
        require(outside or safe == (status == "covered"), "Error inside transfer envelope")


def evaluate(bands, factor, assessment):
    links = [
        dict(left=a, right=b, lower=m - factor * r, upper=m + factor * r) for a, b, m, r in bands
    ]
    choices = [spaced(k) for k in range(len(PROBES) + 1)]
    require(all(len(set(v)) == i for i, v in enumerate(choices)), "Repeated baseline probe")
    initial, prices, spend, totals = Counter(), Counter(), Counter(), Counter()
    methods = {k: Counter() for k in ("bridge", "even_at_price", "even_at_spend")}
    for sweep in assessment:
        doc = request(links, {k: sweep[k] for k in PILOTS})
        plan = engine.solve(doc)
        price = plan["minimum_cost"]
        model = engine.parse(doc)
        # No quote means zero new readings. Matching spend is a retrospective
        # comparison because the observed stopping time can depend on readings.
        even = baseline(model, choices[price or 0], sweep)
        outcome, paid = replay(doc, plan, sweep)
        matched = baseline(model, choices[paid], sweep)

        # Score only after selection and replay, using the complete recorded sweep.
        require(all(0 <= y <= 100 for y in sweep.values()), "Recorded value outside node bounds")
        safe = all(sweep[k] <= CAP for k in TARGETS)
        bad = sum(abs(sweep[a] - sweep[b] - m) > factor * r for a, b, m, r in bands)
        initial[plan["status"]] += 1
        prices["none" if price is None else str(price)] += 1
        spend[str(paid)] += 1
        totals.update(
            sweeps=1,
            recorded_pass=int(safe),
            outside_sweeps=int(bad > 0),
            outside_pairs=bad,
            invalid_reference=int("reference_error" in plan),
            quoted=price or 0,
            spent=paid,
        )
        score(methods["bridge"], outcome, safe, bad)
        score(methods["even_at_price"], even, safe, bad)
        score(methods["even_at_spend"], matched, safe, bad)
    return dict(totals=totals, pilot=initial, price=prices, spend=spend, **methods)


def report():
    grid = {}
    train = sweeps("development", 80, grid)
    bands = tuple(fit(train.values()))
    test = sweeps("assessment", 71, grid)
    require(train.keys().isdisjoint(test), "Overlapping sweep identifiers")
    return {k: evaluate(bands, q(k), test.values()) for k in ("1.00", "1.25", "0.50")}


if __name__ == "__main__":
    results = report()
    print(encode(dict(results=results, sha256=sha(results))).decode(), end="")
