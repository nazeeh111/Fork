"""Generate isolated passive RC transient decks from stream obstructions."""

from __future__ import annotations

import math
import os
import subprocess
import tempfile
from bisect import bisect_left
from itertools import pairwise
from pathlib import Path

from .io import q, require, sha, write
from .spice import command, number, validate_elements
from .stream import check_stream


def elements(network, dt):
    pieces = []
    for k, (x, w) in enumerate(network, 1):
        x, w = map(q, (x, w))
        require(0 <= x <= 1 and w > 0, "Invalid relaxation")
        r = float(w) / 1000
        u = "port" if k == 1 else f"p{k - 1}"
        v = "0" if k == len(network) else f"p{k}"
        if x < 1:
            r /= float(1 - x)
            pieces.append(f"R{k} {u} {v} {number(r)}")
        if x > 0:
            c = dt / r if x == 1 else -dt / math.log(float(x)) / r
            pieces.append(f"C{k} {u} {v} {number(c)}")
    if not pieces:
        pieces.append("Vshort port 0 0")
    validate_elements(pieces)
    return pieces


def netlist(parts, seconds):
    validate_elements(parts)
    require(0.001 <= seconds <= 1e4, "Unsupported time range")
    length = number(seconds)
    edge = number(seconds * 1e-9)
    return "\n".join(
        [
            "Fork normalized RC voltage drop. Simulation only. One ampere step.",
            f"Istep 0 port PULSE(0 1 0 {edge} {edge} {number(2 * seconds)} {number(4 * seconds)})",
            *parts,
            ".options reltol=1e-8 abstol=1e-12 vntol=1e-11",
            ".control",
            "set noaskquit",
            "set numdgt=16",
            f"tran {number(seconds / 10000)} {length} 0 {number(seconds / 10000)} uic",
            "wrdata response.tsv v(port)",
            "quit",
            ".endc",
            ".end",
            "",
        ]
    )


def run(parts, seconds):
    deck = netlist(parts, seconds)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "step.cir").write_text(deck)
        (p / "spinit").write_text("* isolated Fork test\n")
        out = subprocess.run(
            [*command(), "-n", "-b", "step.cir"],
            env=dict(os.environ, SPICE_SCRIPTS=tmp, SPICE_LIB_DIR=tmp),
            cwd=p,
            timeout=240,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
        )
        if out.returncode or not (p / "response.tsv").is_file():
            raise RuntimeError("ngspice transient failed " + (out.stdout + out.stderr)[-600:])
        points = [
            tuple(map(float, x.split()))
            for x in (p / "response.tsv").read_text().splitlines()
            if x.strip()
        ]
        t, v = zip(*points, strict=True)
        require(
            all(math.isfinite(k) for k in (*t, *v))
            and all(a < b for a, b in pairwise(t))
            and t[0] < seconds * 1e-5
            and math.isclose(t[-1], seconds, abs_tol=1e-10),
            "Bad simulator clock or values",
        )

        def interpolate(x):
            i = min(bisect_left(t, x), len(t) - 1)
            require(i > 0, "Unobserved time")
            alpha = (x - t[i - 1]) / (t[i] - t[i - 1])
            return 1000 * (v[i - 1] + (v[i] - v[i - 1]) * alpha)

        return interpolate


def exact(net, steps):
    """Independent real-valued evaluation for a numerical comparison only."""

    def val(x):
        if x == 1:
            return steps
        if x == 0:
            return 1
        return -math.expm1(math.log(float(x)) * steps) / float(1 - x)

    return sum(float(q(w)) * val(q(x)) for x, w in net)


def export(spec, doc, folder, simulate=False):
    result = check_stream(spec, doc)
    lower = doc["proof"]["lower"]
    require(lower is not None, "No paired obstruction")
    seconds = spec["period_ms"] * spec["horizon"] / 1000
    dt = spec["period_ms"] / 1000 / lower["scale"]
    times = set(i * dt for i in range(lower["scale"], spec["horizon"] * lower["scale"] + 1))
    if result["filter"]:
        times.update(float(q(a["time_ms"])) / 1000 for a in result["filter"]["samples"])
    times = sorted(times)
    summary = dict(
        format="fork.stream-simulation/1",
        artifact=sha(doc),
        times_s=times,
        source="ngspice replay of normalized step circuits. No physical acquisition. Endpoint discrepancy is external to these networks.",
        worlds={},
    )
    for k in ("passing", "failing"):
        branches = elements(lower[k], dt)
        write(Path(folder) / (k + ".cir"), netlist(branches, seconds).encode())
        if simulate:
            val = run(branches, seconds)
            data = [val(t) for t in times]
            errors = [abs(x - exact(lower[k], t / dt)) for t, x in zip(times, data, strict=True)]
            require(max(errors) < 0.002, "SPICE disagrees with the step network")
            summary["worlds"][k] = dict(
                drop_mv=[round(v, 8) for v in data],
                max_error_mv=max(errors),
                nominal_end_mv=float(q(spec["rest_mv"])) - data[-1],
            )
    if simulate:
        a, b = (summary["worlds"][k]["drop_mv"] for k in ("passing", "failing"))
        summary["observed_peak_difference_mv"] = max(
            abs(u - v) for t, u, v in zip(times, a, b, strict=True) if t <= dt * lower["through"]
        )
        write(Path(folder) / "ngspice.json", summary)
    return summary
