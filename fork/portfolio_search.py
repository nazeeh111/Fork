"""Search for minimum-cost calibration sets. The replay code checks all exclusions."""

from __future__ import annotations

from .io import plain
from .meter import adverse
from .portfolio import cost, machine, ordered, prepare, program, service, subset, sufficient
from .trace import components, parse, unpack
from .trace_box import corners, shortcut


def contacts(spec):
    p = parse(spec)
    box = corners(p)
    if box is None:
        return None
    low, high, ports = box
    core = ports[1][0]
    h = components(unpack(p, core))[: len(p.load)]
    if h[0] <= 0:
        return None
    return dict(
        trace=shortcut(spec, separate=False),
        envelope=core,
        contacts=[high[i][1] for i in range(len(h))],
        light=ports[0][0],
        floor_index=low[0][1],
    )


def plan(spec, ask, menu):
    choices, _, limit = prepare(spec, ask, menu)
    witness = contacts(spec)
    if not witness:
        return dict(core=None, portfolio=None)
    job = machine(spec, ask, witness)
    return dict(core=witness, portfolio=optimize(job, choices, limit))


def try_curve(job, span):
    if ordered(job):
        return service(job, span)
    from .calendar_search import solve

    x, cut = solve(job, program(job, span))
    if x is not None:
        sufficient(job, span, x)
    return x, cut


def optimize(job, choices, limit):
    size = 1 << len(choices)
    cache = {}
    failed = {}

    def trial(mask):
        if mask not in cache:
            span = adverse(job, subset(choices, mask))
            cache[mask] = try_curve(job, span)
        return cache[mask]

    def finish(m=None, schedule=None):
        kind = "upper_units" if ordered(job) else "empty_system"
        cuts = [{"mask": k, kind: v} for k, v in sorted(failed.items())]
        return plain(dict(mask=m, schedule_ma=schedule, cuts=cuts))

    if trial(size - 1)[1]:
        failed[size - 1] = trial(size - 1)[1]
        return finish()
    candidates = sorted(
        (cost(subset(choices, m)), m.bit_count(), m) for m in range(size) if m.bit_count() <= limit
    )
    for _, _, mask in candidates:
        if any(mask & k == mask for k in failed):
            continue
        x, _ = trial(mask)
        if x is not None:
            return finish(mask, x)
        # A failed superset certifies every one of its subsets, even if
        # the superset itself exceeds the time or credit budget.
        k = mask
        for i in range(len(choices)):
            more = k | (1 << i)
            if more != k and trial(more)[1]:
                k = more
        failed[k] = trial(k)[1]
    return finish()
