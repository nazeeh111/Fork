"""A short exact path for full impulse histories and aligned properties.

The two coefficient corners can be attained by entire passive systems
when their truncated cosine series are nonnegative. The optimizer is
unnecessary in that case. Otherwise we leave the general search intact.
"""

from __future__ import annotations

from .io import Q
from .spectral import dot
from .trace import parse, unpack
from .trace_check import certify


def corners(p):
    if not p.history or p.nominal != p.history:
        return None
    lo, hi = {}, {}
    for j, row in enumerate(p.history):
        if sum(v != 0 for v in row.row) != 1:
            continue
        i = next(k for k, v in enumerate(row.row) if v)
        scale = row.row[i]
        value = row.upper / scale
        if scale < 0 and (i not in lo or value > lo[i][0]):
            lo[i] = (value, j, -scale)
        if scale > 0 and (i not in hi or value < hi[i][0]):
            hi[i] = (value, j, scale)
    count = max(map(len, p.targets))
    if any(k not in lo or k not in hi for k in range(count)):
        return None
    ports = []
    for side in (lo, hi):
        lags = [side[k][0] * (2 if k else 1) for k in range(count)]
        data = dict(fir_ohm=list(map(str, lags)))
        try:
            model = unpack(p, data)
        except ValueError:
            # The finite density test is only sufficient. A positive
            # Toeplitz matrix also covers long-lived or singular modes.
            data = dict(lag_ohm=list(map(str, lags)))
            try:
                model = unpack(p, data)
            except ValueError:
                if side is not lo or len(p.impulses) != 1:
                    return None
                # Near zero a symmetric voltage interval can cross zero.
                # At the lower first-gain contact the same largest input
                # must be used for the other lags, including signed ones.
                _, _, amplitude, observed = p.impulses[0]
                if any(y is None for y in observed[:count]) or len(observed) < count:
                    return None
                data = dict(lag_ohm=[str(y[0] / amplitude) for y in observed[:count]])
                try:
                    model = unpack(p, data)
                except ValueError:
                    return None
                if model[0] != lo[0][0]:
                    return None
        ports.append((data, model))
    return lo, hi, ports


def multiplier(side, row):
    return sorted([[side[j][1], x / side[j][2]] for j, x in enumerate(row) if x])


def shortcut(spec, *, separate=True):
    p = parse(spec)
    if any(v < 0 for row in p.targets for v in row):
        return None
    verified = corners(p)
    if verified is None:
        return None
    lo, hi, ((light, a), (heavy, b)) = verified
    if (
        separate
        and p.fixture.approved
        and p.value(a) <= p.limit - p.guard
        and p.value(b) >= p.limit + p.guard
    ):
        return None
    i = max(range(len(p.targets)), key=lambda j: dot(p.targets[j], a))
    proof = dict(
        light=light,
        heavy=heavy,
        lower=multiplier(lo, p.targets[i]),
        mix=[[i, Q(1)]],
        upper=[multiplier(hi, row) for row in p.targets],
        tests=[],
        obstruction=None,
    )
    return certify(spec, proof)
