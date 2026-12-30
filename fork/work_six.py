"""Lower price beyond the single-echo bound for a signed replay source.

The 20 reduced signatures and all 210 pairs are computed here. Signed
unit words enter a proof about continuous gains, including exact silence.
Only normalized block coordinates occur in this module.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import combinations_with_replacement, product

from .io import Q, require
from .work import baseline, coefficients, correlations, dot, line, materialize, work


def signs(x):
    return tuple(1 if v >= 0 else -1 for v in x)


def signature(word):
    return tuple(int(t) for t in correlations(tuple(word), 6)[1:])


def select(x, y):
    """Two signed unit vectors, possibly the same, positive on both words."""
    for i, j in combinations_with_replacement(range(5), 2):
        for si, sj in product((1, -1), repeat=2):
            if all(si * z[i] + sj * z[j] >= 2 for z in (x, y)):
                out = [0] * 5
                out[i] += si
                out[j] += sj
                return tuple(out)
    raise ValueError("No signed separating direction")


@lru_cache(maxsize=1)
def lemma():
    universe = sorted({signature(z) for z in product((1, -1), repeat=6)})
    pairs = 0
    two = 0
    for x, y in combinations_with_replacement(universe, 2):
        d = select(x, y)
        require(sum(map(abs, d)) == 2 and dot(x, d) >= 2 and dot(y, d) >= 2, "Missing sign pair")
        pairs += 1
        two += max(map(abs, d)) == 1
    return dict(words=64, signatures=len(universe), pairs=pairs, two_lag=two)


def applies(p, block, reset):
    """Sufficient conditions on a virtual block contract for a 14-block lower bound."""
    h = p.guard / p.energy
    return (
        p.slots >= 7
        and not p.history
        and reset <= block
        and p.gain is not None
        and p.gain >= Q(1, 2)
        and p.center >= 65 * h
        and p.fixed >= 5 * h
        and p.error(6) >= 11 * h / 2
    )


def trim(x):
    a, b = 0, len(x)
    while x[a] == 0:
        a += 1
    while x[b - 1] == 0:
        b -= 1
    return tuple(x[a:b])


def perturb(p, attempt):
    """Supply a passive attack on any list priced below two seven-block trials.

    The caller has already checked the charge, peak, minimum gain, and reset.
    Interior zeros are kept. A pair of six-block supports needs a sign lemma.
    Distinct long supports can be handled in increasing span order.
    """
    h = p.guard / p.energy
    long = sorted((w for w in map(trim, attempt) if len(w) >= 6), key=len)
    require(
        len(long) <= 2 and (len(long) < 2 or sum(map(len, long)) <= 13),
        "Outside the two-word argument",
    )
    if len(long) == 2 and len(long[0]) == len(long[1]):
        a, b = (signature(signs(w)) for w in long)
        d = select(a, b)
        impulse = tuple(-h * c / 4 for c in d)
        result = {}
        for orient, role in ((1, "failing"), (-1, "passing")):
            lag = (p.center + orient * h, *(orient * u for u in impulse), *([Q(0)] * (p.slots - 6)))
            port = materialize(p, lag, (Q(0),) * p.slots)
            require(port is not None, "Unexpected realization failure")
            result[role] = port
        return result
    taps = {}
    for k, x in enumerate(long):
        n = len(x)
        corr = correlations(x, n)
        if not k:
            u = -h * max(Q(0), corr[0] - 5) / corr[-1]
        else:
            require(n == 7 and len(long[0]) == 6, "Unexpected double span")
            u = -(h * corr[0] + taps[5] * corr[5]) / corr[-1]
        taps[n - 1] = u
    reserve = sum(map(abs, taps.values()), Q(0))
    require(reserve <= 64 * h, "Pair exceeded the available series resistance")
    result = {}
    for orient, role in ((1, "failing"), (-1, "passing")):
        port = baseline((p.center + orient * h - reserve) / p.calibration)
        port["lines"] = [
            line(abs(v) / p.calibration, Q(orient if v > 0 else -orient, 2), k)
            for k, v in taps.items()
            if v
        ]
        require(
            work(p, coefficients(p, port), p.desired) == p.limit + orient * p.guard,
            "Unexpected target response",
        )
        result[role] = port
    return result
