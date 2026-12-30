"""Cold pulse predictions. No cold endpoint access in these three stages.

Public retrospective replay, one article. The study plan pins conditions,
exclusions, candidate timings and metrics. All proof records can be checked
again using only the standard library, without generating any new network.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from fork.check import display
from fork.io import Q, plain, q, read, require, sha, write
from fork.pulse import endpoint, h, inverse, plan
from fork.step import check_endpoint, check_plan
from tools.cases import ROOT
from tools.read_pulses import INDEX, runs

FILE = ROOT / "research/pulse-plan.json"
PIN = "c6e68342dab377564ce85c6e40d09f83c0fa78678be0933ae1c6b1cb095c70db"
CFG = read(FILE)
DEFAULT = ROOT / "results/pulse"
WARM = tuple(CFG["development_C"])
COLD = tuple(CFG["assessment_C"])
STEPS = tuple(CFG["steps"])
RADII = (CFG["primary_error_mv"], CFG["sensitivity_error_mv"])
OK = ("verified", "falsified")
TERMINAL = (*OK, "inconsistent")
CODE = (
    "tools/read_pulses.py",
    "bench/pulse.py",
    *(
        "fork/" + k + ".py"
        for k in ("__init__", "io", "check", "model", "cover", "poly", "proof", "step", "pulse")
    ),
)


def source():
    require(sha256(FILE.read_bytes()).hexdigest() == PIN, "Different pulse study plan")
    return {
        "plan_sha256": PIN,
        "data_sha256": INDEX,
        "code": {k: sha256((ROOT / k).read_bytes()).hexdigest() for k in CODE},
    }


def question(key, pilot, radius):
    return dict(
        format="fork.pulse/1",
        id=key,
        source="archive",
        condition=f"Kollmeyer HPPC {key} indexed discharge",
        reference=f"10.17632/wykht8y7tg.1 {key} reference and pilot",
        period_ms=CFG["period_ms"],
        horizon=CFG["horizon"],
        rest_mv=pilot["rest_mv"],
        pilot_mv=pilot["pilot_mv"],
        minimum_mv=CFG["minimum_mv"],
        guard_mv=CFG["guard_mv"],
        target_error_mv=radius,
        pilot_error_mv=radius,
        budget=CFG["budget"],
        actions=[
            dict(
                step=j,
                error_mv=radius,
                cost=j - 1,
                permitted=True,
                reason="Public archive lookup only",
            )
            for j in STEPS
        ],
    )


def single(spec, obs):
    """Point control. The first drop fixes mass. Fit one retention to the next."""
    base = q(spec["rest_mv"])
    a = max(Q(0), base - q(spec["pilot_mv"]))
    if obs is None or not a:
        return display(base - a)
    j = obs["step"]
    r = min(Q(j), max(Q(1), (base - q(obs["mv"])) / a))
    x = inverse(j, r, 32)[0]
    return display(base - a * h(spec["horizon"], x))


def trial(spec, j, reading):
    if not j or reading is None:
        return None
    return dict(
        question=sha(spec), step=j, mv=reading["mv"], reference=f"{spec['id']} row +{5 * j}"
    )


@dataclass
class Depot:
    root: Path
    create: bool
    deep: bool = True

    def record(self, rel, maker):
        p = self.root / rel
        if self.create and not p.exists():
            write(p, maker())
        return read(p)

    def certify(self, spec, j, reading, make):
        if j and reading is None:
            return None
        obs = trial(spec, j, reading)
        return dict(receipt=make(), sample=obs, single_mv=single(spec, obs))

    def sweep(self, record, base, radius, phase):
        """Read only scheduled rows. Validate records against original inputs."""
        spec = question(record.key, base["pilot"], radius)
        permitted = [0] if base.get("terminal") else [0, *STEPS]
        follow = {j: record.followup(j) for j in permitted if j}

        def make():
            outputs = {}
            for j in permitted:
                obs = trial(spec, j, follow.get(j))
                outputs[str(j)] = self.certify(
                    spec, j, follow.get(j), lambda obs=obs: endpoint(spec, obs)
                )
            return dict(outcomes=outputs, readings={str(k): v for k, v in follow.items()})

        key = f"{phase}/{radius}/{record.key}.json"
        table = self.record(key, make)
        require(
            table["readings"] == {str(k): v for k, v in follow.items()}
            and set(table["outcomes"]) == set(map(str, permitted)),
            "Candidate reading changed",
        )
        results = {}
        for j in permitted:
            z = table["outcomes"][str(j)]
            obs = trial(spec, j, follow.get(j))
            if j and obs is None:
                require(z is None, "Fabricated reading after pulse ended")
                results[j] = None
                continue
            require(
                z["sample"] == obs and z["single_mv"] == single(spec, obs),
                "Point fit or sample changed",
            )
            rec = z["receipt"]
            if self.deep or self.create:
                check_endpoint(spec, rec, obs)
            results[j] = rec["result"]["status"]
        return table, results


def charge(step):
    return max(0, step - 1)


def gain(status, step, y):
    credit = 0
    if status in OK:
        credit = 1 if (status == "verified") == (q(y) >= CFG["minimum_mv"]) else -4
    return credit - Q(charge(step), 5 * CFG["budget"])


def warm(depot):
    control = {}
    lock = {}
    for t in WARM:
        for record in runs(t):
            pilot = record.pilot()
            y = record.endpoint()["mv"]
            for e in RADII:
                table, status = depot.sweep(record, {"pilot": pilot}, e, "warm")
                lock[f"{record.key}/{e}"] = sha(table)
                if y is not None and status[0] not in TERMINAL:
                    utility = {str(j): str(gain(status[j], j, y)) for j in (0, *STEPS)}
                    control[f"{record.key}/{e}"] = dict(
                        key=record.key, radius=e, pilot=pilot, utility=utility
                    )
        if depot.create:
            print("warm", t, "files", len(lock), flush=True)
    document = dict(format="fork.pulse-training/1", source=source(), files=lock, control=control)
    if depot.create:
        write(depot.root / "training.json", document)
    require(read(depot.root / "training.json") == document, "Warm study changed")
    return document


def features(p):
    v = q(p["rest_mv"])
    return v / 500, (v - q(p["pilot_mv"])) / 500, Q(p["initial_ma"], 5000)


def learned(training, pilot, e):
    a = features(pilot)

    def distance(d):
        return sum(abs(u - v) for u, v in zip(a, features(d["pilot"]), strict=True)), d["key"]

    eligible = [c for c in training["control"].values() if c["radius"] == e]
    neighbors = sorted(eligible, key=distance)[:12]
    require(len(neighbors) == 12, "Insufficient warm cases")
    score = {
        str(j): sum(q(r["utility"][str(j)]) for r in neighbors) / len(neighbors)
        for j in (0, *STEPS)
    }
    choice = max((0, *STEPS), key=lambda k: (score[str(k)], -charge(k), -k))
    return plain(dict(step=choice, values=score, neighbors=[d["key"] for d in neighbors]))


def plan_rows(depot, training):
    require(training["source"] == source(), "Unpinned training data")
    lock = {}
    for t in COLD:
        for rec in runs(t):
            pilot = rec.pilot()
            for e in RADII:
                row = dict(key=rec.key, temperature=t, radius=e, pilot=pilot)
                if pilot is not None:
                    spec = question(rec.key, pilot, e)

                    def make(spec=spec):
                        return dict(spec=spec, decision=plan(spec), prior=endpoint(spec))

                    doc = depot.record(f"plans/{e}/{rec.key}.json", make)
                    require(doc["spec"] == spec, "Different pilot")
                    if depot.deep or depot.create:
                        result = check_plan(spec, doc["decision"])
                        initial = check_endpoint(spec, doc["prior"])
                    else:
                        result, initial = doc["decision"]["result"], doc["prior"]["result"]
                    terminal = initial["status"] in TERMINAL
                    row.update(
                        proof=sha(doc),
                        terminal=terminal,
                        prior=initial["status"],
                        guard=result["status"],
                        fork=(result["step"] or 0) if not terminal else 0,
                        learned=learned(training, pilot, e) if not terminal else {"step": 0},
                    )
                lock[f"{rec.key}/{e}"] = row
        if depot.create:
            print("cold plans", t, len(lock), flush=True)
    obj = dict(
        format="fork.pulse-assignments/1", source=source(), training=sha(training), rows=lock
    )
    if depot.create:
        write(depot.root / "assignments.json", obj)
    require(obj == read(depot.root / "assignments.json"), "Assignments changed")
    return obj


def forecasts(depot, assignment):
    require(assignment["source"] == source(), "Source changed before second lock")
    lock = {}
    for t in COLD:
        for r in runs(t):
            for e in RADII:
                key = f"{r.key}/{e}"
                row = assignment["rows"][key]
                require(r.pilot() == row["pilot"] and r.temp == row["temperature"], "Pilot changed")
                if row["pilot"] is None:
                    lock[key] = None
                    continue
                table, _ = depot.sweep(r, row, e, "predictions")
                receipt = table["outcomes"]["0"]["receipt"]
                prior = read(depot.root / "plans" / str(e) / (r.key + ".json"))
                require(sha(prior) == row["proof"] and prior["prior"] == receipt, "Different prior")
                lock[key] = sha(table)
        if depot.create:
            print("forecast", t, len(lock), flush=True)
    doc = dict(
        format="fork.pulse-predictions/1", source=source(), assignments=sha(assignment), files=lock
    )
    if depot.create:
        write(depot.root / "predictions.json", doc)
    require(doc == read(depot.root / "predictions.json"), "Forecast changed")
    return doc


def locked(folder, name, digest):
    item = read(folder / (name + ".json"))
    require(sha(item) == digest and item["source"] == source(), "Lock or source mismatch")
    return item


def verify_forecasts(folder, expected, *, deep):
    depot = Depot(folder, False, deep)
    truth = locked(folder, "predictions", expected)
    train = warm(depot)
    assignment = plan_rows(depot, train)
    require(forecasts(depot, assignment) == truth, "Prediction replay failed")
    return assignment, truth


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("train", "assign", "forecast", "check"))
    p.add_argument("--folder", type=Path, default=DEFAULT)
    p.add_argument("--expected")
    a = p.parse_args()
    depot = Depot(a.folder, True)
    if a.stage == "train":
        obj = warm(depot)
    elif a.stage == "assign":
        obj = plan_rows(depot, locked(a.folder, "training", a.expected))
    elif a.stage == "forecast":
        obj = forecasts(depot, locked(a.folder, "assignments", a.expected))
    else:
        _, obj = verify_forecasts(a.folder, a.expected, deep=True)
    print(a.stage, sha(obj), flush=True)


if __name__ == "__main__":
    main()
