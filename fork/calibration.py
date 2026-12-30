"""Replay the minimum peak calibration for a flexible electrical workload.

One class of devices must be accepted: the compatible linear cores. Every
other allowed static extension must be handled soundly, possibly by refusal.
The price is a command amplitude rather than a probability of success.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import accumulate

from .io import Q, encode, fields, items, natural, plain, q, require, sha, words
from .retime import movement, release
from .slots import _grid
from .trace import components, current, maximum_current, parse, unpack
from .trace_check import check as check_trace

FORMAT = "fork.calibration/1"


@dataclass(frozen=True)
class Job:
    p: object
    n: int
    delay: int
    cap: Q
    unit: Q
    knee: Q
    h: tuple
    floor: Q
    due: tuple

    @property
    def error(self):
        return self.p.fixture.noise

    @property
    def level(self):
        return self.p.limit


def task(spec, certificate, ask, proof, *, ordered=True):
    p = parse(spec)
    require("interval" in check_trace(spec, certificate), "First establish compatible histories")
    fields(ask, ("max_delay_slots", "finish_slot", "peak_ma", "quantum_ma", "linear_through_ma"))
    d, n, cap = release(p, {k: v for k, v in ask.items() if k != "linear_through_ma"})
    unit = q(ask["quantum_ma"])
    knee = current([ask["linear_through_ma"]])[0]
    require(knee > 0, "State a positive verified linear range")
    for a in spec["history"]:
        require(
            maximum_current(a) <= knee,
            "The hidden law could have influenced a historical observation",
        )
    if ordered:
        fields(
            proof,
            (
                "envelope",
                "contacts",
                "light",
                "floor_index",
                "effective_ma",
                "schedule_ma",
                "predecessor",
            ),
        )
        _grid(p, n, cap, unit, proof["envelope"], proof["contacts"], {"quantum_ma": unit})
    else:
        _grid(
            p,
            n,
            cap,
            unit,
            proof["envelope"],
            proof["contacts"],
            {"quantum_ma": unit},
            ordered=False,
        )
    h = components(unpack(p, proof["envelope"]))[: len(p.load)]
    lo = unpack(p, proof["light"])[0]
    index = natural(proof["floor_index"], zero=True)
    require(index < len(p.history), "Invalid reference for the minimum gain")
    row = p.history[index]
    require(
        row.row[0] < 0 and not any(row.row[1:]) and row.row[0] * lo == row.upper,
        "Missing first-coefficient lower contact",
    )
    return Job(
        p, n, d, cap, unit, knee, h, lo, tuple(accumulate(int(v / unit) for v in p.load[:n]))
    )


def linear_voltage(h, x):
    return tuple(sum(h[j - i] * x[i] for i in range(j + 1)) for j in range(len(x)))


def required(job, profile):
    """Smallest *delivered* peak that could qualify this particular schedule."""
    need = Q(0)
    for v, x in zip(linear_voltage(job.h, profile), profile, strict=True):
        require(v <= job.level, "Schedule misses the linear ceiling")
        if x <= job.knee:
            continue
        need = max(need, x)
        if job.error:
            require(v < job.level, "No finite calibration can absorb the measurement error")
            need = max(need, job.knee + 2 * job.error * (x - job.knee) / (job.level - v))
    return need


def refute(job, threshold, cut):
    """Bound every possible cumulative grid schedule below the claimed price.

    At k+1 units of cumulative work, older upper prefixes imply a lower
    bound on both the linear drop and the current increment. No optimization
    is required to replay the proof. threshold=None excludes all finite peaks.
    """
    fields(cut, ("slot", "upper"))
    j = natural(cut["slot"]) - 1
    prefix = items(cut["upper"], job.n)
    require(len(prefix) == j + 1, "Missing prefix")
    h = job.h
    for t, k in enumerate(prefix):
        require(type(k) is int and 0 <= k <= job.due[-1], "Invalid cumulative count")
        prev = prefix[t - 1] if t else 0
        at_least = (k + 1 - prev) * job.unit
        if k >= job.due[t] or at_least > job.cap:
            continue
        low = (
            h[0] * (k + 1) - sum((h[t - i - 1] - h[t - i]) * prefix[i] for i in range(t))
        ) * job.unit
        if low > job.level:
            continue
        require(at_least > job.knee, "A legal incremental allocation remains")
        if threshold is not None and at_least >= threshold:
            continue
        require(
            job.error > 0
            and (
                low >= job.level
                if threshold is None
                else (threshold - job.knee) * (job.level - low)
                <= 2 * job.error * (at_least - job.knee)
            ),
            "Excess-drop obstruction is too weak",
        )
    due = job.due[-1] if j + 1 == job.n else job.due[j - job.delay] if j >= job.delay else 0
    require(prefix[-1] < due, "No charge deficit before the required deadline")
    return dict(
        slot=j + 1,
        required_pc=due * job.unit * job.p.period,
        at_most_pc=prefix[-1] * job.unit * job.p.period,
    )


def evaluate(spec, certificate, ask, proof):
    if "discrete" in proof:
        from .calendar import evaluate as discrete_check

        return discrete_check(spec, certificate, ask, proof)
    if "unresolved" in proof:
        fields(proof, ("unresolved",))
        require(proof["unresolved"] is True, "Expected an explicit abstention")
        check_trace(spec, certificate)
        return dict(
            status="unresolved",
            request=None,
            minimum_command_ma=None,
            reason="No tight nonnegative decreasing impulse ceiling was certified. Retain the general trace bounds.",
        )
    job = task(spec, certificate, ask, proof)
    f = job.p.fixture
    b = proof["effective_ma"]
    common = dict(
        linear_through_ma=job.knee,
        delay_slots=job.delay,
        scope="Worst-case peak required to certify a charge-preserving schedule for every compatible linear core. The enlarged model adds an unknown convex increasing series drop above the stated range. Exact delivered current readback. No actuation.",
    )
    if b is None:
        require(proof["schedule_ma"] is None, "No witness for the proposed upper price")
        block = refute(job, None, proof["predecessor"])
        return plain(
            dict(
                **common,
                status="impossible",
                obstruction=block,
                request=None,
                minimum_command_ma="infinite",
            )
        )
    b = q(b)
    x = current(proof["schedule_ma"])
    movement(job.p, job.n, job.cap, job.delay, x)
    require(all((v / job.unit).denominator == 1 for v in x), "Off-grid workload")
    require(required(job, x) == b, "Different effective calibration amplitude")
    if not b:
        require(proof["predecessor"] is None, "Unnecessary price certificate")
        return plain(
            dict(
                **common,
                status="no_test",
                request=None,
                minimum_command_ma=0,
                effective_ma=0,
                schedule_ma=x,
                peak_mv=max(linear_voltage(job.h, x)),
            )
        )
    require(b > job.knee, "The range extension must be positive")
    blocked = refute(job, b, proof["predecessor"])
    v = b + f.delivery
    command = -((-v) // f.grid) * f.grid if f.grid else v
    charge = 1 + f.reset
    issue = None
    if not f.approved:
        status = "not_permitted"
    elif command > f.peak:
        status = "insufficient_range"
    elif command > f.jump:
        status = "jump_limited"
    elif charge > f.budget:
        status = "over_budget"
    else:
        status = "request"
        issue = dict(
            command_ma=command,
            slots=1,
            cost_slots=charge,
            delivered_ma=[command - f.delivery, command + f.delivery],
            upper_ohm=job.h[0],
            offset_mv=job.error,
            condition="At rest, measure the delivered current and mean voltage in one held slot.",
        )
    return plain(
        dict(
            **common,
            status=status,
            minimum_command_ma=command,
            effective_ma=b,
            continuous_command_ma=v,
            request=issue,
            schedule_ma=x,
            obstruction=blocked,
            linear_ceiling_ohm=job.h[0],
            linear_floor_ohm=job.floor,
            excess_slope_ohm=2 * job.error / (b - job.knee),
            upper_scope="The issued schedule is contingent on the measurement. A larger reading may require another schedule or a refusal.",
        )
    )


def certify(spec, certificate, ask, proof):
    obj = plain(proof)
    return dict(
        format=FORMAT,
        question=sha(spec),
        parent=sha(certificate),
        requirements=plain(ask),
        proof=obj,
        result=evaluate(spec, certificate, ask, obj),
    )


def check(spec, certificate, ask, document):
    fields(document, ("format", "question", "parent", "requirements", "proof", "result"))
    require(
        document["format"] == FORMAT
        and document["question"] == sha(spec)
        and document["parent"] == sha(certificate)
        and encode(document["requirements"]) == encode(ask),
        "Different calibration contract",
    )
    verdict = evaluate(spec, certificate, ask, document["proof"])
    require(encode(document["result"]) == encode(verdict), "Incorrect price or measurement request")
    return verdict


def observe(spec, certificate, ask, document, report):
    z = check(spec, certificate, ask, document)
    require(z["status"] == "request", "No affordable authorized calibration")
    job = task(
        spec, certificate, ask, document["proof"], ordered="discrete" not in document["proof"]
    )
    if "abort" in report:
        fields(report, ("format", "parent", "reference", "abort"), ("approval",))
        words(report["abort"])
    else:
        fields(report, ("format", "parent", "reference", "delivered_ma", "drop_mv"), ("approval",))
    require(
        report["format"] == "fork.calibration-reading/1" and report["parent"] == sha(document),
        "Another calibration request",
    )
    words(report["reference"])
    if spec["source"] == "permissioned":
        from .ingest import attestation

        require(
            "approval" in report, "Require local authorization and calibrated amplitude readback"
        )
        attestation(report["approval"])
    else:
        require("approval" not in report, "Mixed sources")
    issue = z["request"]
    if "abort" in report:
        return dict(
            parent=sha(document),
            reading=sha(report),
            status="aborted",
            reason=report["abort"],
            spent_slots=issue["cost_slots"],
            remaining_slots=job.p.fixture.budget - issue["cost_slots"],
        )
    s, y = q(report["delivered_ma"]), q(report["drop_mv"])
    a, b = map(q, issue["delivered_ma"])
    require(a <= s <= b, "Delivered current outside the requested interval")
    info = dict(
        parent=sha(document),
        reading=sha(report),
        spent_slots=issue["cost_slots"],
        remaining_slots=job.p.fixture.budget - issue["cost_slots"],
        expected_mv=[job.floor * s - job.error, job.h[0] * s + job.error],
    )
    if y + job.error < job.floor * s:
        return plain(
            dict(
                **info,
                status="inconsistent",
                reason="Even the minimum compatible linear core exceeds this measurement.",
            )
        )
    # A compatible port is the lower corner with an added linear ramp past
    # the knee. The upper envelope uses the largest attainable first gain.
    feasible = max(Q(0), y - job.error - job.floor * s) / (s - job.knee)
    slope = max(Q(0), y + job.error - job.h[0] * s) / (s - job.knee)
    x = current(document["proof"]["schedule_ma"])
    upper = [
        v + slope * max(Q(0), u - job.knee)
        for v, u in zip(linear_voltage(job.h, x), x, strict=True)
    ]
    worst = max(upper)
    fallback = None
    if worst > job.level:
        require(y > job.h[0] * s + job.error, "A linear-compatible report cannot cause this breach")
        # The upper core plus the secant is admissible. Beyond s the law
        # can rise without bound. An earliest recovery is therefore sharp.
        if "discrete" not in document["proof"]:
            fallback = recover(job, s, slope)
    # When the upper core fits exactly, this is a physical opponent:
    # a voltage law attaining the chord is consistent with the reading.
    return plain(
        dict(
            **info,
            status="verified" if worst <= job.level else "counterexample",
            worst_bound_mv=worst,
            recovery=fallback,
            linear_excluded=y > job.h[0] * s + job.error,
            attainable=y + job.error >= job.h[0] * s,
            excess_slope_ohm=slope,
            compatible_lower_slope_ohm=feasible,
            current_ma=x,
            per_slot_upper_mv=upper,
            scope="Conditional result for this schedule only. The series law can differ outside the achieved current. No hardware authorization.",
        )
    )


def recover(job, s, slope):
    # Re-evaluate each prefix directly at the strongest available voltage
    # bound. This does not impose a parametric shape on the hidden law.
    from .slots import shortfall

    x = []
    paid = 0
    prefix = []
    step = job.unit
    for j, available in enumerate(job.due):
        base = job.level - sum(job.h[j - k] * z for k, z in enumerate(x))
        room = min(base / job.h[0], (base + slope * job.knee) / (job.h[0] + slope))
        count = min(available - paid, min(room, job.cap, s) // step)
        require(count >= 0, "Invalid residual capacity")
        paid += count
        prefix.append(paid)
        x.append(count * step)
    delay = next((j for j in range(job.n) if shortfall(job.due, prefix, j) is None), None)
    if delay is None:
        return plain(
            dict(
                status="impossible",
                due_pc=job.due[-1] * step * job.p.period,
                maximum_pc=paid * step * job.p.period,
                deadline_slot=job.n,
            )
        )
    x.extend([Q(0)] * (len(job.p.load) - job.n))
    movement(job.p, job.n, min(job.cap, s), delay, x)
    value = max(
        v + slope * max(Q(0), a - job.knee)
        for v, a in zip(linear_voltage(job.h, x), x, strict=True)
    )
    require(value <= job.level, "Invalid recovery")
    return plain(
        dict(
            status="verified" if delay <= job.delay else "requires_delay_change",
            minimum_delay_slots=delay,
            current_ma=x,
            peak_bound_mv=value,
            within_original_deadline=delay <= job.delay,
        )
    )


def opponent(spec, certificate, ask, document, command_ma):
    """Print the two admissible worlds defeating any lower range command."""
    verdict = check(spec, certificate, ask, document)
    require(verdict.get("effective_ma") not in (0, None), "No finite new calibration price")
    job = task(
        spec, certificate, ask, document["proof"], ordered="discrete" not in document["proof"]
    )
    f = job.p.fixture
    tested = q(command_ma)
    if "discrete" in document["proof"]:
        require(
            0 <= tested <= q(verdict["obstruction"]["through_ma"]), "Above the preceding command"
        )
    else:
        require(0 <= tested < q(verdict["continuous_command_ma"]), "Use a cheaper continuous peak")
    s = max(job.knee, tested - f.delivery)
    first = 2 * job.error / (s - job.knee) if s > job.knee else Q(0)
    next_x = (s // job.unit + 1) * job.unit
    steep = (job.level + 1 + job.cap * sum(-v for v in job.h if v < 0)) / (next_x - s)
    # Every input above s on the scheduling grid alone exceeds the ceiling.
    # At inputs no larger than s both worlds can report their midpoint.
    return plain(
        dict(
            parent=sha(document),
            command_ma=tested,
            delivery_cap_ma=s,
            kernel_ohm=job.h,
            ramp_start_ma=job.knee,
            first_slope_ohm=first,
            extra_ramp_ma=s,
            extra_slope_ohm=steep,
            maximum_overlap_mv=(s - job.knee) * first,
            first_excluded_ma=next_x,
            lower_proof=document["proof"]["predecessor"],
            interpretation="Use the same linear core with or without both odd dead-zone terms. Clip delivered magnitudes at the cap and return the midpoint voltage in both worlds.",
        )
    )
