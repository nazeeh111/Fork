"""Independent device transfer with two separate input barriers.

The planning stage uses the warm Panasonic development table and Leaf pilots.
The forecast stage may see the follow-up menu. The endpoint scorer is separate.
All 13 floors for a pulse use one common set of numeric interval certificates.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path

from fork.io import q, read, require, sha, write
from fork.obligations import choose, triage, verify
from fork.pulse import endpoint, plan
from fork.step import check_endpoint, check_plan
from tools.cases import ROOT
from tools.read_leaf import INDEX, data, pulses
from tools.read_pulses import runs

from .pulse import DEFAULT, STEPS, TERMINAL, WARM, gain, learned, locked, question, single
from .pulse_score import extract

FILE = ROOT / "research/leaf-plan.json"
PIN = "0a68b88db62214ae42253be3caaf4255bfac446bb3e16edf4fbe8c3e63fc7ecc"
WARM_LOCK = "b2c52e60f73677af0a9485e743c9f6e6cec449d93e5979c7ec7b76b4c5544344"
CFG = read(FILE)
DEST = ROOT / "results/leaf"
FLOORS = tuple(CFG["sensitivity_mv"])
TEMP = tuple(CFG["temperatures_C"])
PRIMARY = CFG["primary_limit_mv"]
ERROR = CFG["error_mv"]


def inputs():
    require(
        sha256(FILE.read_bytes()).hexdigest() == PIN and CFG["data_index_sha256"] == INDEX,
        "Changed transfer plan",
    )
    data("LICENSE.txt")
    frozen = locked(DEFAULT, "training", WARM_LOCK)
    return dict(
        source=frozen["source"],
        warm=WARM_LOCK,
        study=PIN,
        archive=INDEX,
        files={
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "tools/read_leaf.py",
                "fork/obligations.py",
                "bench/leaf.py",
                "bench/pulse_score.py",
            )
        },
    )


def decision(z, floor):
    """Apply the same outward prediction to each predeclared voltage floor."""
    if z["low"] is None:
        return z["status"]
    if q(z["low"]) >= floor:
        return "verified"
    if q(z["high"]) < floor:
        return "falsified"
    return "ambiguous"


def training():
    """Reuse the original warm record features, with threshold-specific rewards."""
    controls = {floor: {} for floor in FLOORS}
    frozen = locked(DEFAULT, "training", WARM_LOCK)
    for t in WARM:
        for raw in runs(t):
            y = raw.endpoint()["mv"]
            if y is None:
                continue
            pilot = raw.pilot()
            rec = read(DEFAULT / "warm" / str(ERROR) / (raw.key + ".json"))
            require(sha(rec) == frozen["files"][f"{raw.key}/{ERROR}"], "Warm policy replay changed")
            z = {int(j): extract(d, q(pilot["rest_mv"])) for j, d in rec["outcomes"].items()}
            for floor in FLOORS:
                if decision(z[0], floor) in TERMINAL:
                    continue
                # gain() expects the original 3200-mV threshold.
                u = {
                    str(j): str(gain(decision(z[j], floor), j, q(y) - floor + PRIMARY))
                    for j in (0, *STEPS)
                }
                controls[floor][raw.key] = dict(key=raw.key, radius=ERROR, pilot=pilot, utility=u)
    return controls


def spec_for(key, temp, pilot, floor):
    return dict(
        question(key, pilot, ERROR),
        condition=f"Leaf cell discharge {key} in {temp} C file",
        reference=f"batterysim/nissan-leaf-data {key} step 6",
        minimum_mv=floor,
        guard_mv=CFG["guard_mv"],
    )


def assignments(folder, *, make=False, deep=True):
    metadata = inputs()
    controls = training()
    rows = {}
    for t in TEMP:
        for raw in pulses(t):
            pilot = raw.pilot()
            base = spec_for(raw.key, t, pilot, PRIMARY)
            path = folder / "plans" / (raw.key + ".json")
            if make and not path.exists():
                prior = endpoint(base)
                profiles = {}
                for floor in FLOORS:
                    spec = dict(base, minimum_mv=floor)
                    profiles[str(floor)] = dict(guard=plan(spec), decision=choose(spec))
                write(path, dict(pilot=pilot, spec=base, profiles=profiles, prior=prior))
            item = read(path)
            require(item["spec"] == base and item["pilot"] == pilot, "Changed pilot metadata")
            if make or deep:
                check_endpoint(base, item["prior"])
            previous = extract({"receipt": item["prior"], "single_mv": None}, q(pilot["rest_mv"]))
            row = dict(key=raw.key, temperature=t, pilot=pilot, proof=sha(item), choices={})
            for floor in FLOORS:
                spec = dict(base, minimum_mv=floor)
                proof = item["profiles"][str(floor)]
                if make or deep:
                    simple = check_plan(spec, proof["guard"])
                    both = verify(spec, proof["decision"])
                else:
                    simple = proof["guard"]["result"]
                    both = proof["decision"]["result"]
                terminal = decision(previous, floor) in TERMINAL
                empirical = 0
                if not terminal and len(controls[floor]) >= 12:
                    empirical = learned({"control": controls[floor]}, pilot, ERROR)["step"]
                elif not terminal and controls[floor]:
                    # Use every eligible warm response if fewer than 12 qualify.
                    def reward(step, ref=controls[floor]):
                        return sum(q(v["utility"][str(step)]) for v in ref.values()), -step

                    empirical = max((0, *STEPS), key=reward)
                j, why = triage(spec, both)
                choices = dict(
                    Guard=simple["step"] or 0,
                    Detect=both["detect"]["step"] or 0,
                    Decide=both["both"]["step"] or 0,
                    Triage=j,
                    Learned=empirical,
                )
                row["choices"][str(floor)] = dict(
                    terminal=terminal,
                    reason="terminal" if terminal else why,
                    eligible_warm=len(controls[floor]),
                    actions={k: (0 if terminal else v) for k, v in choices.items()},
                )
            rows[raw.key] = row
        if make:
            print("Assignments", t, len(rows), flush=True)
    obj = dict(format="fork.leaf-assignments/1", inputs=metadata, rows=rows)
    if make:
        write(folder / "assignments.json", obj)
    require(obj == read(folder / "assignments.json"), "Transfer assignments changed")
    return obj


def registered(folder, key, expected):
    doc = read(folder / (key + ".json"))
    require(sha(doc) == expected and doc["inputs"] == inputs(), "Different Leaf lock or source")
    return doc


def predictions(folder, assignment, *, make=False, deep=True):
    require(assignment["inputs"] == inputs(), "Different Leaf plan or source")
    files = {}
    for t in TEMP:
        for raw in pulses(t):
            row = assignment["rows"][raw.key]
            require(row["pilot"] == raw.pilot() and row["temperature"] == t, "New input pilot")
            spec = spec_for(raw.key, t, row["pilot"], PRIMARY)
            samples = {
                str(j): dict(
                    step=j,
                    mv=raw.followup(j)["mv"],
                    question=sha(spec),
                    reference=f"{raw.key} step 6, {j}/2 seconds",
                )
                for j in STEPS
            }
            samples["0"] = None
            path = folder / "predictions" / (raw.key + ".json")
            if make and not path.exists():
                write(
                    path,
                    {
                        k: dict(
                            sample=obs, receipt=endpoint(spec, obs), single_mv=single(spec, obs)
                        )
                        for k, obs in samples.items()
                    },
                )
            item = read(path)
            for j, obs in samples.items():
                require(
                    obs == item[j]["sample"] and single(spec, obs) == item[j]["single_mv"],
                    "Leaf masked evidence error",
                )
                if deep or make:
                    check_endpoint(spec, item[j]["receipt"], obs)
            require(set(samples) == set(item), "Extra Leaf readings")
            files[raw.key] = sha(item)
        if make:
            print("Forecasts", t, len(files), flush=True)
    doc = dict(
        format="fork.leaf-predictions/1",
        inputs=assignment["inputs"],
        files=files,
        assignments=sha(assignment),
    )
    if make:
        write(folder / "predictions.json", doc)
    require(doc == read(folder / "predictions.json"), "Transfer forecast changed")
    return doc


def audit(folder, expected, deep):
    obj = registered(folder, "predictions", expected)
    a = assignments(folder, deep=deep)
    require(
        sha(a) == obj["assignments"] and predictions(folder, a, deep=deep) == obj,
        "Transfer pins changed",
    )
    return a, obj


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("assign", "forecast", "check"))
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--expected")
    a = p.parse_args()
    if a.stage == "assign":
        obj = assignments(a.folder, make=True)
    elif a.stage == "forecast":
        obj = predictions(a.folder, registered(a.folder, "assignments", a.expected), make=True)
    else:
        _, obj = audit(a.folder, a.expected, True)
    print(a.stage, sha(obj))
