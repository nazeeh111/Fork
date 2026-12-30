"""Finite-frequency realization with one resistor and two lossless ladders.

The symbolic ideal realization uses only quadratic radicals. Its portable
rational approximation is checked by evaluating the actual circuit exactly.
See research/foster.md for the interlacing and passivity proofs.
"""

from __future__ import annotations

from itertools import pairwise
from math import isqrt, prod, tau
from pathlib import Path

from .check import display
from .io import Q, encode, plain, q, require, write
from .stress import data

FORMAT = "fork.foster/1"
DIGITS = 40


def enclose(x):
    a = 10**DIGITS
    return Q((x * a).__floor__(), a), Q((x * a).__ceil__(), a)


def root(x):
    a = 10**DIGITS
    n = isqrt(int(x * a * a))
    return Q(n, a), Q(n + int(n * n < x * a * a), a)


def summed(terms):
    low = hi = Q(0)
    for c, (a, b) in terms:
        if c < 0:
            a, b = b, a
        low += enclose(c * a)[0]
        hi += enclose(c * b)[1]
    return low, hi


def factors(freq):
    """R(u) = prod(u-s_i)/prod(u-p_i). Output -Res R at p_i and 1/R' at s_i."""
    x = tuple(f * f for f in freq)
    p = (Q(0), *(f * g for f, g in pairwise(freq)))
    require(
        all(a < b for a, b in zip(p, x, strict=True))
        and all(a < b for a, b in zip(x, p[1:], strict=False)),
        "Poles must interlace",
    )
    poles = tuple(-prod(t - v for v in x) / prod(t - v for v in p if t != v) for t in p)
    samples = tuple(prod(t - v for v in p) / prod(t - v for v in x if t != v) for t in x)
    require(min(*poles, *samples) > 0, "Invalid partial fraction signs")
    return x, p, poles, samples


def synth(freq, interval, coeff, extra):
    x, p, poles, samples = coeff
    # H(u)=R(u) (D + sum_j X_j / (f_j R'(s_j) (u-s_j))).
    # D is free. Change D without changing any of the sampled reactances.
    delta = tuple(
        summed(
            (c / (f * (t - v)), h) for f, v, c, h in zip(freq, x, samples, interval, strict=True)
        )
        for t in p
    )
    guard = max(Q(1, 10**12), max(max(abs(lo), abs(hi)) for lo, hi in delta) / 100)
    d = enclose(max(Q(0), max(-lo for lo, hi in delta)) + guard + extra)[1]
    branches = []
    lower = []
    for t, c, (lo, hi) in zip(p, poles, delta, strict=True):
        a = enclose(c * (d + lo))[0]
        b = enclose(c * (d + hi))[1]
        require(0 < a <= b, "Insufficient rational precision for positive residue")
        branches.append((t, (a + b) / 2))
        lower.append((a, b))
    return dict(slope=d, sections=branches, coefficient_enclosures=lower)


def reactance(ladder, f):
    return f * (q(ladder["slope"]) + sum(q(b) / (q(p) - f * f) for p, b in ladder["sections"]))


def response(doc, f):
    # R in parallel with jX followed by series jY.
    x = reactance(doc["parallel"], f)
    y = reactance(doc["series"], f)
    r = q(doc["resistor_mohm"])
    return r * x * x / (r * r + x * x), y + r * r * x / (r * r + x * x)


def build(freq, target, *, extra=0):
    hz = tuple(map(q, freq))
    z = tuple(map(q, target))
    plus = q(extra)
    require(
        1 <= len(hz) <= 100
        and len(z) == 2 * len(hz)
        and min(hz) > 0
        and all(a < b for a, b in pairwise(hz)),
        "Use increasing frequencies",
    )
    require(plus >= 0 and min(z[::2]) >= 0, "Passive data and nonnegative extra slope needed")
    coeff = factors(hz)
    r = max(Q(1), 2 * max(z[::2]))
    left = []
    right = []
    for a, b in zip(z[::2], z[1::2], strict=True):
        lo, hi = root(a * (r - a))
        left.append((r * lo / (r - a), r * hi / (r - a)))
        right.append((b - hi, b - lo))
    # All nodes are rational apart from the ideal roots inside the explicit
    # interval enclosures. The midpoint realization is rational in f units.
    net = dict(
        resistor_mohm=r, parallel=synth(hz, left, coeff, Q(0)), series=synth(hz, right, coeff, plus)
    )
    delta = max(
        abs(x - y)
        for f, a, b in zip(hz, z[::2], z[1::2], strict=True)
        for x, y in zip(response(net, f), (a, b), strict=True)
    )
    require(delta <= Q(1, 10**12), "Conditioning limit. No finite precision claim.")
    return plain(
        dict(
            format=FORMAT,
            frequencies_hz=hz,
            samples_mohm=z,
            extra_series_slope=plus,
            precision_digits=DIGITS,
            coils=2 * len(hz),
            capacitors=2 * len(hz),
            resistors=1,
            rational_component_error_mohm=display(delta, up=True, digits=18),
            scope="Ideal LC sections and one resistor. Exact symbolic interpolation. The finite rational approximation and SPICE netlist are separate replays. Element sizes and Q are unconstrained.",
            **net,
        )
    )


def check_foster(doc, *, freq=None, target=None):
    choice = doc["frequencies_hz"] if freq is None else freq
    values = doc["samples_mohm"] if target is None else target
    expected = build(choice, values, extra=doc["extra_series_slope"])
    require(encode(doc) == encode(expected), "Different lossless network or readings")
    return expected


def components(doc):
    from .spice import number

    lines = []
    index = 0

    def add(kind, a, b, value):
        lines.append(f"{kind}{len(lines) + 1} {a} {b} {number(value)}")

    def name(i):
        return "port" if i == 0 else f"p{i}"

    for part in ("series", "parallel"):
        network = doc[part]
        if part == "parallel":
            add("R", name(index), "0", float(q(doc["resistor_mohm"])) / 1000)
        add("L", name(index), name(index + 1), float(q(network["slope"])) / (tau * 1000))
        index += 1
        for j, (pole, weight) in enumerate(network["sections"]):
            f = q(pole)
            b = q(weight)
            end = (
                "0" if part == "parallel" and j == len(network["sections"]) - 1 else name(index + 1)
            )
            if f:
                add("L", name(index), end, float(b / f) / (tau * 1000))
            add("C", name(index), end, 1000 / (tau * float(b)))
            index += 1
    return lines


def simulate(doc, *, save=None, replay=False):
    from .spice import deck, measure

    check_foster(doc)
    parts = components(doc)
    hz = doc["frequencies_hz"]
    if save:
        write(Path(save) / "one-resistor.cir", deck(parts, hz).encode())
    if not replay:
        return None
    values = measure(parts, hz)
    delta = max(abs(float(q(t)) - y) for t, y in zip(doc["samples_mohm"], values, strict=True))
    require(delta < 1e-4, "SPICE precision insufficient for this ideal embedding")
    outcome = plain(
        dict(max_error_mohm=delta, simulated_mohm=values, source="ngspice AC synthetic network")
    )
    if save:
        write(Path(save) / "ngspice.json", outcome)
    return outcome


def hidden(receipt, tone, limit, *, margin="1"):
    """A worst-case internal stress claim at a named series inductor."""
    m, hz = data(receipt)
    require(receipt["inputs"]["claim"]["kind"] == "loss", "Need a specified RMS load")
    i = m.channels.index(tone + ".re")
    amp = q(receipt["inputs"]["design"]["plant"]["load_rms_A"][tone])
    threshold = q(limit)
    extra = q(margin)
    require(amp > 0 and threshold > 0 and extra > 0, "Use positive RMS, limit and violation margin")
    f = hz[i // 2]
    # The base world supplies only the observable port values. Round the
    # target to the middle of the permitted data box if necessary.
    from .openport import constraints

    b = constraints(m)
    require(
        all(lo is None or hi is None or lo <= hi for lo, hi in b), "Inconsistent passive evidence"
    )
    witness = receipt["result"]["witnesses"].get("best")
    seed = m.predictions(witness["network"]) if witness else tuple(Q(0) for _ in b)
    z = []
    for j, (lo, hi) in enumerate(b):
        if hi is not None:
            z.append((lo + hi) / 2)
        else:
            z.append(Q(round(seed[j] * 10**9), 10**9))
    order = sorted(range(len(hz)), key=lambda j: hz[j])
    freq = [hz[j] for j in order]
    target = [z[k] for j in order for k in (2 * j, 2 * j + 1)]
    base = build(freq, target)
    high = build(freq, target, extra=(threshold + extra) / (amp * f))
    vl = q(base["series"]["slope"]) * amp * f
    vh = q(high["series"]["slope"]) * amp * f
    require(vh > threshold and vh > vl, "Internal witness failed")
    return plain(
        dict(
            format="fork.hidden/1",
            parent=receipt["certificate_sha256"],
            tone=tone,
            limit_mVrms=str(threshold),
            margin_mV=str(extra),
            status="ambiguous" if vl <= threshold else "counterexample",
            inductor="L1",
            current_Arms=amp,
            first_mVrms=[display(vl), display(vl, up=True)],
            second_mVrms=[display(vh), display(vh, up=True)],
            matching_tones=len(hz),
            networks=dict(first=base, second=high),
            experiment="Any repeat of the listed terminal measurements can have identical reports. Observe the internal voltage, measure outside the menu or justify an element or topology bound.",
            scope="The source envelope is replaced by ideal passive one-ports. The property concerns one inductor at one tone. No bound on parasitics, tolerance or physical size. Identical topology and resistor, different reactive values.",
        )
    )


def check_hidden(receipt, artifact):
    expected = hidden(
        receipt, artifact["tone"], artifact["limit_mVrms"], margin=artifact["margin_mV"]
    )
    require(encode(expected) == encode(artifact), "Hidden-stress pair differs")
    return {k: v for k, v in expected.items() if k != "networks"}
