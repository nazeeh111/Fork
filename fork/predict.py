"""Standalone CPU replay of a history-witness pair.

This file imports only the Python standard library. A model file contains
data, never code. Recheck the originating decision against its physical
inputs before relying on any pairing. A prediction is not a qualification.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from fractions import Fraction as F
from itertools import pairwise
from pathlib import Path


def number(value):
    if type(value) is F:
        return value
    if type(value) not in (str, int) or len(str(value)) > 8192:
        raise ValueError("Use a finite integer, decimal or fraction")
    if "e" in str(value).lower():
        raise ValueError("Expand exponents before replay")
    return F(value)


def clipped(z):
    return max(F(0), min(F(1), z))


def interpolate(curve, x, tail=F(0)):
    for (a, b), (c, d) in pairwise(curve):
        if x <= c:
            return b + (x - a) * (d - b) / (c - a)
    return curve[-1][1] + tail * (x - curve[-1][0])


def key(values):
    return tuple(values[next((j for j, x in enumerate(values) if x), len(values)) :])


def simulator(law, band):
    """Yield present resistance, then update the state after each hold."""
    kind = law["kind"]
    if kind == "independent":
        table = {key(tuple(map(number, p))): number(y) for p, y in law["sites"]}

        def independent(xs):
            for t in range(len(xs)):
                yield table.get(key(xs[:t]), F(0))

        return independent
    if kind == "mixture":
        weights = {number(r): number(m) for r, m in law["modes"]}
        curve = [tuple(map(number, p)) for p in law["curve"]]
        rates = tuple(weights)

        def evaluate(z):
            return interpolate(curve, sum(weights[r] * z[r] for r in rates))
    elif kind == "ordered":
        terms = [
            (number(amount), [tuple(map(number, r)) for r in ramps])
            for amount, ramps in law["terms"]
        ]
        rates = tuple(sorted({r for _, ramps in terms for r, _, _ in ramps}))

        def evaluate(z):
            return max(
                (
                    amount * min((clipped((z[r] - a) / (b - a)) for r, a, b in ramps), default=F(1))
                    for amount, ramps in terms
                ),
                default=F(0),
            )
    else:
        raise ValueError("Unsupported response")

    def dynamic(xs):
        z = dict.fromkeys(rates, F(0))
        for x in xs:
            yield evaluate(z)
            delta = max(F(0), x * x - band * band)
            for r in rates:
                z[r] = r * z[r] + delta

    return dynamic


def simulate(pair, currents=None):
    """Predict nonnegative held currents through the stored impulse horizon."""
    if pair["format"] != "fork.history-pair/1":
        raise ValueError("Expected fork.history-pair/1")
    raw = pair["profile_ma"] if currents is None else currents
    if not 1 <= len(raw) <= 128:
        raise ValueError("Expected 1 to 128 held currents")
    x = tuple(map(number, raw))
    contact = pair["cold"]
    h = tuple(map(number, contact["impulse_ohm"]))
    if min(x) < 0 or len(x) > len(h):
        raise ValueError("Use nonnegative holds within the stored impulse horizon")
    curve = [tuple(map(number, p)) for p in contact["total_ma_mv"]]
    tail = number(contact["continuation_ohm"])
    band = number(pair["linear_through_ma"])
    base = [
        interpolate(curve, u, tail) + sum(h[k] * x[t - k] for k in range(1, t + 1))
        for t, u in enumerate(x)
    ]

    def response(name):
        loss = simulator(pair[name], band)
        return tuple(v + u * y for v, u, y in zip(base, x, loss(x), strict=True))

    return x, response("lower"), response("adverse")


def records(pair, currents=None):
    x, left, right = simulate(pair, currents)
    yield ("slot", "current_ma", "lower_fit_mv", "adverse_fit_mv", "difference_mv")
    for t, (u, a, b) in enumerate(zip(x, left, right, strict=True), 1):
        yield (str(t), str(u), str(a), str(b), str(b - a))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("models", type=Path)
    p.add_argument(
        "--current-ma", nargs="+", help="Exact held currents at the original slot duration"
    )
    args = p.parse_args()
    try:
        if args.models.stat().st_size > 24000000 or not args.models.is_file():
            raise ValueError("Use a local model file within 24 MB")
        pair = json.loads(args.models.read_text(encoding="utf-8"), parse_float=str)
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerows(records(pair, args.current_ma))
        print(
            f"Predictions at {pair['slot_ns']} ns per slot. Two examples only. No qualification or actuation.",
            file=sys.stderr,
        )
    except (OSError, KeyError, TypeError, ValueError, IndexError, ArithmeticError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
