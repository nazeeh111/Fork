"""Two added synthetic networks. The planner receives only the impulse."""

from __future__ import annotations

import argparse
import os
import subprocess
from datetime import UTC, datetime
from decimal import Decimal, localcontext
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from fork.io import plain, q, read, require, sha, write
from fork.spice import command
from fork.trace_spice import means
from tools.cases import ROOT

from .current_ports import PILOT, TAU, N, deck, kernel, version
from .current_study import questions

HERE = ROOT / "results/reset"
PLAN = "86d2b3cad4d4c77cf0fb13f2fe5cf50ddd72e7c2d5903c39a19f0a89669bde53"
MENU = "378998a9f22988352083f8a0027816ba1f23099d65096070b25b67cef85d4785"
NETS = {
    "E": """Rseries branch n0 0.05
C0 n0 0 0.0038 IC=0
R0 n0 0 0.86
Rlink n0 n1 0.75
C1 n1 0 0.002 IC=0
R1 n1 0 1.3
""",
    "F": """Rseries branch n0 0.275
C0 n0 0 0.001 IC=0
R0 n0 0 1.1
Llink n0 nt 0.0001 IC=0
Rlink nt n1 0.14
C1 n1 0 0.00032 IC=0
R1 n1 0 0.62
""",
}


def protocol():
    menu = read(ROOT / "research/meters.json")
    require(
        sha(read(ROOT / "research/reset-transfer-plan.json")) == PLAN and sha(menu) == MENU,
        "Different comparison design",
    )
    return menu


def system(rail):
    """v0, v1 (E) or v0, iL, v1 (F), then held current and mean integrator."""
    dt = Decimal("0.0002")
    require(rail in NETS, "Unknown new rail")
    if rail == "E":
        c0, c1, g, r0, r1 = map(Decimal, ("0.0038", "0.002", "0.75", "0.86", "1.3"))
        direct = Decimal("0.05")
        mat = [
            [-dt * (1 / r0 + 1 / g) / c0, dt / g / c0, dt / c0, 0],
            [dt / g / c1, -dt * (1 / r1 + 1 / g) / c1, 0, 0],
        ]
    else:
        c0, c1, l_h, r0, r1, r = map(Decimal, ("0.001", "0.00032", "0.0001", "1.1", "0.62", "0.14"))
        direct = Decimal("0.275")
        mat = [
            [-dt / r0 / c0, -dt / c0, 0, dt / c0, 0],
            [dt / l_h, -dt * r / l_h, -dt / l_h, 0, 0],
            [0, dt / c1, -dt / r1 / c1, 0, 0],
        ]
    m = len(mat) + 2
    return [*mat, [0] * m, [1, *([0] * (m - 3)), direct, 0]]


@lru_cache(maxsize=6)
def analytic(rail):
    if rail not in NETS:
        return tuple(kernel(rail))
    with localcontext() as ctx:
        ctx.prec = 60
        mat = system(rail)
        x = [Decimal(0)] * len(mat)
        values = []
        for j in range(N):
            x[-2], x[-1] = Decimal(int(j == 0)), Decimal(0)
            term = x[:]
            for k in range(1, 100):
                term = [sum(a * b for a, b in zip(row, term, strict=True)) / k for row in mat]
                x = [a + b for a, b in zip(x, term, strict=True)]
            require(max(map(abs, term)) < Decimal("1e-58"), "Taylor terms did not settle")
            values.append(float(x[-1]))
        return tuple(values)


def check_exponential():
    import numpy as np
    from scipy.linalg import expm

    for rail in NETS:
        a = expm(np.asarray(system(rail), float))
        x = np.zeros(len(a))
        for j, expected in enumerate(analytic(rail)):
            x[-2:] = [int(j == 0), 0]
            x = a @ x
            require(abs(x[-1] - expected) < 1e-12, "Two state integrations disagree")


def evolution(rail, load, excess=0):
    x = [float(q(v)) for v in load]
    h = analytic(rail)
    return [
        sum(h[t - j] * x[j] for j in range(t + 1)) + excess * max(0, x[t] - 10)
        for t in range(len(x))
    ]


def net(rail, load):
    header, other = deck("A", load).decode().split("Rseries ", 1)
    return (header + NETS[rail] + ".options " + other.split(".options ", 1)[1]).encode("ascii")


def jobs(mode):
    if mode == "pilots":
        for k in NETS:
            yield k, k, PILOT
    else:
        require(mode == "designs", "Unknown simulation group")
        for key, _, spec in questions():
            if key.startswith("A-"):
                for k in NETS:
                    yield k + key[1:], k, spec["load_ma"]


def readback(data, code, n):
    values, count = means(data, TAU, n)
    return plain(
        dict(
            deck=sha256(code).hexdigest(),
            time_series=sha256(data).hexdigest(),
            points=count,
            mean_mv=values,
            exit=0,
        )
    )


def record(mode, dest, orders=None):
    protocol()
    require(not dest.exists() and not dest.is_symlink(), "Use a fresh receipt")
    issued = None
    if mode == "designs":
        require(orders is not None, "Need an issued table")
        issued = sha(read(orders))
        require(
            issued == "7c09e5433c4ea6f13d0b0dc547f65c184ce858062087333d7bb1e4950c6b5957",
            "Freeze the complete registered decisions before simulation",
        )
    else:
        require(mode == "pilots" and orders is None, "Pilot acquisition precedes orders")
    folder = dest.parent / (dest.name + "-waves")
    folder.mkdir(parents=True, exist_ok=False)
    program = version()
    start = datetime.now(UTC).isoformat()
    write(
        folder / "start.json",
        dict(mode=mode, orders=issued, program=program, start=start, plan=PLAN),
    )
    records = {}
    for key, rail, load in jobs(mode):
        code = net(rail, load)
        with TemporaryDirectory() as d:
            f = Path(d)
            (f / "spinit").write_bytes(b"* isolated reset trial\n")
            (f / "test.cir").write_bytes(code)
            process = subprocess.run(
                [*command(), "-n", "-b", "test.cir"],
                cwd=d,
                timeout=150,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                env=dict(os.environ, LC_ALL="C", SPICE_SCRIPTS=d, SPICE_LIB_DIR=d),
            )
            raw = f / "mean.dat"
            if process.returncode or not raw.is_file() or raw.stat().st_size > 32000000:
                raise RuntimeError(
                    (process.stdout + process.stderr)[-800:].decode(errors="replace")
                )
            data = raw.read_bytes()
        path = write(folder / (key + ".dat"), data)
        records[key] = readback(path.read_bytes(), code, len(load))
        print(key, len(data), flush=True)
    require(program == version(), "Changed simulator")
    require(orders is None or issued == sha(read(orders)), "Orders changed during the run")
    write(
        dest,
        dict(
            format="fork.new-rails/1",
            mode=mode,
            plan=PLAN,
            orders=issued,
            program=program,
            start=start,
            end=datetime.now(UTC).isoformat(),
            records=records,
            fresh=len(records),
            reused=0,
            scope="Transient simulation of two synthetic networks. No physical recordings.",
        ),
    )
    return verify(mode, dest, issued, fresh=True)


def verify(mode, path, orders=None, *, fresh=False):
    out = read(path)
    start, end = (datetime.fromisoformat(out[v]) for v in ("start", "end"))
    expected = list(jobs(mode))
    require(
        out["format"] == "fork.new-rails/1"
        and out["mode"] == mode
        and out["plan"] == PLAN
        and out["orders"] == orders
        and out["reused"] == 0
        and out["program"].startswith("ngspice-")
        and out["fresh"] == len(expected)
        and start.tzinfo
        and end.tzinfo
        and start <= end
        and set(out["records"]) == {k for k, _, _ in expected},
        "Network run is incomplete",
    )
    if fresh:
        marker = read(path.parent / (path.name + "-waves") / "start.json")
        require(
            marker == {k: out[k] for k in ("mode", "orders", "program", "start", "plan")},
            "Waveforms were not bound to this initial decision registry",
        )
    worst = 0
    for name, rail, x in expected:
        z = out["records"][name]
        code = net(rail, x)
        if fresh:
            data = (path.parent / (path.name + "-waves") / (name + ".dat")).read_bytes()
            require(readback(data, code, len(x)) == z, "Changed waveform")
        require(
            z["deck"] == sha256(code).hexdigest()
            and z["exit"] == 0
            and z["points"] >= 100 * len(x),
            "Different circuit or insufficient trace",
        )
        delta = max(
            abs(float(a) - b) for a, b in zip(z["mean_mv"], evolution(rail, x), strict=True)
        )
        require(delta < 0.0003, "Analytic and SPICE voltage means diverge")
        worst = max(delta, worst)
    print(mode, len(expected), "maximum mV discrepancy", worst, "digest", sha(out), flush=True)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("pilots", "designs"))
    parser.add_argument("--orders", type=Path)
    parser.add_argument("--record", type=Path, required=True)
    options = parser.parse_args()
    record(options.mode, options.record, options.orders)
