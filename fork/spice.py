"""Export passive counterexamples. Never execute a submitted string as a SPICE deck."""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .check import check
from .io import Q, q, require, write
from .model import build


def command():
    if program := shutil.which("ngspice"):
        return [program]
    if stack := shutil.which("stack+"):
        return [stack, "native", "ngspice"]
    raise OSError("Install ngspice to replay the generated circuit independently")


def number(x):
    require(
        1e-24 <= x <= 1e24 and math.isfinite(x),
        "SPICE export requires representable component values",
    )
    return f"{x:.16e}"


def network(model, atoms):
    model.predictions(atoms)
    groups = {g.name: g for g in model.groups}
    lines = []
    for k, (name, t, w) in enumerate(atoms, 1):
        g = groups[name]
        require(
            g.mode != "generic", "Implicit rational models have no default physical realization"
        )
        left = "port" if k == 1 else f"p{k - 1}"
        right = "0" if k == len(atoms) else f"p{k}"
        r = float(q(w)) / 1000
        angular = 2 * math.pi * float(q(t))

        def add(c, value, k=k, left=left, right=right):
            lines.append(f"{c}{k} {left} {right} {number(value)}")

        if g.mode in ("R", "RC", "RL", "RLC"):
            add("R", r)
        if g.mode == "RC":
            add("C", 1 / (angular * r))
        if g.mode == "RL":
            add("L", r / angular)
        if g.mode == "L":
            add("L", r / (2 * math.pi * 1000))
        if g.mode == "C":
            add("C", 1 / (2 * math.pi * r))
        if g.mode == "RLC":
            add("C", float(g.quality) / (angular * r))
            add("L", r / (angular * float(g.quality)))
    if not lines:
        lines.append("Vshort port 0 0")
    return lines


def deck(branches, hz):
    require(len(hz) > 0, "No frequencies")
    run = []
    for f in hz:
        x = number(float(q(f)))
        run += [f"ac lin 1 {x} {x}", "wrdata measurements.tsv v(port)", "set appendwrite"]
    return "\n".join(
        [
            "Fork one-port counterexample. Synthetic network. One amp is AC normalization only.",
            "Itest 0 port dc 0 ac 1",
            *branches,
            ".control",
            "set noaskquit",
            "set numdgt=16",
            *run,
            "quit",
            ".endc",
            ".end",
            "",
        ]
    )


def validate_elements(branches):
    require(
        isinstance(branches, list) and 0 < len(branches) <= 4096, "Expected generated circuit rows"
    )
    import re

    require(
        all(
            re.fullmatch(
                r"[RCL][0-9]+ (?:port|p[0-9]+) (?:0|p[0-9]+) [0-9.]+e[+-][0-9]+|Vshort port 0 0", r
            )
            for r in branches
        ),
        "Only numeric passive elements",
    )
    require(len({r.split()[0] for r in branches}) == len(branches), "Duplicate simulator element")
    for row in branches:
        if row != "Vshort port 0 0":
            number(float(row.split()[-1]))
            require(row.split()[1] != row.split()[2], "Collapsed circuit element")


def measure(branches, hz):
    """Run generated elements in a clean local directory. No submitted model text."""
    validate_elements(branches)
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        (root / "circuit.cir").write_text(deck(branches, hz))
        # Only built-in passive primitives are needed. Do not load user or site plugins.
        (root / "spinit").write_text("* Fork passive replay\n")
        env = dict(os.environ, SPICE_SCRIPTS=str(root), SPICE_LIB_DIR=str(root))
        run = subprocess.run(
            [*command(), "-n", "-b", "circuit.cir"],
            cwd=root,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=240,
        )
        out = root / "measurements.tsv"
        if run.returncode or not out.is_file():
            raise RuntimeError("ngspice failed: " + (run.stdout + run.stderr)[-900:])
        rows = [list(map(float, r.split())) for r in out.read_text().splitlines() if r.strip()]
        result = []
        for row, f in zip(rows, hz, strict=True):
            freq, re_part, im = row
            require(
                math.isclose(freq, float(q(f)), rel_tol=1e-9), "Unexpected frequency from ngspice"
            )
            require(math.isfinite(re_part) and math.isfinite(im), "Nonfinite response")
            result.extend([re_part * 1000, im * 1000])
        return result


def export(receipt, directory, *, simulate=False):
    verified = check(receipt)
    m = build(**receipt["inputs"])
    plant = receipt["inputs"]["design"]["plant"]
    require(plant["kind"] == "impedance", "Use a physical one-port adapter for SPICE")
    hz = [q(f) for k, f in sorted(plant["tones_hz"].items())]
    result = {
        "format": "fork.ngspice/1",
        "certificate": receipt["certificate_sha256"],
        "quantity": "impedance_mohm",
        "frequencies_hz": [str(v) for v in hz],
        "networks": {},
        "source": "Simulation of admissible witnesses, not measurements of the physical unit.",
    }
    for name, record in verified["witnesses"].items():
        atoms = record["network"]
        response = m.validate(atoms)
        branches = network(m, atoms)
        path = Path(directory) / f"{name}.cir"
        write(path, deck(branches, hz).encode())
        info = {"file": path.name, "elements": len(branches)}
        if simulate:
            actual = measure(branches, hz)
            differences = [abs(x - float(y)) for x, y in zip(actual, response, strict=True)]
            require(
                all(
                    d <= 2e-6 * max(1.0, abs(float(y)))
                    for d, y in zip(differences, response, strict=True)
                ),
                "Circuit replay disagrees with model",
            )
            info.update(
                max_abs_error_mohm=max(differences),
                response=actual,
                value=float(m.value(tuple(Q(str(v)) for v in actual))),
                unit=m.unit,
            )
        result["networks"][name] = info
    require(bool(result["networks"]), "No feasible circuit to export")
    write(Path(directory) / "replay.json", result)
    return result
