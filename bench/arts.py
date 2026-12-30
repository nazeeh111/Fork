"""Two forecast locks for cell-level device transfer.

Stage one receives only a signed pilot pair per start. Stage two consumes
authorized intermediate rows, and never the withheld tenth observation.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path

from fork.io import Q, plain, read, require, sha, write
from fork.policy import clip, select_empirical, single_read
from fork.shape import FORMAT, solve
from tools.cases import ROOT
from tools.read_pulses import runs

from .arts_source import PLAN_HASH, records

DEFAULT = ROOT / "results/arts"
CONDITIONS = ((3650000, 5000), (3200000, 5000), (3800000, 5000), (3650000, 25000))
ACTIONS = tuple(range(2, 10))
METHODS = (
    "Pilot",
    "Guard",
    "Pair",
    "Learned",
    "Transport",
    "Uniform",
    "Matched",
    *(f"Index {j}" for j in ACTIONS),
)
CODE = (
    "bench/arts.py",
    "bench/arts_source.py",
    "tools/read_arts.py",
    "tools/read_pulses.py",
    "fork/shape.py",
    "fork/shape_check.py",
    "fork/policy.py",
    "fork/io.py",
)
OK = ("verified", "falsified")


def tag(f, e):
    return f"floor{f // 1000}-e{e // 1000}"


def setup():
    return dict(
        study=PLAN_HASH,
        source={k: sha256((ROOT / k).read_bytes()).hexdigest() for k in CODE},
        units="microvolts",
    )


def calibration():
    """No condition in the new cohort is in this warm-only table."""
    out = {}
    for t in (25, 10):
        for r in runs(t):
            if r.start + 50 < r.stop:
                ref = round(r.raw["Voltage"][r.start - 1] * 1_000_000)
                values = [
                    ref - round(r.raw["Voltage"][r.start + 5 * k] * 1_000_000) for k in range(1, 11)
                ]
                out[r.key] = (ref, values)
    require(len(out) >= 12, "Training table too small")
    return out


def learned_reward(d, limit, y, j):
    status = clip(d, limit)
    if status == "verified":
        err = 10 * int(y > limit)
    elif status == "falsified":
        err = 5 * int(y <= limit)
    else:
        err = 1
    return -40 * err - max(0, j - 1)


def learned_table(train):
    table = {}
    for f, e in CONDITIONS:
        rows = {}
        for name, (ref, delta) in train.items():
            scores = {}
            for j in (0, *ACTIONS):
                d = single_read(delta[0], e, 10, j or 1, delta[(j or 1) - 1])
                scores[j] = learned_reward(d, ref - f, delta[9], j)
            rows[name] = scores
        table[(f, e)] = rows
    return table


def shape_input(pilot, f, e, history=None):
    ref, voltage = pilot
    earlier = history or [voltage]
    k = len(earlier)
    return dict(
        format=FORMAT,
        source="archive",
        condition="ARTS-Lab HPPC indexed drop",
        reference="ARTS-Lab Samsung 30Q, changes from preceding row",
        unit="uV",
        limit=ref - f,
        target_error=e,
        instrument_error=e,
        guard=100000,
        horizon=10,
        history=[
            dict(at=i, value=ref - v, error=e, cost=int(i > 1)) for i, v in enumerate(earlier, 1)
        ],
        actions=[
            dict(at=i, permitted=True, cost=i - k, reason="Published pulse sample")
            for i in ACTIONS
            if i > k
        ],
        budget=9 - k,
    )


def assign(pilot, train, training):
    ref, v = pilot
    first = ref - v
    neighbors = sorted(
        train, key=lambda t: (abs(ref - train[t][0]) + 5 * abs(first - train[t][1][0]), t)
    )[:12]
    bank = [train[k][1][:9] for k in neighbors]
    by_question = {}
    for f, e in CONDITIONS:
        initial = clip(single_read(first, e, 10), ref - f)
        transport, hits = select_empirical(first, ref - f, e, 10, ACTIONS, bank)

        # Uniform report on a 2e-wide interval for each witness. Common
        # support has equal density. Mutual information equals 1-overlap.
        def advantage(j, first=first, e=e):
            gap = max(0, (first + e) * j - max(0, first - e))
            return min(1, Q(gap, 2 * e)) - Q(j - 1, 40), -j

        pair = max(ACTIONS, key=advantage)
        if advantage(pair)[0] <= 0:
            pair = 0
        totals = {j: sum(training[(f, e)][k][j] for k in neighbors) for j in (0, *ACTIONS)}
        learner = max(totals, key=lambda k, vals=totals: (vals[k], -k))
        profile = solve(shape_input(pilot, f, e))
        status = profile["result"]
        require(status["status"] == initial, "Pilot projections disagree")
        plan = status["plan"]
        guard = int(plan["at"]) if plan["status"] == "request" else 0
        rules = {
            "Pilot": 0,
            "Guard": guard,
            "Pair": pair,
            "Learned": learner,
            "Transport": transport,
        }
        rules.update({f"Index {j}": j for j in ACTIONS})
        if initial != "ambiguous":
            rules = dict.fromkeys(rules, 0)
        by_question[tag(f, e)] = dict(
            prior=initial,
            choice=rules,
            forecast_hits=hits,
            price=plan.get("minimum"),
            projection=sha(profile),
            learned_utility={str(j): z for j, z in totals.items()},
        )
    return dict(pilot=list(pilot), train_keys=neighbors, questions=by_question)


def agree(folder, filename, obj, make):
    file = folder / filename
    if make:
        write(file, obj)
    require(sha(read(file)) == sha(obj), "Changed " + filename)
    return sha(obj)


def freeze(folder, make):
    train = calibration()
    training = learned_table(train)
    roster = {}
    current = {}
    for name, group, audit in records():
        current[name] = audit
        batch = {r.key: assign(r.pilot(), train, training) for r in group}
        roster[name] = agree(folder, "assignments/" + name + ".json", batch, make)
        if make:
            print("Pilots", name, len(batch), flush=True)
    locked = dict(
        format="fork.arts-pilots/1",
        settings=setup(),
        training=sha(train),
        calibration_count=len(train),
        files=roster,
        current_audit=current,
    )
    agree(folder, "assignments.json", locked, make)
    return locked


def prefix_projection(series, e, horizon=10):
    """Integer proof of a shape endpoint. Independent replay uses exact rationals."""
    lows = [0, *[v - e for v in series]]
    highs = [0, *[v + e for v in series]]
    best = None
    for b, u in enumerate(highs):
        for a, lwr in enumerate(lows[:b]):
            if lwr > u:
                return None
            for c in range(b + 1, len(lows)):
                if (c - b) * lwr + (b - a) * lows[c] > (c - a) * u:
                    return None
            n = (horizon - a) * u - (horizon - b) * lwr
            if best is None or n * best[1] < best[0] * (b - a):
                best = (n, b - a, a, b)
    n, d, a, b = best
    left = max(lows)
    return [left - e, n + d * e, d, lows.index(left), a, b]


def prefix_status(d, limit):
    if d is None:
        return "inconsistent"
    low, num, den = d[:3]
    if low > limit:
        return "falsified"
    if num <= den * limit:
        return "verified"
    return "ambiguous"


def masked_prediction(pilot, read_one):
    ref, first = pilot
    projected = {}
    for eps in (5000, 25000):
        d = single_read(ref - first, eps, 10)
        projected[str(eps)] = {"0": d.compact() if d is not None else None}
    history = [ref - first]
    earliest = {}
    all_obs = {}
    prefixes = {}
    for j in range(1, 10):
        if j > 1:
            obs = read_one(j)
            if obs is None:
                break
            history.append(ref - obs)
            all_obs[str(j)] = obs
        prefix = {}
        for e in (5000, 25000):
            if j > 1:
                d = single_read(history[0], e, 10, j, history[-1])
                projected[str(e)][str(j)] = d.compact() if d is not None else None
            prefix[str(e)] = prefix_projection(history, e)
        prefixes[str(j)] = prefix
        # Each online policy sees only the present prefix. Other rows remain
        # in the evaluator for later controls and shape diagnosis.
        for f, e in CONDITIONS:
            key = tag(f, e)
            if key in earliest:
                continue
            status = prefix_status(prefix[str(e)], ref - f)
            if status != "ambiguous" or j == 9:
                earliest[key] = dict(at=j, status=status)
    return plain(dict(intermediate=all_obs, single=projected, prefix=prefixes, stops=earliest))


def record_lock(folder, stage, expected):
    z = read(folder / (stage + ".json"))
    require(sha(z) == expected and z["settings"] == setup(), "Wrong assignment or source digest")
    return z


def forecasts(folder, pilots, make):
    require(pilots["settings"] == setup(), "Changed pilot source")
    hashes = {}
    for name, group, _ in records():
        batch = read(folder / "assignments" / (name + ".json"))
        require(pilots["files"][name] == sha(batch), "Different initial recommendations")
        out = {}
        for r in group:
            pilot = r.pilot()
            require(list(pilot) == batch[r.key]["pilot"], "Different initial reading")
            out[r.key] = masked_prediction(pilot, r.read)
        hashes[name] = agree(folder, "forecasts/" + name + ".json", out, make)
        if make:
            print("Predictions", name, len(out), flush=True)
    report = dict(
        format="fork.arts-forecasts/1", settings=setup(), pilots=sha(pilots), files=hashes
    )
    agree(folder, "forecasts.json", report, make)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("assign", "predict"))
    p.add_argument("--expected")
    p.add_argument("--folder", type=Path, default=DEFAULT)
    a = p.parse_args()
    if a.stage == "assign":
        obj = freeze(a.folder, True)
    else:
        obj = forecasts(a.folder, record_lock(a.folder, "assignments", a.expected), True)
    print(a.stage, sha(obj), flush=True)
