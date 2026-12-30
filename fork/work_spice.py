"""Optional numerical validation of a generated port. No raw deck input."""

from __future__ import annotations

import math
import os
import subprocess
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

from .io import q, require, sha, write
from .spice import command, number
from .work import coefficients, from_rows, parse, work
from .work_check import check


def signed(v):
    return "0" if not v else ("-" if v < 0 else "") + number(float(abs(v)))


def netlist(spec, port, probe, *, slope=0):
    """Build a zero-initialized one-port with ordinary lossless T elements."""
    p = parse(spec)
    coefficients(p, port)
    period = float(q(spec["slot_ns"])) * 1e-9
    amp = float(q(spec["peak_ma"])) * 1e-3
    require(1e-12 <= period <= 1 and 1e-9 <= amp <= 10, "Unsupported simulation units")
    require(len(port["lines"]) <= 64, "Too many cascaded lines for the simulator adapter")
    slope = q(slope)
    require(slope >= 0, "A passive dead zone needs a nonnegative slope")
    wave = [
        "Fork pulse work cross-check. Generated network. Simulation only.",
        "Iport 0 input PWL(0 0",
    ]
    for n, x in enumerate(probe.drive):
        if slope and abs(x) > 1:
            tau = 0.5 / abs(float(x))
            edge = amp if x > 0 else -amp
            wave.append(
                f"+ {signed((n + tau) * period)} {signed(edge)} {signed((n + 0.5) * period)} {signed(amp * float(x))}"
            )
            wave.append(
                f"+ {signed((n + 1 - tau) * period)} {signed(edge)} {signed((n + 1) * period)} 0"
            )
            continue
        wave.append(
            f"+ {signed((n + 0.5) * period)} {signed(amp * float(x))} {signed((n + 1) * period)} 0"
        )
    wave[-1] += ")"
    if slope:
        peak = signed(amp)
        wave.extend(
            [
                "Vmonitor input knee 0",
                f"Bdead knee port V={signed(slope)}*(max(i(Vmonitor)-{peak},0)+min(i(Vmonitor)+{peak},0))",
            ]
        )
    else:
        wave.append("Vmonitor input port 0")
    before = "port"
    for k, row in enumerate(port["lines"], 1):
        z, load, delay = q(row["ohm"]), q(row["load_ohm"]), row["round_trip"]
        stop = f"p{k}"
        wave.extend(
            [
                f"T{k} {before} {stop} term{k} 0 Z0={signed(z)} TD={signed(delay * period / 2)}",
                f"R{k} term{k} 0 {signed(load)}",
            ]
        )
        before = stop
    fixed = q(port["series_ohm"])
    change = port["drift_ohm"]
    if change:
        # In a test rig this synchronized perturbation is an assumption.
        # Here a numerical resistance control switches at zero drive.
        levels = [fixed + q(v) for v in change]
        require(min(levels) > 0, "Simulation of switched resistance needs strictly positive values")
        wave.append("Vset set 0 PWL(0 " + signed(levels[0]))
        for t, (a, b) in enumerate(pairwise(levels), 1):
            if a != b and t < len(probe.drive):
                wave.append(
                    f"+ {signed((t - 1e-5) * period)} {signed(a)} {signed(t * period)} {signed(b)}"
                )
        wave.append(
            f"+ {signed(len(probe.drive) * period)} {signed(levels[len(probe.drive) - 1])})"
        )
        wave.append(f"Rseries {before} 0 R=V(set)")
    elif fixed:
        wave.append(f"Rseries {before} 0 {signed(fixed)}")
    else:
        wave.append(f"Vshort {before} 0 0")
    h = number(period / 60)
    stop = number(len(probe.drive) * period)
    wave.extend(
        [
            ".options reltol=1e-9 abstol=1e-13 vntol=1e-11 trtol=1",
            ".control",
            "set noaskquit",
            "set numdgt=16",
            "set wr_singlescale",
            f"tran {h} {stop} 0 {h}",
            "wrdata energy.dat v(knee) i(Vmonitor)"
            if slope
            else "wrdata energy.dat v(port) i(Vmonitor)",
            "quit",
            ".endc",
            ".end",
        ]
    )
    return ("\n".join(wave) + "\n").encode("ascii")


def integrate(data, duration):
    """Integral of the product of piecewise-linear interpolants, in pJ."""
    table = []
    for line in data.splitlines():
        t, v, i = map(float, line.split())
        require(all(math.isfinite(x) for x in (t, v, i)), "Nonfinite transient")
        table.append((t, v, i))
    require(
        len(table) >= 12
        and abs(table[0][0]) < duration * 1e-12
        and abs(table[-1][0] - duration) < duration * 1e-8,
        "Incomplete transient",
    )
    terms = []
    for (a, v, x), (b, w, y) in pairwise(table):
        require(a <= b, "Reversed transient")
        terms.append((b - a) * (2 * v * x + v * y + w * x + 2 * w * y) / 6)
    return math.fsum(terms) * 1e12, len(table)


def simulate(spec, port, probe, *, slope=0, record=None):
    """Only decks reconstructed here are eligible for execution."""
    deck = netlist(spec, port, probe, slope=slope)
    duration = len(probe.drive) * float(q(spec["slot_ns"])) * 1e-9
    with TemporaryDirectory() as temp:
        path = Path(temp)
        (path / "input.cir").write_bytes(deck)
        (path / "spinit").write_text("* isolated transient test\n")
        v = subprocess.run(
            [*command(), "-n", "-b", "input.cir"],
            cwd=path,
            capture_output=True,
            timeout=240,
            stdin=subprocess.DEVNULL,
            env=dict(os.environ, LC_ALL="C", SPICE_SCRIPTS=temp, SPICE_LIB_DIR=temp),
        )
        out = path / "energy.dat"
        if v.returncode or not out.is_file() or out.stat().st_size > 64000000:
            raise RuntimeError((v.stdout + v.stderr)[-980:].decode(errors="replace"))
        signal = out.read_bytes()
        value, n = integrate(signal, duration)
    p = parse(spec)
    actual = work(p, coefficients(p, port), probe)
    if slope:
        from dataclasses import replace

        from .work_stress import response

        actual += q(slope) * response(replace(p, target=probe.drive))
    delta = abs(float(actual) - value)
    require(
        delta < 1e-5 + 1e-6 * abs(float(actual)),
        f"Transient mismatch {value:g} vs {float(actual):g} pJ",
    )
    item = dict(
        exact_pj=str(actual),
        ngspice_pj=f"{value:.10f}",
        error_pj=f"{delta:.12g}",
        points=n,
        deck=sha256(deck).hexdigest(),
    )

    if record is not None:
        record(
            dict(
                result=item,
                exit=v.returncode,
                transient_sha256=sha256(signal).hexdigest(),
                size=len(signal),
            )
        )
    return item


def export(spec, certificate, port, directory, *, run=False, slope=0):
    check(spec, certificate)
    p = parse(spec)
    table = {}
    for index, probe in enumerate(
        (p.desired, *p.history, *from_rows(p, certificate["proof"]["batch"]))
    ):
        name = f"test-{index:02d}.cir"
        deck = netlist(spec, port, probe, slope=slope)
        write(Path(directory) / name, deck)
        item = dict(id=probe.key, path=name, deck=sha256(deck).hexdigest())
        if run:
            item.update(simulate(spec, port, probe, slope=slope))
        table[probe.key] = item
    result = dict(
        format="fork.work-spice/1",
        certificate=sha(certificate),
        port=sha(port),
        circuits=table,
        slope_ohm=str(q(slope)),
        scope="Offline validation only. Includes the full simulated design, which may exceed the experimental peak allowance.",
    )
    write(Path(directory) / "index.json", result)
    return result
