"""Compile bounded, otherwise arbitrary series electronics into the conic engine.

All admissible sampled residuals in this *closed* box are realizable using
ideal lossless stages and one resistance. See research/foster.md.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from .check import check
from .io import plain, q, require, write
from .model import build
from .stress import data, join


def compile_series(receipt, radius):
    """Convert an evidence condition to the literal linear quotient and add a passive port."""
    m, _ = data(receipt)
    eps = q(radius)
    require(eps > 0, "Use a strictly positive component allowance")
    stages = max(m.stages) + 1
    require(len(m.groups) + len(m.channels) <= 32, "At most 32 blocks including two per frequency")
    blocks = []
    names = {g.name for g in m.groups}
    for g in m.groups:
        blocks.append(
            dict(
                id=g.name,
                stage=g.stage,
                cap=g.cap,
                span=[g.lo, g.hi],
                response={
                    k: [list(n), list(d)]
                    for k, (n, d) in zip(m.channels, g.kernels, strict=True)
                    if n != (0,)
                },
            )
        )
    for i, key in enumerate(m.channels):
        name = f"Residual.{i}"
        require(name not in names, "Reserved residual block name")
        blocks.append(
            dict(
                id=name,
                stage=stages,
                cap=str(eps),
                span=[0, 1 if i % 2 else 0],
                response={key: [[-1, 2] if i % 2 else [1], [1]]},
            )
        )
    out = deepcopy(receipt["inputs"])
    d = out["design"]
    d["plant"] = dict(kind="rational", channels=list(m.channels), blocks=blocks)
    d["assumptions"] = [
        *d["assumptions"],
        f"Expand the listed source by one passive series port of unrestricted order. At each listed frequency every added real and imaginary component has magnitude at most {eps} mOhm. Ideal LC allowed. No guarantee between tones.",
        f"Compiled from fork.certificate/1 {receipt['certificate_sha256']}. Original caps apply only to the original blocks.",
    ]
    out["claim"] = dict(
        format="fork.claim/1",
        kind="linear",
        weights={k: v for k, v in zip(m.channels, m.claim, strict=True) if v},
        offset=m.offset,
        unit=m.unit,
        limit=m.limit,
        resolution=m.resolution,
    )
    obj = plain(out)
    build(**obj)
    return obj


def expand(receipt, radius, **opts):
    from .engine import verify

    inputs = compile_series(receipt, radius)
    child = verify(**inputs, **opts)
    check(child, **inputs)
    return child


def replay(receipt, radius, child):
    return check(child, **compile_series(receipt, radius))


def export(receipt, radius, child, directory, simulate=False):
    from .foster import build as foster
    from .foster import components
    from .spice import deck, measure, network

    result = replay(receipt, radius, child)
    m, hz = data(receipt)
    big = build(**child["inputs"])
    order = sorted(range(len(hz)), key=lambda k: hz[k])
    root = Path(directory)
    original = {g.name for g in m.groups}
    report = {}
    for name, state in result["witnesses"].items():
        modes = state["network"]
        base = [x for x in modes if x[0] in original]
        residual = [x for x in modes if x[0] not in original]
        h = big.predictions(residual)
        y = m.predictions(base)
        total = big.validate(modes)
        require(tuple(x + d for x, d in zip(y, h, strict=True)) == total, "Projection changed")
        parts = network(m, base)
        if any(h):
            obj = foster([hz[j] for j in order], [h[k] for j in order for k in (2 * j, 2 * j + 1)])
            write(root / (name + "-residual.json"), obj)
            parts = join(parts, components(obj))
        write(root / (name + ".cir"), deck(parts, hz).encode())
        if simulate:
            values = measure(parts, hz)
            delta = max(abs(float(x) - v) for x, v in zip(total, values, strict=True))
            require(delta < 1e-4, "Simulator cannot resolve expanded circuit")
            report[name] = dict(
                simulated_claim=float(big.value(tuple(map(q, values)))),
                unit=big.unit,
                max_error_mohm=delta,
            )
    require(result["witnesses"], "No compatible world to export")
    if simulate:
        write(root / "ngspice.json", report)
    return report
