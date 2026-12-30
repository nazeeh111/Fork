"""Rebuild each work deck and record the fresh simulator output, separately from the archive."""

from __future__ import annotations

import argparse
import re
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from fork.io import Q, fields, q, read, require, sha, write
from fork.spice import command
from fork.work import from_rows, parse
from fork.work_spice import netlist, simulate

from .cases import ROOT

OUT = ROOT / "results/work/execution.json"


def validate_row(row, deck, expected):
    fields(row, ("deck", "points", "ngspice_pj", "exact_pj", "error_pj"))
    delta = abs(q(row["ngspice_pj"]) - expected)
    require(
        row["deck"] == sha256(deck).hexdigest()
        and type(row["points"]) is int
        and 100 <= row["points"] <= 4_000_000
        and q(row["exact_pj"]) == expected
        and delta < Q(1, 100000)
        and 0 <= q(row["error_pj"]) < Q(1, 100000)
        and abs(delta - q(row["error_pj"])) <= Q(51, 10**12),
        "Invalid transient reference, points, deck or rounding error",
    )


def jobs():
    from .work_cases import E, R, trials

    initial = read(R / "transients.json")["records"]
    for trial, s, z, port in trials():
        p = parse(s)
        for a in (p.desired, *p.history, *from_rows(p, z["proof"]["batch"])):
            key = trial + "/" + a.key
            yield "lines/" + key, s, port, a, 0, initial[key]
    s = read(E / "spec.json")
    p = parse(s)
    batch = from_rows(p, read(E / "certificate.json")["proof"]["batch"])
    port = read(E / "pass/finite.json")["result"]["port"]
    for a in (p.desired, *p.history, *batch):
        for k in (0, 10):
            key = f"{a.key}-{k}"
            yield "sector/" + key, s, port, a, k, read(R / "sector" / (key + ".json"))
    for profile, stems in (("5", [""]), ("3", ["six-six", "six-seven", "sparse"])):
        root = E / "prices" / profile
        s = read(root / "spec.json")
        p = parse(s)
        extra = from_rows(p, read(root / "certificate.json")["proof"]["batch"])
        for stem in stems:
            rows = from_rows(p, read(root / stem / "attempt.json")["trials"])
            tasks = [*rows, p.desired]
            if stem:
                tasks.extend(extra)
            for tag, port in read(root / stem / "attack.json")["ports"].items():
                for i, a in enumerate(tasks):
                    key = f"seven/{stem}/{tag}-{i}" if stem else f"attacks/{tag}-{a.key}"
                    yield key, s, port, a, 0, read(R / (key + ".json"))


def recorded(events):
    require(type(events) is dict and len(events) == 80, "Invalid number of execution receipts")
    digests = set()
    for key, s, port, probe, k, archived in jobs():
        item = events[key]
        fields(item, ("exit", "size", "transient_sha256", "result"))
        require(
            type(item["exit"]) is int
            and item["exit"] == 0
            and type(item["size"]) is int
            and 1000 <= item["size"] <= 64000000
            and re.fullmatch("[0-9a-f]{64}", item["transient_sha256"]),
            "Simulation unsuccessful or missing output",
        )
        deck = netlist(s, port, probe, slope=k)
        exact = q(archived["exact_pj"])
        validate_row(archived, deck, exact)
        validate_row(item["result"], deck, exact)
        digests.add(item["result"]["deck"])
    require(len(digests) == 80, "Repeated or missing simulation")
    return str(max(q(row["result"]["error_pj"]) for row in events.values()))


def validate(receipt):
    fields(receipt, ("format", "version", "start", "end", "events", "largest_error_pj", "scope"))
    require(
        receipt["format"] == "fork.work-execution/1"
        and re.fullmatch(r"ngspice-[0-9.]+", receipt["version"])
        and datetime.fromisoformat(receipt["start"]) <= datetime.fromisoformat(receipt["end"])
        and receipt["largest_error_pj"] == recorded(receipt["events"]),
        "Different execution record",
    )
    return receipt


def run(destination=None):
    if destination is not None:
        require(not destination.exists(), "Choose a fresh file for the execution receipt")
        program = subprocess.run(
            [*command(), "-n", "--version"],
            capture_output=True,
            check=True,
            text=True,
            timeout=30,
            stdin=subprocess.DEVNULL,
        )
        version = re.search(r"ngspice-[0-9.]+", program.stdout + program.stderr)
        require(version is not None, "Simulator version unavailable")
        start = datetime.now(UTC).isoformat()
        events = {}
        for name, s, port, probe, k, _ in jobs():
            rows = []
            simulate(s, port, probe, slope=k, record=rows.append)
            require(len(rows) == 1 and name not in events, "Repeated simulation")
            events[name] = rows[0]
            print(name, rows[0]["result"]["ngspice_pj"], flush=True)
        receipt = dict(
            format="fork.work-execution/1",
            version=version.group(0),
            start=start,
            end=datetime.now(UTC).isoformat(),
            events=events,
            largest_error_pj=recorded(events),
            scope="Local ngspice execution. Hashes bind the generated deck and numerical transient. No raw output, hardware data or external attestation.",
        )
        write(destination, validate(receipt))
    from bench.receipt_pins import pinned

    stored = read(destination or OUT)
    verified = validate(pinned("work", stored) if destination is None else stored)
    print("Work execution record", sha(verified), verified["largest_error_pj"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path)
    run(p.parse_args().record)
