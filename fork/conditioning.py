"""Exact charge pricing over every bounded, clocked conditioning drive.

For any total number of quanta fill the holds from the last to the first.
This maximizes exposure simultaneously for every retention. Checking that
one profile and its predecessor suffices to price the complete action set.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from .carryover import FORMAT, Probe, intervals, opponent, prepare, upper_bounds
from .io import Q, fields, natural, require, sha
from .retention import exposure
from .trace import scalar

RANGE = "fork.carryover-range/1"


@dataclass(frozen=True)
class Fixture:
    slots: int
    steps: int
    unit: Q
    period: Q
    read: Q
    error: Q
    knee: Q
    permitted: bool

    @property
    def capacity(self):
        return self.slots * self.steps if self.permitted else 0

    def cost(self, n):
        # Combined and prefix-only arms each carry n quanta.
        # Combined and read-only arms each carry the fixed read.
        return 2 * (n * self.unit + self.read) * self.period if n else Q(0)

    def probes(self, n):
        if n in (None, 0):
            return ()
        require(natural(n) <= self.capacity, "Prefix outside the fixture")
        k, r = divmod(n, self.steps)
        seq = ((r * self.unit,) if r else ()) + (self.steps * self.unit,) * k
        return (
            Probe("packed", seq, self.read, self.error, self.cost(n), exposure(seq, self.knee)),
        )


def setup(spec, ask, base, rig, menu, report):
    fields(
        rig,
        (
            "format",
            "slot_ns",
            "condition",
            "retention",
            "peak_ma",
            "quantum_ma",
            "max_prefix_slots",
            "read_ma",
            "error_mv",
            "budget_pc",
            "permitted",
            "reason",
        ),
    )
    peak, unit, read, error, budget = map(
        scalar,
        (rig["peak_ma"], rig["quantum_ma"], rig["read_ma"], rig["error_mv"], rig["budget_pc"]),
    )
    require(
        peak >= unit > 0 and peak >= read > 0 and min(error, budget) >= 0,
        "Check range, grid, read, tolerance and charge",
    )
    require(
        (peak / unit).denominator == 1 and peak / unit <= 10**8,
        "Use an integral number of at most 100 million current steps",
    )
    equipment = Fixture(
        natural(rig["max_prefix_slots"]),
        int(peak / unit),
        unit,
        scalar(rig["slot_ns"]),
        read,
        error,
        scalar(ask["linear_through_ma"]),
        rig["permitted"],
    )
    # Reuse all evidence, clock, range and permission checks in the menu route.
    descriptor = {
        k: rig[k]
        for k in (
            "slot_ns",
            "condition",
            "retention",
            "peak_ma",
            "max_prefix_slots",
            "permitted",
            "reason",
        )
    }
    descriptor.update(format="fork.carryover-probes/1", offers=[], max_tests=1, budget=0, unit="pC")
    job = prepare(spec, ask, base, descriptor, menu=menu, report=report)
    return replace(
        job,
        identity=sha([FORMAT, spec, ask, menu, base, report, rig]),
        budget=budget,
        excluded={} if equipment.permitted else {"packed": "not_permitted"},
        rig=equipment,
    )


def verify(job, plan):
    fields(plan, ("steps", "sufficient", "lower"))
    rig = job.rig
    n = plan["steps"]
    tests = rig.probes(n)
    if n is None:
        require(plan["sufficient"] is None, "Unexpected upper certificate")
        previous = rig.capacity
        cost = None
    else:
        require(natural(n, zero=True) <= rig.capacity, "Unapproved charge")
        upper_bounds(job, intervals(tests), plan["sufficient"])
        previous = n - 1
        cost = rig.cost(n)
    bound = None
    if previous >= 0:
        failed = rig.probes(previous)
        witness = opponent(job, failed, intervals(failed), plan["lower"])
        # Every test with this little conditioning charge has lower state.
        # Nonnegative monotone loss puts its true contrast in [0, 2*error].
        # Returning +error always fits both the cold and the adverse world.
        bound = dict(
            max_prefix_quanta=previous,
            max_charge_pc=rig.cost(previous),
            prefix_ma=failed[0].prefix if failed else [],
            common_contrast_mv=rig.error,
            alternative=witness,
        )
    else:
        require(plan["lower"] is None, "A zero price needs no predecessor")
    return (
        tests,
        cost,
        dict(
            conditioning_quanta=n,
            charge_lower_bound=bound,
            charge_scope="All three arms. Every nonnegative grid prefix within the stated peak and length. Same exact read current and error for each contrast.",
        ),
    )


def design(job):
    from .carryover_search import classify

    def solve(n):
        z = classify(job, intervals(job.rig.probes(n)))
        require(z["kind"] in ("safe", "opponent"), "Cold contrast must be feasible")
        return z

    zero = solve(0)
    if zero["kind"] == "safe":
        return dict(steps=0, sufficient=zero["proof"], lower=None)
    left = 0
    right = job.rig.capacity
    top = solve(right)
    if top["kind"] == "opponent":
        return dict(steps=None, sufficient=None, lower=top["proof"])
    while right - left > 1:
        k = (left + right) // 2
        z = solve(k)
        if z["kind"] == "safe":
            right, top = k, z
        else:
            left, zero = k, z
    return dict(steps=right, sufficient=top["proof"], lower=zero["proof"])
