"""Check a discrete peak price even for a ringing upper kernel.

Use cumulative integer released work as coordinates. Convert every
physical constraint to an exact linear inequality in those coordinates.
Only a valid weighted contradiction or a complete case split can exclude
a candidate. The optimizer and its status are never trusted.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import gcd, lcm

from .calibration import Job, linear_voltage
from .io import Q, fields, items, plain, q, require
from .retime import movement
from .trace import current


@dataclass(frozen=True)
class System:
    lower: tuple
    upper: tuple
    rows: tuple


def equations(job: Job, command):
    b = max(job.knee, command - job.p.fixture.delivery)
    slope = 2 * job.error / (b - job.knee) if b > job.knee else Q(0)
    return piecewise(job, b, [(slope, -slope * job.knee)] if slope else [])


def piecewise(job: Job, b, extra):
    """Every additional affine face must satisfy the voltage constraint."""
    n = job.n
    peak = int(min(b, job.cap) / job.unit)
    upper = job.due
    lower = [upper[i - job.delay] if i >= job.delay else 0 for i in range(n)]
    lower[-1] = upper[-1]
    table = []

    def add(y, rhs):
        # Convert from increments y to cumulative sum coordinates.
        line = [y[k] - (y[k + 1] if k + 1 < n else 0) for k in range(n)]
        scale = lcm(*(v.denominator for v in [*line, rhs]))
        require(scale.bit_length() <= 2048, "Coefficient complexity limit")
        nums = [int(v * scale) for v in line]
        div = max(1, gcd(*nums))
        # All variables are integral, so the right side can round down.
        table.append((tuple(a // div for a in nums), int(rhs * scale) // div))

    for j in range(n):
        add([int(i == j) for i in range(n)], peak)
        add([-int(i == j) for i in range(n)], 0)
    for j in range(len(job.h)):
        row = [job.h[j - i] * job.unit if i <= j else Q(0) for i in range(n)]
        add(row, job.level)
        if j < n:
            for slope, offset in extra:
                line = list(row)
                line[j] += slope * job.unit
                add(line, job.level - offset)
    return System(tuple(lower), tuple(upper), tuple(table))


def minimum(row, lo, hi):
    return sum(c * (lo[i] if c >= 0 else hi[i]) for i, c in enumerate(row))


def verify_empty(model, proof):
    """Check a finite branch certificate with interval deductions at each node."""
    nodes = 0
    count = 0

    def visit(lo, hi, node, depth):
        nonlocal nodes, count
        fields(node, ("narrow",), ("empty", "split", "left", "right"))
        nodes += 1
        require(nodes <= 4096 and depth <= 64, "Oversized integer proof")
        for pair in items(node["narrow"], 10000, allow_empty=True):
            count += 1
            require(count <= 200000, "Too many bound updates")
            k, i = items(pair, 2)
            require(
                type(k) is int and 0 <= k < len(model.rows) and type(i) is int and 0 <= i < len(lo),
                "Invalid contraction index",
            )
            row, rhs = model.rows[k]
            c = row[i]
            rest = minimum(row, lo, hi) - c * (lo[i] if c >= 0 else hi[i])
            if c > 0:
                new = (rhs - rest) // c
                require(lo[i] <= new < hi[i], "Incorrect upper tightening")
                hi[i] = new
            else:
                require(c < 0, "No coefficient")
                new = -((rhs - rest) // (-c))
                require(lo[i] < new <= hi[i], "Incorrect lower tightening")
                lo[i] = new
        if "empty" in node:
            fields(node, ("narrow", "empty"))
            combined = [0] * len(lo)
            cost = 0
            last = -1
            for kv in items(node["empty"], len(model.rows)):
                k, w = items(kv, 2)
                require(
                    type(k) is int
                    and last < k < len(model.rows)
                    and type(w) is int
                    and 1 <= w <= 10**40,
                    "Invalid separating combination",
                )
                row, rhs = model.rows[k]
                cost += rhs * w
                for j, x in enumerate(row):
                    combined[j] += w * x
                last = k
            require(
                minimum(combined, lo, hi) > cost,
                "Weighted lower bound does not force a contradiction",
            )
            return
        fields(node, ("narrow", "split", "left", "right"))
        k, z = items(node["split"], 2)
        require(
            type(k) is int and 0 <= k < len(lo) and type(z) is int and lo[k] <= z < hi[k],
            "Invalid integer split",
        )
        high = list(hi)
        high[k] = z
        visit(list(lo), high, node["left"], depth + 1)
        low = list(lo)
        low[k] = z + 1
        visit(low, list(hi), node["right"], depth + 1)

    visit(list(model.lower), list(model.upper), proof, 0)
    return dict(nodes=nodes, contractions=count)


def upper(job, profile, command):
    f = job.p.fixture
    x = current(profile)
    b = max(job.knee, command - f.delivery)
    movement(job.p, job.n, min(job.cap, b), job.delay, x)
    require(all((a / job.unit).denominator == 1 for a in x), "Nonintegral revised current")
    slope = 2 * job.error / (b - job.knee) if b > job.knee else Q(0)
    values = [
        drop + slope * max(0, u - job.knee)
        for drop, u in zip(linear_voltage(job.h, x), x, strict=True)
    ]
    require(max(values) <= job.level, "Ringing schedule violates the ceiling")
    return max(values)


def evaluate(spec, certificate, ask, proof):
    from .calibration import task

    fields(
        proof,
        (
            "discrete",
            "envelope",
            "contacts",
            "light",
            "floor_index",
            "price",
            "schedule_ma",
            "predecessor",
        ),
    )
    require(proof["discrete"] is True, "Unknown price mode")
    job = task(spec, certificate, ask, proof, ordered=False)
    f = job.p.fixture
    require(f.grid > 0, "The general price proof uses a declared command grid")
    top = (f.peak // f.grid) * f.grid
    command = None if proof["price"] is None else q(proof["price"])
    common = dict(
        linear_through_ma=job.knee,
        delay_slots=job.delay,
        price_scope="instrument_grid",
        linear_ceiling_ohm=job.h[0],
        linear_floor_ohm=job.floor,
        scope="Minimum commanded peak within the instrument range and grid. Ringing compatible. Convex excess drop and accurate delivery readback. No actuation.",
    )
    if command is None:
        require(proof["schedule_ma"] is None, "Unexpected schedule")
        evidence = verify_empty(equations(job, top), proof["predecessor"])
        return plain(
            dict(
                **common,
                status="insufficient_range",
                request=None,
                minimum_command_ma=None,
                obstruction=dict(**evidence, through_ma=top),
            )
        )
    require(0 <= command <= top and (command / f.grid).denominator == 1, "Command outside the grid")
    peak = upper(job, proof["schedule_ma"], command)
    if not command:
        require(proof["predecessor"] is None, "No cost to reduce")
        return plain(
            dict(
                **common,
                status="no_test",
                request=None,
                minimum_command_ma=0,
                effective_ma=0,
                schedule_ma=proof["schedule_ma"],
                peak_mv=peak,
            )
        )
    effective = command - f.delivery
    require(effective > job.knee, "No range benefit")
    evidence = verify_empty(equations(job, command - f.grid), proof["predecessor"])
    cost = f.reset + 1
    status = (
        "not_permitted"
        if not f.approved
        else "jump_limited"
        if command > f.jump
        else "over_budget"
        if f.budget < cost
        else "request"
    )
    req = (
        None
        if status != "request"
        else dict(
            command_ma=command,
            slots=1,
            cost_slots=cost,
            delivered_ma=[effective, command + f.delivery],
            upper_ohm=job.h[0],
            offset_mv=job.error,
            condition="From rest measure delivered current and one slot mean drop.",
        )
    )
    return plain(
        dict(
            **common,
            status=status,
            minimum_command_ma=command,
            request=req,
            effective_ma=effective,
            obstruction=dict(**evidence, through_ma=command - f.grid),
            schedule_ma=proof["schedule_ma"],
            excess_slope_ohm=2 * job.error / (effective - job.knee),
        )
    )
