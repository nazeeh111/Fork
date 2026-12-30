"""Small independent AC check on element lines. No Fork kernels or simulator imports."""

from __future__ import annotations

import math


def solve(a, b):
    n = len(a)
    for j in range(n):
        p = max(range(j, n), key=lambda k: abs(a[k][j]))
        if abs(a[p][j]) < 1e-25:
            raise ValueError("Disconnected port")
        a[j], a[p] = a[p], a[j]
        b[j], b[p] = b[p], b[j]
        for k in range(j + 1, n):
            f = a[k][j] / a[j][j]
            b[k] -= f * b[j]
            for i in range(j + 1, n):
                a[k][i] -= f * a[j][i]
    x = [0j] * n
    for j in reversed(range(n)):
        x[j] = (b[j] - sum(a[j][k] * x[k] for k in range(j + 1, n))) / a[j][j]
    return x


def port(lines, hertz, *, node="port", reference="0"):
    """Grounded nodal admittance method. One ampere AC normalization."""
    components = [s.split() for s in lines]
    nodes = sorted({s for _, a, b, _ in components for s in [a, b]} - {"0"})
    idx = {s: i for i, s in enumerate(nodes)}
    n = len(nodes)
    y = [[0j] * n for _ in nodes]
    currents = [0j] * n
    currents[idx["port"]] = 1
    omega = 2j * math.pi * float(hertz)
    for key, a, b, value in components:
        v = float(value)
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Nonpositive component")
        g = {"R": 1 / v, "C": omega * v, "L": 1 / (omega * v)}[key[0]]
        if a != "0":
            y[idx[a]][idx[a]] += g
        if b != "0":
            y[idx[b]][idx[b]] += g
        if "0" not in (a, b):
            y[idx[a]][idx[b]] -= g
            y[idx[b]][idx[a]] -= g
    x = solve(y, currents)
    return (x[idx[node]] - (x[idx[reference]] if reference != "0" else 0)) * 1000
