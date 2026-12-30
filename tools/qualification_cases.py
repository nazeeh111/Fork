"""Rebuild the cold-start scheduling case and its withheld candidate profiles."""

from __future__ import annotations

import argparse
from math import log
from pathlib import Path

from fork import check_qualification, qualify
from fork.calibration import opponent
from fork.io import Q, plain, q, read, require, sha, write
from fork.trace_files import csv_data, decimal, read_job

from .cases import ROOT

E = ROOT / "examples/accelerator"
R = ROOT / "results/accelerator"
A = Q(67, 100)
DROP = Q(12, 25)
LOAD = [3, 4, 5, 10, 21, 54, 1, 1, 0, 0, 0, 0]
ASK = dict(max_delay_slots=3, finish_slot=10, peak_ma=54, quantum_ma=1, linear_through_ma=10)


def truth(x, k):
    kernel = [DROP] + [Q(2, 25) * A**i for i in range(len(x) - 1)]
    return [
        sum(kernel[t - j] * q(x[j]) for j in range(t + 1)) + k * max(0, q(x[t]) - 10)
        for t in range(len(x))
    ]


def instance(root=E):
    """Source comparison for the synthetic CSV fixture."""
    inputs = dict(
        format="fork.trace/1",
        id="burst",
        source="synthetic",
        reference="Synthetic accelerator current budget. Illustrative reset measurement only.",
        condition="Current held in each 100 ns slot, slot-average voltage drop at the same port, zero state before each capture.",
        slot_ns=100,
        load_ma="load.csv",
        claim=dict(metric="peak_mv", limit=12, guard=1),
        history=[
            dict(
                id="pilot",
                reference="Synthetic 10 mA impulse, rounded to 0.0000001 mV",
                csv="pilot.csv",
                error_mv="0.06",
            )
        ],
        fixture=dict(
            peak_ma=20,
            signed=False,
            quantum_ma="0.1",
            delivery_ma="0.03",
            max_slots=1,
            reset_slots=2,
            budget_slots=3,
            permitted=True,
            error_mv="0.2",
            reason="One simulator slot. Hardware operation excluded.",
        ),
    )
    drive = [10] + [0] * 11
    return {
        "spec.json": inputs,
        "requirements.json": ASK,
        "load.csv": csv_data(("slot", "current_ma"), enumerate(LOAD, 1)),
        "pilot.csv": csv_data(
            ("slot", "current_ma", "drop_mv"),
            [
                [j + 1, v, decimal(round(value, 7))]
                for j, (v, value) in enumerate(zip(drive, truth(drive, 0), strict=True))
            ],
        ),
    }


def case(root=E, out=R, *, save=False):
    def verify(file, data):
        if save:
            write(file, data)
        if isinstance(data, bytes):
            require(file.read_bytes() == data, "Example CSV changed")
        else:
            require(read(file) == plain(data), "Different example " + file.name)

    for name, content in instance().items():
        verify(root / name, content)
    spec = read_job(root)
    doc = qualify(spec, ASK)
    z = check_qualification(spec, ASK, doc)
    verify(out / "decision.json", doc)
    x = doc["proof"]
    require(
        z["status"] == "request" and q(z["minimum_command_ma"]) == Q(151, 10), "Different minimum"
    )
    attack = opponent(spec, x["trace"], ASK, x["price"], 15)
    verify(out / "cheaper.json", attack)
    issued = q(z["minimum_command_ma"])
    scheduled = x["price"]["proof"]["schedule_ma"]
    cases = {}
    for label, k in (("linear", Q(0)), ("knee", Q(13, 20))):
        value = truth([issued], k)[0]
        report = dict(
            format="fork.calibration-reading/1",
            parent=z["request"]["parent"],
            reference=f"Synthetic {label} fixture. Exact current readback and mean slot voltage.",
            delivered_ma=decimal(issued),
            drop_mv=decimal(value),
        )
        verify(root / (label + ".json"), report)
        new = qualify(spec, ASK, report=report, previous=doc)
        answer = check_qualification(spec, ASK, new, report=report)
        verify(out / (label + ".json"), new)
        orig, final = (max(truth(v, k)) for v in (LOAD, scheduled))
        require(
            orig > 12 and (final <= 12) == (answer["status"] == "verified"),
            "Changed withheld outcome",
        )
        cases[label] = dict(
            measured_mv=value,
            original_mv=orig,
            revised_mv=final,
            status=answer["status"],
            linear_excluded=answer["observation"]["linear_excluded"],
            response=sha(new),
        )
        if label == "knee":
            alt = answer["observation"]["recovery"]
            require(
                alt["status"] == "requires_delay_change" and alt["minimum_delay_slots"] == 4,
                "Missing alternative",
            )
            cases[label].update(
                alternative_delay=alt["minimum_delay_slots"],
                alternative_mv=max(truth(alt["current_ma"], k)),
            )
    outcome = plain(
        dict(
            format="fork.burst-outcome/1",
            before=sha(doc),
            command_ma=issued,
            cases=cases,
            charge_pc=sum(LOAD) * 100,
            scope="Constructed RC response and an added dead zone, no measured hardware.",
        )
    )
    verify(out / "comparison.json", outcome)
    print("Burst", sha(outcome), flush=True)
    return outcome


def parameters():
    # Choose Rs+(R||C) so that h0=0.48 and h1=0.08 with pole 0.67.
    normalized = -1 / log(float(A))
    r = 0.08 / (normalized * (1 - float(A)) ** 2)
    rs = float(DROP) - r * (1 - normalized * (1 - float(A)))
    return rs, r, 1e-7 * normalized / r


def workloads():
    doc = read(R / "decision.json")
    issued = q(doc["result"]["minimum_command_ma"])
    revised = doc["proof"]["price"]["proof"]["schedule_ma"]
    for name, k in (("linear", Q(0)), ("knee", Q(13, 20))):
        yield name + "-pilot", [10] + [0] * 11, k
        yield name + "-calibration", [issued], k
        yield name + "-original", LOAD, k
        yield name + "-revised", revised, k
    yield (
        "knee-recovery",
        read(R / "knee.json")["result"]["observation"]["recovery"]["current_ma"],
        Q(13, 20),
    )


def deck(load, k):
    from fork.spice import number

    rs, r, c = parameters()
    start = ["Fork synthetic qualification. RC + optional static branch", "Iin 0 port PWL(0 0"]
    for j, u in enumerate(load):
        value = number(float(q(u)) / 1000) if q(u) else "0"
        start.append(f"+ {number((j + 1e-7) * 1e-7)} {value} {number((j + 1) * 1e-7)} {value}")
    start[-1] += ")"
    start.append("Vread port sensed 0")
    if k:
        start.append(f"Bknee sensed next V={number(float(k))}*max(i(Vread)-0.01,0)")
    else:
        start.append("Vconnect sensed next 0")
    start.extend(
        [
            f"Rseries next cap {number(rs)}",
            f"Rload cap 0 {number(r)}",
            f"Cload cap 0 {number(c)} IC=0",
            ".options reltol=1e-9 vntol=1e-11 abstol=1e-13 trtol=1",
            ".control",
            "set noaskquit",
            "set numdgt=16",
            "set wr_singlescale",
            f"tran 3e-10 {number(len(load) * 1e-7)} 0 3e-10 uic",
            "wrdata volts.dat v(port)",
            "quit",
            ".endc",
            ".end",
        ]
    )
    return ("\n".join(start) + "\n").encode("ascii")


def simulate(body, n):
    import hashlib
    import os
    import subprocess
    import tempfile

    from fork.spice import command
    from fork.trace_spice import means

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "spinit").write_text("* isolated qualification\n")
        (root / "load.cir").write_bytes(body)
        z = subprocess.run(
            [*command(), "-n", "-b", "load.cir"],
            cwd=d,
            env=dict(os.environ, LC_ALL="C", SPICE_LIB_DIR=d, SPICE_SCRIPTS=d),
            capture_output=True,
            timeout=120,
            check=True,
            stdin=subprocess.DEVNULL,
        )
        raw = (root / "volts.dat").read_bytes()
    obs, points = means(raw, 1e-7, n)
    return plain(
        dict(
            exit=z.returncode,
            points=points,
            wave=hashlib.sha256(raw).hexdigest(),
            deck=hashlib.sha256(body).hexdigest(),
            drop_mv=obs,
        )
    )


def spice(*, save=False, run=False):
    import hashlib
    import re
    from datetime import UTC, datetime

    f = R / "spice.json"
    if save:
        from bench.current_ports import version

        record = dict(
            simulator=version(),
            issued=datetime.now(UTC).isoformat(),
            parameters=plain(parameters()),
            decks={},
        )
    else:
        from bench.receipt_pins import pinned

        record = pinned("burst", read(f))
    require(
        re.fullmatch("ngspice-[0-9.]+", record["simulator"])
        and len(record["decks"]) in ((0,) if save else (9,)),
        "Different synthetic run",
    )
    require(
        max(abs(float(x) - y) for x, y in zip(record["parameters"], parameters(), strict=True))
        < 1e-12,
        "Different circuit",
    )
    worst = 0.0
    for name, load, k in workloads():
        body = deck(load, k)
        if save:
            record["decks"][name] = simulate(body, len(load))
        for row in [record["decks"][name]] + ([simulate(body, len(load))] if run else []):
            require(
                row["exit"] == 0
                and row["points"] > 100 * len(load)
                and re.fullmatch("[0-9a-f]{64}", row["wave"])
                and row["deck"] == hashlib.sha256(body).hexdigest(),
                "Detached simulation",
            )
            err = max(
                abs(float(q(a)) - float(b))
                for a, b in zip(row["drop_mv"], truth(load, k), strict=True)
            )
            require(err < 0.0001, "Numerical mean voltage differs from the RC calculation")
            worst = max(err, worst)
    if save:
        write(f, record)
    print("Checked nine simulated qualification decks. Largest mV error", worst, flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--save", action="store_true")
    a.add_argument("--spice", action="store_true")
    args = a.parse_args()
    case(save=args.save)
    spice(save=args.save, run=args.spice)
