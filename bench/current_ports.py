"""Separate analytic and ngspice references for the preregistered synthetic rails.

Physics for these simulations never enters an engine job. All measurements
exported by this module are generated, including the four calibration pilots.
"""

from __future__ import annotations

import argparse
import math
import os
import re
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from fork.io import plain, q, read, require, sha, write
from fork.spice import command, number
from fork.trace_spice import means
from tools.cases import ROOT
from tools.current_data import PLAN_HASH, register

DEST = ROOT / "results/current"
TAU = 0.0002
N = 16
PILOT = (10, *([0] * (N - 1)))
NETWORKS = {
    "A": (0.20, [(0.065, 0.0006)]),
    "B": (0.38, [(0.11, 0.0004)]),
    "C": (0.48, [(0.06, 0.0002), (0.075, 0.001), (0.1, 0.003)]),
    "D": (0.32, []),
}
RING = (0.6, 0.00012, 0.001)


def kernel(which):
    """Independent current-step integrals in ohms, one coefficient per slot."""
    base, arcs = NETWORKS[which]
    out = [base] + [0.0] * (N - 1)
    for r, t in arcs:
        a = math.exp(-TAU / t)
        out[0] += r * (1 - t * (1 - a) / TAU)
        for k in range(1, N):
            out[k] += r * t / TAU * (1 - a) ** 2 * a ** (k - 1)
    if which == "D":
        r, l_h, c = RING
        alpha = 1 / (2 * r * c)
        omega = math.sqrt(1 / (l_h * c) - alpha**2)

        def f(k):
            t = k * TAU
            return (
                l_h
                / TAU
                * (
                    1
                    - math.exp(-alpha * t)
                    * (math.cos(omega * t) + alpha / omega * math.sin(omega * t))
                )
            )

        out[0] += f(1)
        for k in range(1, N):
            out[k] += f(k + 1) - 2 * f(k) + f(k - 1)
    return out


def response(which, x, *, knee=10, slope=0):
    h = kernel(which)
    vals = [float(q(v)) for v in x]
    return [
        sum(h[i - j] * vals[j] for j in range(i + 1)) + slope * max(0.0, vals[i] - knee)
        for i in range(len(vals))
    ]


def deck(which, load, slope=0):
    base, arcs = NETWORKS[which]
    amps = [float(q(v)) / 1000 for v in load]
    lines = [
        "Fork. Synthetic incremental delivery rail. No device control.",
        "Iload 0 input PWL(0 0",
    ]
    for j, u in enumerate(amps):
        require(0 <= u <= 1, "Only nonnegative benchmark currents")
        val = "0" if u == 0 else number(u)
        if u != (amps[j - 1] if j else 0):
            lines.append(f"+ {number((j + 1e-7) * TAU)} {val}")
        lines.append(f"+ {number((j + 1) * TAU)} {val}")
    lines[-1] += ")"
    if slope:
        lines += [
            "Vsense input post 0",
            f"Bdrop post branch V={number(slope)}*max(i(Vsense)-0.010,0)",
        ]
    else:
        lines += ["Vsense input branch 0"]
    lines += [f"Rseries branch n0 {number(base)}"]
    for i, (res, t) in enumerate(arcs):
        after = f"n{i + 1}" if i + 1 < len(arcs) else "0"
        lines.extend(
            [f"R{i} n{i} {after} {number(res)}", f"C{i} n{i} {after} {number(t / res)} IC=0"]
        )
    if which == "D":
        res, l_h, c = RING
        lines += [
            f"Rring n0 0 {number(res)}",
            f"Lring n0 0 {number(l_h)} IC=0",
            f"Cring n0 0 {number(c)} IC=0",
        ]
    dt = number(TAU / 220)
    lines.extend(
        [
            ".options reltol=1e-9 abstol=1e-13 vntol=1e-11 method=trap trtol=1",
            ".control",
            "set noaskquit",
            "set numdgt=16",
            "set wr_singlescale",
            f"tran {dt} {number(len(amps) * TAU)} 0 {dt} uic",
            "wrdata mean.dat v(input)",
            "quit",
            ".endc",
            ".end",
        ]
    )
    return ("\n".join(lines) + "\n").encode("ascii")


def run(which, load, slope=0, *, waveform=None):
    code = deck(which, load, slope)
    with TemporaryDirectory() as d:
        directory = Path(d)
        (directory / "spinit").write_text("* isolated pilot\n")
        (directory / "rail.cir").write_bytes(code)
        v = subprocess.run(
            [*command(), "-n", "-b", "rail.cir"],
            cwd=d,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=120,
            env=dict(os.environ, LC_ALL="C", SPICE_SCRIPTS=d, SPICE_LIB_DIR=d),
        )
        path = directory / "mean.dat"
        if v.returncode or not path.is_file() or path.stat().st_size > 32000000:
            raise RuntimeError((v.stdout + v.stderr)[-600:].decode(errors="replace"))
        raw = path.read_bytes()
    out, n = means(raw, TAU, len(load))
    trial = plain(
        dict(
            exit=v.returncode,
            points=n,
            mean_mv=out,
            time_series=sha256(raw).hexdigest(),
            deck=sha256(code).hexdigest(),
        )
    )
    verify_one(which, load, trial, slope)
    if waveform is not None:
        write(waveform, raw)
    return trial


def verify_one(which, load, item, slope=0):
    require(
        type(item["exit"]) is int
        and item["exit"] == 0
        and type(item["points"]) is int
        and item["points"] >= 100 * len(load)
        and len(set(item["time_series"])) > 1
        and re.fullmatch("[0-9a-f]{64}", item["time_series"])
        and sha256(deck(which, load, slope)).hexdigest() == item["deck"],
        "Different circuit or process failure",
    )
    analytic = response(which, load, slope=slope)
    error = max(abs(x - float(q(v))) for x, v in zip(analytic, item["mean_mv"], strict=True))
    require(error < 0.0003, "Independent circuit solution disagrees")
    return error


def version():
    v = subprocess.run(
        [*command(), "-n", "--version"],
        check=True,
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        timeout=30,
    )
    return re.search("ngspice-[0-9.]+", v.stdout + v.stderr).group()


def pilots(path, *, generate=False):
    register()
    if generate:
        jobs = {}
        for key in NETWORKS:
            jobs[key] = run(key, PILOT)
            print(key, flush=True)
        result = dict(
            plan=PLAN_HASH,
            format="fork.rail-pilot/1",
            simulation=version(),
            finished=datetime.now(UTC).isoformat(),
            records=jobs,
            scope="Simulated held-current impulse at 10 mA. Ideal zero-state one-port, finite numerical edge time.",
        )
        write(path, result)
    r = read(path)
    if not generate:
        from .receipt_pins import pinned

        pinned("pilots", r)
    require(r["plan"] == PLAN_HASH and set(r["records"]) == set(NETWORKS), "Different pilot set")
    for key, obs in r["records"].items():
        print(key, "mean error max", verify_one(key, PILOT, obs), flush=True)
    print("Pilot receipt", sha(r), flush=True)
    return r


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--record", type=Path)
    opt = a.parse_args()
    pilots(opt.record or DEST / "pilots.json", generate=bool(opt.record))
