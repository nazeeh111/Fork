"""Executable continuous-time resonator witnesses for a checked trace.

All netlists are generated here from numeric values. Never pass external
netlist instructions to the simulator. ZOH edges are given short ramps in
the simulation, and slot means are independently integrated afterward.
"""

from __future__ import annotations

import math
import os
import subprocess
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

from .io import plain, require, sha, write
from .spice import command, number
from .trace import COORD, OHM, current, parse, response, unpack
from .trace_check import check


def modes(p, atoms):
    """Foster series of lossless parallel LC tanks, with optional DC capacitor."""
    unpack(p, atoms)
    dt = float(p.period) * 1e-9
    result = []
    if isinstance(atoms, dict) and "lag_ohm" in atoms:
        from .toeplitz import nodes

        pairs = nodes(unpack(p, atoms))
    elif isinstance(atoms, dict):
        # Gauss-Chebyshev quadrature integrates density * T_k exactly in
        # this degree range. Floats below are for the SPICE export only.
        from .io import q

        coef = [float(q(x)) for x in atoms["fir_ohm"]]
        pairs = []
        for j in range(p.slots):
            t = math.pi * (j + 0.5) / p.slots
            w = math.fsum(x * math.cos(i * t) for i, x in enumerate(coef)) / p.slots
            if w > 0:
                pairs.append((t, w))
    else:
        pairs = [(math.acos(key / COORD), mass / OHM) for key, mass in atoms]
    for t, mass in pairs:
        s = math.sin(t / 2) / (t / 2) if t else 1.0
        cap = dt * s * s / (2 * mass)
        item = dict(c_f=cap)
        if t:
            item["l_h"] = (dt / t) ** 2 / cap
        result.append(item)
    return result


def signed(v):
    return "0" if v == 0 else ("-" if v < 0 else "") + number(abs(v))


def deck(p, atoms, drive, *, steps=256):
    bank = modes(p, atoms)
    require(1 <= len(drive) <= p.slots and 32 <= steps <= 2048, "Invalid transient shape")
    dt = float(p.period) * 1e-9
    require(
        1e-12 <= dt <= 1 and all(abs(x) <= 100000 for x in drive), "Unsupported numerical scales"
    )
    rows = ["Fork. Lossless modal witness, simulated only.", "Iload 0 port PWL(0 0"]
    prev = 0.0
    for i, v in enumerate(drive):
        x = float(v) * 0.001
        if x != prev:
            rows.append(f"+ {signed((i + 1e-7) * dt)} {signed(x)}")
        rows.append(f"+ {signed((i + 1) * dt)} {signed(x)}")
        prev = x
    rows[-1] += ")"
    before = "port"
    if not bank:
        rows.append("Vshort port 0 0")
    for i, m in enumerate(bank):
        after = f"tap{i}" if i + 1 < len(bank) else "0"
        rows.append(f"C{i} {before} {after} {number(m['c_f'])} IC=0")
        if "l_h" in m:
            rows.append(f"L{i} {before} {after} {number(m['l_h'])} IC=0")
        before = after
    h = number(dt / steps)
    duration = number(len(drive) * dt)
    rows.extend(
        [
            ".options reltol=1e-9 abstol=1e-13 vntol=1e-11 method=trap trtol=1",
            ".control",
            "set noaskquit",
            "set numdgt=16",
            "set wr_singlescale",
            f"tran {h} {duration} 0 {h} uic",
            "wrdata average.dat v(port)",
            "quit",
            ".endc",
            ".end",
        ]
    )
    return ("\n".join(rows) + "\n").encode("ascii")


def means(data, dt, n):
    """Integrate the piecewise linear voltage at exact, common bin boundaries."""
    samples = [(0.0, 0.0)]
    for line in data.splitlines():
        t, v = map(float, line.split())
        require(math.isfinite(v) and math.isfinite(t) and t >= 0, "Invalid simulator sample")
        samples.append((t / dt, v * 1000))
    require(len(samples) > 10 * n and abs(samples[-1][0] - n) < 1e-7, "Incomplete transient")
    samples[-1] = (float(n), samples[-1][1])
    out = [0.0] * n
    for (a, x), (b, y) in pairwise(samples):
        require(0 <= a <= b <= n and b - a <= 0.1, "Missing waveform segment")
        if a == b:
            continue
        i = int(a)
        if b <= i + 1:
            out[i] += (b - a) * (x + y) / 2
        else:
            z = x + (y - x) * (i + 1 - a) / (b - a)
            out[i] += (i + 1 - a) * (x + z) / 2
            out[i + 1] += (b - i - 1) * (z + y) / 2
    return out, len(samples) - 1


def simulate(p, atoms, drive, *, steps=256):
    """Rebuild a deck and compare all slot means to the rational port response."""
    body = deck(p, atoms, drive, steps=steps)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "spinit").write_text("* isolated modal integration\n")
        (root / "sample.cir").write_bytes(body)
        run = subprocess.run(
            [*command(), "-n", "-b", "sample.cir"],
            cwd=root,
            capture_output=True,
            timeout=180,
            stdin=subprocess.DEVNULL,
            env=dict(os.environ, LC_ALL="C", SPICE_SCRIPTS=folder, SPICE_LIB_DIR=folder),
        )
        path = root / "average.dat"
        if run.returncode or not path.is_file() or path.stat().st_size > 96_000_000:
            raise RuntimeError((run.stdout + run.stderr)[-900:].decode(errors="replace"))
        data = path.read_bytes()
    observed, samples = means(data, float(p.period) * 1e-9, len(drive))
    expected = response(drive, unpack(p, atoms))
    delta = max(abs(x - float(y)) for x, y in zip(observed, expected, strict=True))
    require(
        delta < 0.0002 + max(map(abs, observed)) * 3e-6,
        f"Slot mean mismatch {delta:.6g} mV. Check transient precision.",
    )
    return plain(
        dict(
            exit=run.returncode,
            deck=sha256(body).hexdigest(),
            transient=sha256(data).hexdigest(),
            points=samples,
            ngspice_mv=observed,
            max_error_mv=delta,
        )
    )


def export(spec, certificate, directory, *, run=False):
    r = check(spec, certificate)
    p = parse(spec)
    proof = certificate["proof"]
    require("light" in proof, "No compatible modal witnesses")
    choices = {k: proof[k] for k in ("light", "heavy")}
    if proof["obstruction"] is not None:
        choices.update({k: proof["obstruction"][k] for k in ("passing", "failing")})
    drives = {"load": p.load}
    for i, h in enumerate(spec["history"]):
        drives[f"history-{i + 1}"] = current(h["current_ma"])
    for i, b in enumerate(r["plan"]["requests"]):
        drives[f"test-{i + 1}"] = current(b["current_ma"])
    events = {}
    directory = Path(directory)
    from .trace import impulse_drives

    for key, bank in choices.items():
        actual = impulse_drives(p, unpack(p, bank))
        these = dict(drives)
        for j, row in enumerate(spec["history"], 1):
            if row["id"] in actual:
                these[f"history-{j}"] = (actual[row["id"]], *current(row["current_ma"])[1:])
        for name, x in these.items():
            label = f"{key}-{name}.cir"
            body = deck(p, bank, x)
            write(directory / label, body)
            events[label] = simulate(p, bank, x) if run else dict(deck=sha256(body).hexdigest())
    record = plain(
        dict(
            format="fork.modal-spice/1",
            question=sha(spec),
            proof=sha(certificate),
            events=events,
            scope="Generated synthetic networks. Short simulated edges approximate held current. Includes design loads beyond the permitted test range.",
        )
    )
    write(directory / "index.json", record)
    return record
