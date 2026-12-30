"""Find the exact minimum peak for one-step extrapolation by monotonicity.

Candidates are exact breakpoints of finite allocations. A separate checker
verifies that every smaller peak fails without trusting the search loop.
"""

from __future__ import annotations

from .calibration import certify, required, task
from .io import Q, plain, require
from .slots import shortfall
from .trace import parse
from .trace_box import corners


def allocate(job, peak=None, *, strict=False):
    """Earliest admissible cumulative release for a proposed calibration peak.

    With strict=True, use precisely the increments that some smaller finite
    peak can cover. At peak=None this is the limit of arbitrarily large
    but finite calibration trials.
    """
    step = job.unit
    limit = int(job.cap / step)
    if peak is not None:
        limit = min(limit, -((-peak) // step) - 1 if strict else peak // step)
    cumulative = []
    y = []
    for j, total in enumerate(job.due):
        old = cumulative[-1] if cumulative else 0
        residual = job.level - sum(job.h[j - i] * a for i, a in enumerate(y))
        room = residual // (job.h[0] * step)
        if job.error:
            slope = (
                2 * job.error / (peak - job.knee) if peak is not None and peak > job.knee else Q(0)
            )
            available = (residual + slope * job.knee) / ((job.h[0] + slope) * step)
            cap = -((-available) // 1) - 1 if strict else available // 1
            room = min(room, max(job.knee // step, cap))
        count = min(limit, total - old, room)
        require(count >= 0, "Nondecreasing capacity invariant failed")
        cumulative.append(old + count)
        y.append(count * step)
    j = shortfall(job.due, cumulative, job.delay)
    if j is not None:
        return None, dict(slot=j + 1, upper=cumulative[: j + 1])
    return y + [Q(0)] * (len(job.p.load) - job.n), None


def run(spec, certificate, ask):
    p = parse(spec)
    from itertools import pairwise

    from .io import fields
    from .retime import release
    from .trace import components, unpack

    fields(ask, ("max_delay_slots", "finish_slot", "peak_ma", "quantum_ma", "linear_through_ma"))
    release(p, {k: v for k, v in ask.items() if k != "linear_through_ma"})
    box = corners(p)
    if box is None:
        return certify(spec, certificate, ask, dict(unresolved=True))
    h = components(unpack(p, box[2][1][0]))[: len(p.load)]
    if h[0] <= 0 or h[-1] < 0 or any(b > a for a, b in pairwise(h)):
        return certify(spec, certificate, ask, dict(unresolved=True))
    lower, upper, models = box
    proposal = dict(
        envelope=models[1][0],
        contacts=[upper[i][1] for i in range(len(p.load))],
        light=models[0][0],
        floor_index=lower[0][1],
        schedule_ma=None,
        effective_ma=None,
        predecessor=None,
    )
    job = task(spec, certificate, ask, plain(proposal))

    def finish(amplitude, program, witness):
        return certify(
            spec,
            certificate,
            ask,
            dict(proposal, effective_ma=amplitude, schedule_ma=program, predecessor=witness),
        )

    plan, _ = allocate(job, job.knee)
    if plan is not None:
        return finish(0, plan, None)
    plan, blocked = allocate(job, strict=True)
    if blocked is not None:
        return finish(None, None, blocked)
    floor = job.knee
    top = required(job, plan)
    for _ in range(240):
        alternative, cut = allocate(job, top, strict=True)
        if cut is not None:
            return finish(top, plan, cut)
        price = required(job, alternative)
        require(job.knee < price < top, "Non-decreasing calibration refinement")
        top, plan = price, alternative
        midpoint = (floor + top) / 2
        trial, _ = allocate(job, midpoint)
        if trial is None:
            floor = midpoint
        else:
            plan = trial
            top = required(job, trial)
    raise ArithmeticError("Peak proof work limit. Use a coarser schedule grid.")


def propose(spec, certificate, ask):
    simple = run(spec, certificate, ask)
    if simple["result"]["status"] != "unresolved":
        return simple
    from .calendar_search import run as price_grid

    return price_grid(spec, certificate, ask)
