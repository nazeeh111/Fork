"""Open the simulated targets only for a frozen decision table.

The original design, the conditional release and a changed physical law
are different questions. Keep their scores separate.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from datetime import UTC, datetime
from fractions import Fraction as F
from pathlib import Path

from fork.calibration import observe
from fork.io import plain, q, read, require, sha, write

from .current_ports import pilots, response, run, verify_one, version
from .current_study import ASK, DEST, questions
from .receipt_pins import pinned

ISSUED = "527c09a86d73297fb1a66ad66cb35f7040c80b01c80a44254ec1d89885673266"


def load_registry(folder):
    table = read(folder / "issued.json")
    require(sha(table) == ISSUED, "Unfrozen current challenge")
    for key, _, s in questions(folder):
        row = table["decisions"][key]
        doc = read(folder / "proposals" / (key + ".json"))
        require(
            sha(doc) == row["proof"] and sha(s) == row["input"], "Different issued specification"
        )
        yield key, s, row, doc


def simulation_jobs(path):
    """One held-out design, one reset on the requested branches, two schedules."""
    for key, job, v, _ in load_registry(path):
        yield key + "/design", key[0], job["load_ma"], 0
        if v["price_status"] == "request":
            for condition, slope in (("linear", 0), ("nonlinear", 0.65)):
                yield key + "/" + condition + "-read", key[0], [v["minimum_ma"]], slope
                yield key + "/" + condition + "-test", key[0], v["proposed"], slope


def wave_folder(receipt):
    return receipt.parent / (receipt.name + "-waves")


def rerun(path, dest):
    """A new receipt always runs every deck. Never trust stale checkpoints."""
    require(not dest.is_symlink() and not dest.exists(), "Choose a fresh receipt")
    waves = wave_folder(dest)
    require(not waves.is_symlink() and not waves.exists(), "Choose a fresh waveform directory")
    program = version()
    start = datetime.now(UTC).isoformat()
    waves.mkdir(parents=True, exist_ok=False)
    records = {}
    for name, rail, x, slope in simulation_jobs(path):
        raw = waves / (name.replace("/", "_") + ".dat")
        item = run(rail, x, slope, waveform=raw)
        e = verify_one(rail, x, item, slope)
        records[name] = item
        print(name, len(x), e, flush=True)
    require(version() == program, "Simulator version changed within the run")
    write(
        dest,
        dict(
            format="fork.current-simulations/1",
            program=program,
            start=start,
            issued=ISSUED,
            end=datetime.now(UTC).isoformat(),
            trials=records,
            execution=dict(fresh=len(records), reused=0),
            scope="New generated decks. Waveforms are stored beside this receipt. No device validation.",
        ),
    )


def reintegrate(receipt, name, row, n):
    """Check local sequence identity and recompute the slot means from its bytes."""
    from hashlib import sha256

    from fork.trace_spice import means

    from .current_ports import TAU

    waves = wave_folder(receipt)
    source = waves / (name.replace("/", "_") + ".dat")
    require(
        not waves.is_symlink()
        and not source.is_symlink()
        and source.is_file()
        and source.stat().st_size <= 32000000,
        "Missing local simulator waveform",
    )
    raw = source.read_bytes()
    require(sha256(raw).hexdigest() == row["time_series"], "Local waveform digest mismatch")
    values, npoints = means(raw, TAU, n)
    require(
        npoints == row["points"] and plain(values) == row["mean_mv"],
        "Slot means disagree with the raw simulator waveform",
    )


def simulation_check(path, receipt, *, archived=True):
    data = read(receipt)
    if archived:
        pinned("workloads", data)
    begin, finish = (datetime.fromisoformat(data[k]) for k in ("start", "end"))
    require(
        begin.tzinfo is not None
        and finish.tzinfo is not None
        and begin <= finish
        and re.fullmatch(r"ngspice-[0-9.]+", data["program"]),
        "Invalid simulation metadata",
    )
    require(
        data["issued"] == ISSUED and data["format"] == "fork.current-simulations/1",
        "Unbound simulation record",
    )
    worst = 0
    names = set()
    for name, rail, x, slope in simulation_jobs(path):
        row = data["trials"][name]
        if not archived:
            reintegrate(receipt, name, row, len(x))
        worst = max(worst, verify_one(rail, x, row, slope))
        names.add(name)
    require(names == set(data["trials"]), "Extra workload output")
    if archived:
        require(
            len(names) == 188
            and len({r["deck"] for r in data["trials"].values()}) == 174
            and worst < 0.000013,
            "Stored integration comparison changed",
        )
    else:
        require(
            data.get("execution") == dict(fresh=len(names), reused=0),
            "A new simulation receipt requires full execution",
        )
        print("Re-integrated", len(names), "fresh waveforms. Reused 0.")
    return data["trials"], worst


def one(k, s, issued, proposal, obs):
    x = s["load_ma"]
    rail = k[0]
    height = max(response(rail, x))
    status = issued["status"]
    binary = status in ("verified", "falsified")
    low, high = [float(q(y)) for y in issued["range"]]
    numerical = max(float(q(v)) for v in obs[k + "/design"]["mean_mv"])
    require(
        low <= numerical <= high and (height <= 17) == (numerical <= 17),
        "Simulator peak outside the verified interval or on a different side of the limit",
    )
    metrics = Counter(
        n=1,
        original_wrong=int(binary and ((height <= 17) != (status == "verified"))),
        original_covered=int(low <= height <= high),
        original_decided=int(binary),
        original_released=int(status == "verified"),
        original_falsified=int(status == "falsified"),
        original_over_17=int(height > 17),
    )
    # This law cannot change any permitted 35 mA command, even at
    # maximum overshoot. It can defeat the 50 mA original proposal.
    silent = max(response(rail, x, knee=35.05, slope=2.0))
    metrics["silent_false_pass"] = int(status == "verified" and silent > 17)
    metrics["silent_violations"] = int(silent > 17)
    report = dict(
        design_mv=f"{height:.8f}",
        silent_mv=f"{silent:.8f}",
        prior=status,
        price=issued["price_status"],
    )
    if issued["price_status"] != "request":
        return report, metrics
    u = q(issued["minimum_ma"])
    plan = proposal["qualification"]
    metrics.update(ordered=1, cost=3)
    y = issued["proposed"]
    report["charge_pc"] = sum(x) * s["slot_ns"]
    for label, slope in (("linear", 0), ("nonlinear", 0.65)):
        v = obs[k + "/" + label + "-read"]["mean_mv"][0]
        measurement = dict(
            format="fork.calibration-reading/1",
            parent=sha(plan),
            reference="Generated " + label + " SPICE observation",
            delivered_ma=str(u),
            drop_mv=str(round(F(v), 3)),
        )
        readout = observe(s, proposal["certificate"], ASK, plan, measurement)
        # Independently compute the held-out peak at ALL slots, using
        # a different implementation than the numerical simulator.
        peak = max(response(rail, y, slope=slope))
        numerical = max(float(q(e)) for e in obs[k + "/" + label + "-test"]["mean_mv"])
        require((peak > 17) == (numerical > 17), "Threshold at numerical precision")
        passed = readout["status"] == "verified"
        alt = readout.get("recovery")
        record = dict(observation=measurement, readout=readout, withheld_mv=f"{peak:.8f}")
        if alt and "current_ma" in alt:
            final = max(response(rail, alt["current_ma"], slope=slope))
            record["alternate_mv"] = f"{final:.8f}"
            require(final <= 17, "Unsafe recovery in independent calculation")
        metrics[label + "_linear_rejected"] += int(readout.get("linear_excluded", False))
        metrics[label + "_cleared"] += int(passed)
        metrics[label + "_false_pass"] += int(passed and peak > 17)
        metrics[label + "_violations"] += int(peak > 17)
        metrics[label + "_refused_good"] += int(not passed and peak <= 17)
        if alt:
            metrics[label + "_" + alt["status"]] += 1
        report[label] = record
    return report, metrics


def score(folder=DEST, *, generate=False, simulation=None):
    pilots(folder / "pilots.json")
    receipt = simulation or folder / "simulations.json"
    obs, worst = simulation_check(folder, receipt, archived=simulation is None)
    results = {}
    groups = {
        k: Counter()
        for k in ("A", "B", "C", "D", "eligible", "all", *(f"file-{i}" for i in range(1, 5)))
    }
    for key, s, v, proposal in load_registry(folder):
        result, stats = one(key, s, v, proposal, obs)
        results[key] = result
        for group in ("all", key[0], "file-" + key.split("-")[1]):
            groups[group].update(stats)
        if key[0] != "D":
            groups["eligible"].update(stats)
    result = plain(
        dict(
            format="fork.workload-score/1",
            issued=ISSUED,
            records=results,
            totals=groups,
            scope="Slot-mean voltage on ideal synthetic circuits with adapted current profiles. A refusal of a good device is not a false pass. No hardware trials.",
        )
    )
    output = folder / "score.json"
    pinned("score", result)
    if generate:
        write(output, result)
    require(
        result == read(output),
        "Different numerical reading or release. Inspect the new trial separately.",
    )
    print("Workload simulations", len(obs), "worst mean discrepancy in mV", worst)
    print("Outcomes", result["totals"]["all"], flush=True)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--record", type=Path)
    p.add_argument("--save", action="store_true")
    arg = p.parse_args()
    if arg.record:
        rerun(arg.folder, arg.record)
    score(arg.folder, generate=arg.save, simulation=arg.record)
