"""Geometry of one-slot measurements of an unknown convex series loss.

A total response curve includes the linear instantaneous term. Earlier
impulse coefficients contribute separately when scheduling. All units
are mA, mV and ohms. No numerical optimizers are used here.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from .io import Q, fields, items, label, natural, q, require, words
from .trace import scalar


@dataclass(frozen=True)
class Offer:
    name: str
    command: Q
    delivery: Q
    readback: Q
    error: Q
    cost: int

    @property
    def low(self):
        return self.command - self.delivery

    @property
    def gap(self):
        return 2 * min(self.delivery, self.readback)

    def cap(self, gain):
        """At the lowest delivery a hidden system may attain this drop."""
        return self.low, gain * (self.low + self.gap) + 2 * self.error

    def common(self, gain):
        """A report from the same linear reference for every portfolio."""
        return dict(
            id=self.name,
            readback_ma=self.low + self.gap / 2,
            drop_mv=gain * (self.low + self.gap) + self.error,
        )

    def interval(self, value):
        r = q(value)
        return max(self.low, r - self.readback), min(
            self.command + self.delivery, r + self.readback
        )


def offers(ask, p, menu):
    """Only eligible, explicitly listed tests are part of the price proof."""
    fields(menu, ("format", "unit", "budget", "offers"))
    require(menu["format"] == "fork.reset-menu/1", "Expected fork.reset-menu/1")
    words(menu["unit"])
    natural(menu["budget"], zero=True)
    f = p.fixture
    knee = scalar(ask["linear_through_ma"])
    names, available, excluded = set(), [], {}
    for row in items(menu["offers"], 12, allow_empty=True):
        fields(
            row,
            (
                "id",
                "command_ma",
                "delivery_ma",
                "readback_error_ma",
                "error_mv",
                "cost",
                "permitted",
                "reason",
            ),
        )
        name = label(row["id"])
        words(row["reason"])
        require(
            name not in names and type(row["permitted"]) is bool, "Check offer IDs and permission"
        )
        names.add(name)
        a, d, r, e = (
            scalar(row[k]) for k in ("command_ma", "delivery_ma", "readback_error_ma", "error_mv")
        )
        require(
            a > 0 and min(d, r, e) >= 0 and d < a, "Require a positive test with bounded errors"
        )
        offer = Offer(name, a, d, r, e, natural(row["cost"]))
        if not (f.approved and row["permitted"]):
            excluded[name] = "not_permitted"
        elif a > min(f.peak, f.jump) or (f.grid and (a / f.grid).denominator != 1):
            excluded[name] = "outside_command_limits"
        elif d > f.delivery or e > f.noise:
            excluded[name] = "outside_declared_tolerances"
        elif offer.low <= knee:
            # Both devices can stay in the known band at this delivery.
            excluded[name] = "no_guaranteed_extension"
        else:
            available.append(offer)
    return tuple(sorted(available, key=lambda x: (x.cost, x.name))), excluded


def hull(points):
    """Greatest convex interpolant lying below the supplied pointwise caps."""
    stack = []
    for x, y in sorted(points):
        if stack and stack[-1][0] == x:
            continue  # smallest ordinate came first
        while len(stack) >= 2:
            a, b = stack[-2]
            c, d = stack[-1]
            if (d - b) * (x - c) < (y - d) * (c - a):
                break
            stack.pop()
        stack.append((x, y))
    return tuple(stack)


def lines(curve):
    for (a, b), (c, d) in pairwise(curve):
        slope = Q(d - b) / (c - a)
        yield slope, b - a * slope


def value(curve, x):
    require(0 <= x <= curve[-1][0], "Beyond the fitted range")
    return max(m * x + b for m, b in lines(curve))


def adverse(job, selected):
    h = job.h[0]
    return hull([(Q(0), Q(0)), (job.knee, h * job.knee), *(t.cap(h) for t in selected)])


def observations(job, selected, rows):
    """Project noisy current and voltage reports onto one monotone response.

    An observed pair only requires that the response crosses a rectangle.
    Its low-current side gives an upper cap and the high side a lower test.
    A single maximal convex curve simultaneously checks all lower tests.
    """
    bounds = []
    for test, row in zip(selected, rows, strict=True):
        lo, hi = test.interval(row["readback_ma"])
        y = q(row["drop_mv"])
        v, w = y - test.error, y + test.error
        if "acquired" in row:
            from .scope import boxes

            left, right, ((v, w),) = boxes(row, row["readback_ma"], test.readback, [y], test.error)
            lo, hi = max(lo, left), min(hi, right)
        if hi < lo:
            return dict(
                status="inconsistent",
                conflict=[test.name],
                reason="Delivery and meter intervals are disjoint.",
            )
        bounds.append((lo, hi, v, w))
    h = job.h[0]
    gain = min([h, *(upper / lo for lo, _, _, upper in bounds)])
    if gain < job.floor:
        return dict(
            status="inconsistent",
            conflict=[
                test.name
                for test, (lo, _, _, u) in zip(selected, bounds, strict=True)
                if u < job.floor * lo
            ],
            reason="No compatible instantaneous gain is small enough.",
        )
    real = hull([(Q(0), Q(0)), (job.knee, gain * job.knee), *((a, d) for a, _, _, d in bounds)])
    end, last = real[-1]
    slope = max(m for m, _ in lines(real))
    for i, (_, b, c, _) in enumerate(bounds):
        if b <= end:
            if value(real, b) < c:
                return dict(
                    status="inconsistent",
                    conflict=[t.name for t in selected],
                    violated=selected[i].name,
                    reason="No common convex response crosses all returned rectangles.",
                )
        else:
            slope = max(slope, (c - last) / (b - end))
    # For the captured horizon the kernel achieving the largest first
    # coefficient may have been excluded. Retain its lag ceilings and
    # take the maximum with its straight line. This is safe, can be loose,
    # and retains the cumulative-prefix ordering used by the planner.
    projected = [(x, max(y, h * x)) for x, y in real]
    # Retain each crossing. Joining the two outer points directly can
    # exceed the cap of an inactive intermediate instrument.
    for (a, u), (b, v) in pairwise(real):
        if u < h * a and v > h * b:
            t = a + (b - a) * (h * a - u) / (v - u - h * (b - a))
            projected.append((t, h * t))
    safe = hull(projected)
    linear_lo = max([job.floor, *(c / b for _, b, c, _ in bounds)])
    extra = {}
    if any("acquired" in row for row in rows):
        # Provide one response and a fitting delivery for every acquired
        # rectangle. The continuation also defeats every higher grid value.
        step = (end // job.unit + 1) * job.unit - end
        slope = max(slope, (job.level + 1 + job.cap * sum(-r for r in job.h if r < 0)) / step)
        length = max(end, max(b for _, b, _, _ in bounds)) + 1
        continued = (*real, (length, last + slope * (length - end)))
        witness = []
        for a, b, v, w in bounds:
            x = max(a, min((v - t) / m for m, t in lines(continued) if m > 0))
            observed = value(continued, x)
            require(
                a <= x <= b and v <= observed <= w, "Opposing curve misses an acquired interval"
            )
            witness.append([x, observed])
        extra = dict(intervals_mv=[[v, w] for _, _, v, w in bounds], fit_ma_mv=witness)
    return dict(
        **extra,
        status="compatible",
        intervals_ma=[[a, b] for a, b, _, _ in bounds],
        maximal_response=real,
        continuation_ohm=slope,
        instantaneous_ohm=gain,
        linear_excluded=linear_lo > gain,
        upper_attainable=gain == h,
        schedule_curve=safe,
    )


def companion(job, selected, curve):
    """Construct the bad world and actual deliveries for the common reports."""
    gain = job.h[0]
    end = curve[-1][0]
    grid_next = (end // job.unit + 1) * job.unit
    steep = max(
        max(m for m, _ in lines(curve)),
        (job.level + 1 + job.cap * sum(-x for x in job.h if x < 0)) / (grid_next - end),
    )
    records = []
    for test in selected:
        row = test.common(gain)
        a, b = test.interval(row["readback_ma"])
        y = row["drop_mv"]
        # For a loose cap, using the low delivery can make the voltage
        # too small. Increase it until the bottom of the box is reached.
        extended = (*curve, (max(b, end) + 1, curve[-1][1] + steep * (max(b, end) + 1 - end)))
        s = max(a, min((y - test.error - intercept) / m for m, intercept in lines(extended)))
        require(
            a <= s <= b and abs(value(extended, s) - y) <= test.error, "Invalid opposing report"
        )
        records.append(dict(**row, linear_ma=test.low + test.gap, opponent_ma=s))
    return dict(
        response_ma_mv=curve,
        continuation_ohm=steep,
        first_forbidden_ma=grid_next,
        reports=records,
    )
