"""Remove the topology, mode count, peak and Q caps. Keep only passivity.

At finitely many distinct positive frequencies, arbitrary complex values with
strictly positive real parts admit simultaneous interpolation by a series of
positive parallel RLC tanks. See research/interpolation.md for the construction.
"""

from __future__ import annotations

import math
from heapq import heappop, heappush
from itertools import count
from typing import NamedTuple

from .check import check
from .io import Q, encode, fields, items, q, require, write
from .model import build


class Tank(NamedTuple):
    center: Q
    g: Q
    a: Q
    b: Q
    weight: Q


def response(tank, f):
    u, g, a, b, w = tank
    h = a * f / u - b * u / f
    d = g * g + h * h
    return w * g / d, -w * h / d


def evaluate(tanks, frequencies):
    result = []
    for f in frequencies:
        rows = [response(t, f) for t in tanks]
        result.extend((sum(v[0] for v in rows), sum(v[1] for v in rows)))
    return tuple(result)


def solve(matrix, vector):
    """Fraction-free Bareiss elimination on the row-scaled augmented matrix."""
    table = []
    for row, z in zip(matrix, vector, strict=True):
        rhs = [*row, z]
        d = math.lcm(*(x.denominator for x in rhs))
        table.append([int(x * d) for x in rhs])
    prev = 1
    n = len(table)
    for i in range(n):
        k = next((r for r in range(i, n) if table[r][i]), None)
        if k is None:
            return None
        table[i], table[k] = table[k], table[i]
        p = table[i][i]
        for j in range(i + 1, n):
            factor = table[j][i]
            for h in range(i + 1, n + 1):
                val, rem = divmod(p * table[j][h] - factor * table[i][h], prev)
                if rem:
                    raise ArithmeticError("Nonintegral elimination")
                table[j][h] = val
        prev = p
    # Cramer's rule gives one common denominator. Keep the back substitution
    # integral rather than reducing every single product with an enormous gcd.
    determinant = table[-1][-2]
    numerators = [0] * n
    for i in reversed(range(n)):
        numerator = table[i][-1] * determinant - sum(
            table[i][j] * numerators[j] for j in range(i + 1, n)
        )
        numerators[i], rem = divmod(numerator, table[i][i])
        if rem:
            raise ArithmeticError("Nonintegral back substitution")
    return [Q(x, determinant) for x in numerators]


def candidate(matrix, vector):
    """Avoid large exact solves with clearly negative weights. Never certifies a fit."""
    try:
        a = [[*map(float, row), float(b)] for row, b in zip(matrix, vector, strict=True)]
        for i in range(len(a)):
            k = max(range(i, len(a)), key=lambda k: abs(a[k][i]))
            a[k], a[i] = a[i], a[k]
            row = [x / a[i][i] for x in a[i]]
            for j, r in enumerate(a):
                if i != j:
                    c = r[i]
                    a[j] = [x - c * y for x, y in zip(r, row, strict=True)]
            a[i] = row
        return not any(r[-1] < -1e-12 for r in a)
    except ArithmeticError:
        return True


def synthesize(frequencies, vector):
    frequencies = tuple(map(q, frequencies))
    vector = tuple(map(q, vector))
    n = len(frequencies)
    require(
        n
        and len(set(frequencies)) == n
        and all(f > 0 for f in frequencies)
        and len(vector) == 2 * n,
        "Use distinct positive frequencies and complex data",
    )
    require(all(v > 0 for v in vector[::2]), "Need strictly positive real parts")
    # Every desired vector is strictly inside the diagonal limiting cone.
    for k in range(28):
        sharp = Q(4**k)
        atoms = []
        for i, f in enumerate(frequencies):
            slope = 1 + math.ceil(abs(vector[2 * i + 1]) / vector[2 * i])
            g = Q(1, 1 + slope**2)
            atoms.extend(Tank(f, g, sharp - g * signed, sharp, Q(1)) for signed in (slope, -slope))
        columns = [evaluate((t,), frequencies) for t in atoms]
        matrix = list(zip(*columns, strict=True))
        if n > 4 and k < 27 and not candidate(matrix, vector):
            continue
        weights = solve(matrix, vector)
        if weights and min(weights) > 0:
            tanks = tuple(t._replace(weight=w) for t, w in zip(atoms, weights, strict=True))
            require(evaluate(tanks, frequencies) == tuple(vector), "Interpolation did not replay")
            return tanks
    raise ArithmeticError("Interpolation search limit. Unresolved, no circuit claim.")


def hexq(x):
    return f"{x.numerator:x}/{x.denominator:x}"


def unhexq(s):
    require(type(s) is str and 2 < len(s) <= 65536, "Expected a compact hexadecimal ratio")
    a, b = s.split("/")
    v = Q(int(a, 16), int(b, 16))
    require(hexq(v) == s, "Expected canonical hexadecimal ratio")
    return v


def encode_tanks(tanks):
    return [[hexq(v) for v in t] for t in tanks]


def decode_tanks(rows):
    tanks = []
    for row in items(rows, 100):
        values = list(map(unhexq, items(row, 5)))
        require(len(values) == 5 and min(values) > 0, "Nonpassive element")
        tanks.append(Tank(*values))
    return tuple(tanks)


def circuit(tanks):
    from .spice import number

    rows = []
    for k, t in enumerate(tanks, 1):
        a = "port" if k == 1 else f"p{k - 1}"
        b = "0" if k == len(tanks) else f"p{k}"
        omega = 2 * math.pi * float(t.center)
        r = float(t.weight) / 1000
        for mode, v in (
            ("R", r / float(t.g)),
            ("C", float(t.a) / (omega * r)),
            ("L", r / (omega * float(t.b))),
        ):
            rows.append(f"{mode}{k} {a} {b} {number(v)}")
    return rows


def constraints(m):
    bounds = [[Q(0) if i % 2 == 0 else None, None] for i in range(len(m.channels))]
    for i, v, e in m.evidence:
        a, b = bounds[i]
        bounds[i] = [v - e if a is None else max(a, v - e), v + e if b is None else min(b, v + e)]
    return bounds


def width(a, b):
    return None if b is None else b - a


def reduce_width(start, action, m):
    new = list(start)
    for i, e in action.errors:
        if m.claim[i]:
            new[i] = 2 * e if new[i] is None else min(new[i], 2 * e)
    return tuple(new)


def span(m, state):
    if any(x is None and w > 0 for x, w in zip(state, m.claim, strict=True)):
        return None
    return sum(w * (x or 0) for x, w in zip(state, m.claim, strict=True))


def optimum(m, intervals, *, limit=100000):
    """Dijkstra on the product of available coordinate precisions, with saturation."""
    start = tuple(width(*b) if w else Q(0) for w, b in zip(m.claim, intervals, strict=True))
    seq = count()
    best = {start: 0}
    todo = [(0, (), next(seq), start)]
    while todo:
        cost, keys, _, s = heappop(todo)
        if best[s] != cost:
            continue
        val = span(m, s)
        if val is not None and val <= m.resolution:
            return dict(
                status="available" if cost <= m.budget else "over_budget",
                minimum=cost,
                batch=list(keys),
                width=str(val),
            )
        if len(best) > limit:
            return dict(status="state_limit", minimum=None)
        for act in m.allowed:
            new = reduce_width(s, act, m)
            if new == s:
                continue
            price = cost + act.cost
            if price >= best.get(new, price + 1):
                continue
            best[new] = price
            heappush(todo, (price, (*keys, act.key), next(seq), new))
    return dict(status="indistinguishable", minimum="infinite")


def anchor_reports(m, intervals, center):
    """Choose nested posterior intervals of maximum attainable length around a crossing."""
    answers = {}
    for action in m.allowed:
        z = {}
        for i, e in action.errors:
            c = center[i]
            if m.claim[i] > 0:
                lo, hi = intervals[i]
                d = 2 * e if hi is None else min(hi - lo, 2 * e)
                start = max(lo, c - d / 2)
                if hi is not None:
                    start = min(start, hi - d)
                c = start + d / 2
            z[m.channels[i]] = str(c)
        answers[action.key] = z
    return answers


def project(m):
    """Tight projections on an unconstrained passive port, provided that the data box meets the interior."""
    b = constraints(m)
    if any(lo is not None and hi is not None and lo > hi for lo, hi in b):
        return {"status": "inconsistent", "reason": "Empty passive data box"}, {}
    if any(hi is not None and hi <= 0 for lo, hi in b[::2]):
        return {
            "status": "unresolved",
            "reason": "Boundary value with zero real part. Interior interpolation inapplicable.",
        }, {}
    lo = m.offset + sum(row[0] * w for w, row in zip(m.claim, b, strict=True) if w)
    open_ids = [i for i, w in enumerate(m.claim) if w and b[i][1] is None]
    hi = (
        None
        if open_ids
        else m.offset + sum(row[1] * w for w, row in zip(m.claim, b, strict=True) if w)
    )
    status = (
        "falsified"
        if lo > m.limit
        else "verified"
        if hi is not None and hi <= m.limit
        else "ambiguous"
        if lo < m.limit
        else "unresolved"
    )
    result = dict(
        status=status,
        infimum=str(lo),
        supremum="infinite" if hi is None else str(hi),
        unconstrained=[m.channels[i] for i in open_ids],
        budget_status="strict threshold crossing required for minimax cost",
    )
    # Avoid zero-resistance boundary points. Both traces have the identical measured
    # entries wherever those channels are completely unconstrained by the claim.
    slack = (m.limit - lo) / (2 * sum(m.claim)) if lo < m.limit else Q(1)
    low = []
    for i, (lower, h) in enumerate(b):
        if i % 2:
            low.append(Q(0) if lower is None else (lower + h) / 2)
        elif lower > 0:
            low.append(lower if m.claim[i] else ((lower + h) / 2 if h is not None else lower))
        else:
            low.append(slack if h is None else min(slack, h / 2))
    high = list(low)
    if open_ids:
        i = open_ids[0]
        high[i] += (abs(m.limit - m.value(low)) + max(Q(1), abs(m.limit))) / m.claim[i]
    else:
        for i, w in enumerate(m.claim):
            if w:
                high[i] = b[i][1]
    targets = {"low": tuple(low), "high": tuple(high)}
    if status == "ambiguous":
        a, c = m.value(low), m.value(high)
        require(a < m.limit < c, "No strictly interior crossing")
        z = tuple(x + (y - x) * (m.limit - a) / (c - a) for x, y in zip(low, high, strict=True))
        result.pop("budget_status")
        result["minimax"] = optimum(m, b)
        result["worst_case_reports"] = anchor_reports(m, b, z)
    return result, targets


def inputs(receipt):
    check(receipt)
    d = receipt["inputs"]
    plant = d["design"]["plant"]
    require(
        plant["kind"] == "impedance" and d["claim"]["kind"] == "loss",
        "Requires an impedance RMS loss claim",
    )
    return build(**d), tuple(q(f) for _, f in sorted(plant["tones_hz"].items()))


def challenge(receipt, *, materialize=True):
    m, hz = inputs(receipt)
    result, targets = project(m)
    doc = dict(
        format="fork.open-port/1",
        parent=receipt["certificate_sha256"],
        result=result,
        relaxation="Drop all mode, peak, topology and Q caps. Keep passivity, stationarity, finite sampled impedances, error boxes and the signed load.",
        scope="A stress test of missing assumptions. Very sharp passive modes may be implausible on the submitted hardware.",
        circuits={},
    )
    require(type(materialize) is bool, "Expected true or false for materialize")
    if materialize and len(hz) <= 18:
        for name, v in targets.items():
            t = synthesize(hz, v)
            doc["circuits"][name] = dict(
                value=str(m.value(v)),
                tanks_hex=encode_tanks(t),
                max_q=display_quality(t),
                sections=len(t),
            )
    return doc


def display_quality(tanks):
    return format(max(math.sqrt(float(t.a * t.b)) / float(t.g) for t in tanks), ".7g")


def verify_challenge(receipt, artifact):
    """Check the arbitrary passive stress test without a solver or matrix inversion."""
    m, hz = inputs(receipt)
    expected = challenge(receipt, materialize=False)
    fields(artifact, expected.keys())
    require(
        encode(dict(artifact, circuits={})) == encode(expected), "Different port claim or price"
    )
    targets = project(m)[1]
    require(
        type(artifact["circuits"]) is dict
        and (not artifact["circuits"] or artifact["circuits"].keys() == targets.keys()),
        "Mismatched synthesized networks",
    )
    for name, doc in artifact["circuits"].items():
        fields(doc, ("tanks_hex", "value", "max_q", "sections"))
        t = decode_tanks(doc["tanks_hex"])
        y = evaluate(t, hz)
        require(
            y == targets[name] and str(m.value(y)) == doc["value"], "Passive interpolation changed"
        )
        require(
            len(t) == doc["sections"] and doc["max_q"] == display_quality(t),
            "Wrong tank count or quality",
        )
    return artifact["result"]


def export(receipt, artifact, directory, simulate=False):
    from pathlib import Path

    from .spice import deck, measure

    verify_challenge(receipt, artifact)
    m, hz = inputs(receipt)
    require(artifact["circuits"], "No materialized networks in this case")
    summary = {}
    for name, doc in artifact["circuits"].items():
        t = decode_tanks(doc["tanks_hex"])
        elements = circuit(t)
        write(Path(directory) / (name + ".cir"), deck(elements, hz).encode())
        if simulate:
            simulated = measure(elements, hz)
            error = max(abs(float(u) - v) for u, v in zip(evaluate(t, hz), simulated, strict=True))
            require(error < 1e-4, "SPICE precision insufficient for a sharp resonance")
            summary[name] = {
                "max_error_mohm": error,
                "mW": float(m.value(tuple(map(q, simulated)))),
            }
    if simulate:
        write(Path(directory) / "ngspice.json", summary)
    return summary
