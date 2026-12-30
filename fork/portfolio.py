"""Replay an acquisition portfolio and an optional prefix of its returns.

The lower certificate covers all cheaper sets by failed supersets. Within
each superset the same linear transcript can come from a convex opponent.
The checker never calls the subset search or a numerical package.
"""

from __future__ import annotations

from itertools import pairwise

from .calibration import task
from .ingest import attestation
from .io import Q, encode, fields, items, plain, q, require, sha, words
from .meter import adverse, companion, lines, observations, offers, value
from .retime import movement, release
from .trace import current, parse, scalar
from .trace_check import check as check_trace

FORMAT = "fork.reset-plan/1"
READINGS = "fork.reset-returns/1"
SCOPE = (
    "Minimum worst-case credits for listed single-slot reset tests, subject to the slot cap. "
    "All compatible linear cores must be served. All releases must cover the convex extension. "
    "Finite-horizon slot means only. No actuation."
)


def prepare(spec, ask, menu):
    p = parse(spec)
    fields(ask, ("max_delay_slots", "finish_slot", "peak_ma", "quantum_ma", "linear_through_ma"))
    release(p, {k: v for k, v in ask.items() if k != "linear_through_ma"})
    require(scalar(ask["linear_through_ma"]) > 0, "Need a positive initial linear band")
    choices, exclusions = offers(ask, p, menu)
    return choices, exclusions, p.fixture.budget // (p.fixture.reset + 1)


def machine(spec, ask, proof):
    fields(proof, ("trace", "contacts", "envelope", "light", "floor_index"))
    job = task(spec, proof["trace"], ask, proof, ordered=False)
    return job


def ordered(job):
    return job.h[-1] >= 0 and all(x >= y for x, y in pairwise(job.h))


def program(job, curve):
    from .calendar import piecewise

    return piecewise(
        job, curve[-1][0], [(m - job.h[0], b) for m, b in lines(curve) if m > job.h[0]]
    )


def lag(job, x, j):
    return sum((job.h[j - i] * x[i] for i in range(j)), Q(0))


def required_units(job, j):
    if j + 1 == job.n:
        return job.due[-1]
    return job.due[j - job.delay] if j >= job.delay else 0


def service(job, curve):
    """Earliest charge delivery for an increasing piecewise affine response."""
    faces = tuple(lines(curve))
    require(all(m >= job.h[0] for m, _ in faces), "Current law cannot establish prefix order")
    cap = min(curve[-1][0], job.cap)
    x, progress, total = [], [], 0
    for j, arrived in enumerate(job.due):
        residual = job.level - lag(job, x, j)
        room = min((residual - b) / m for m, b in faces)
        units = min(arrived - total, min(cap, room) // job.unit)
        require(units >= 0, "Idle capacity invariant")
        total += units
        x.append(units * job.unit)
        progress.append(total)
        if total < required_units(job, j):
            return None, progress
    return x + [Q(0)] * (len(job.h) - len(x)), None


def sufficient(job, curve, profile):
    """Directly recompute every scheduled voltage including the protected tail."""
    x = current(profile)
    movement(job.p, job.n, min(job.cap, curve[-1][0]), job.delay, x)
    require(all((v / job.unit).denominator == 1 for v in x), "Off-grid release")
    upper = [lag(job, x, j) + value(curve, a) for j, a in enumerate(x)]
    require(max(upper) <= job.level, "Insufficient tests for this schedule")
    return upper


def obstruction(job, curve, counts):
    """One more unit must violate a constraint even given all earlier upper prefixes."""
    last = len(items(counts, job.n)) - 1
    h = job.h
    peak = min(job.cap, curve[-1][0])
    for t, k in enumerate(counts):
        require(type(k) is int and 0 <= k <= job.due[-1], "Invalid progress count")
        if k >= job.due[t]:
            continue
        step = (k + 1 - (counts[t - 1] if t else 0)) * job.unit
        # A valid upper proof may be loose. Insist on nondecreasing
        # progress in the reported prefix so the extrapolation stays physical.
        require(step >= job.unit, "Prefix must be nondecreasing")
        if step > peak:
            continue
        linear = job.unit * (
            h[0] * (k + 1) - sum((h[t - i - 1] - h[t - i]) * counts[i] for i in range(t))
        )
        require(
            linear + value(curve, step) - h[0] * step > job.level,
            "The asserted progress bound permits one more unit",
        )
    need = required_units(job, last)
    require(counts[-1] < need, "No missed deadline")
    scale = job.unit * job.p.period
    return dict(slot=last + 1, required_pc=need * scale, at_most_pc=counts[-1] * scale)


def subset(choices, mask):
    require(type(mask) is int and 0 <= mask < 1 << len(choices), "Invalid set of purchases")
    return [x for i, x in enumerate(choices) if (mask >> i) & 1]


def cost(tests):
    return sum(t.cost for t in tests)


def defend(job, choices, count, proof):
    """Check upper feasibility, then a downward cover of every cheaper branch."""
    fields(proof, ("mask", "schedule_ma", "cuts"))
    mask = proof["mask"]
    best = None
    selected = []
    upper = None
    if mask is not None:
        selected = subset(choices, mask)
        require(len(selected) <= count, "Too many acquisitions")
        best = cost(selected)
        upper = sufficient(job, adverse(job, selected), proof["schedule_ma"])
    else:
        require(proof["schedule_ma"] is None, "Unexpected release profile")
    size = 1 << len(choices)
    covered = bytearray(size)
    pairs = []
    for cut in items(proof["cuts"], size, allow_empty=True):
        fields(cut, ("mask", "upper_units" if ordered(job) else "empty_system"))
        m = cut["mask"]
        bought = subset(choices, m)
        require(not covered[m], "Duplicate obstruction")
        covered[m] = 1
        curve = adverse(job, bought)
        if ordered(job):
            failure = obstruction(job, curve, cut["upper_units"])
        else:
            from .calendar import verify_empty

            failure = dict(integer_cut=verify_empty(program(job, curve), cut["empty_system"]))
        pairs.append(
            dict(tests=[t.name for t in bought], **failure, **companion(job, bought, curve))
        )
    for i in range(len(choices)):
        bit = 1 << i
        for m in range(size):
            if m & bit and covered[m]:
                covered[m ^ bit] = 1
    needed = 0
    for m in range(size):
        if m.bit_count() > count:
            continue
        if best is None or cost(subset(choices, m)) < best:
            require(covered[m], "Missing a cheaper adaptive path")
            needed += 1
    return selected, dict(
        minimum_credits=best,
        covered_subsets=needed,
        opponents=pairs,
        tests=[t.name for t in selected],
        contingent_ma=proof["schedule_ma"],
        per_slot_ceiling_mv=upper,
    )


def read_rows(spec, report, parent, tests):
    if report is None:
        return []
    fields(report, ("format", "parent", "readings"))
    require(
        report["format"] == READINGS and report["parent"] == parent,
        "Returns must refer to the exact issued plan",
    )
    rows = items(report["readings"], len(tests))
    for test, row in zip(tests, rows, strict=False):
        keys = ("abort",) if "abort" in row else ("readback_ma", "drop_mv")
        fields(
            row,
            ("id", "reference", *keys),
            ("approval",) if "abort" in row else ("approval", "acquired"),
        )
        require(row["id"] == test.name, "Different instrument order or duplicate return")
        words(row["reference"])
        if "abort" in row:
            words(row["abort"])
        else:
            # These returns go directly into rational comparisons. They
            # need not fit the narrower decimal encoding for new jobs.
            q(row["readback_ma"])
            q(row["drop_mv"])
        if spec["source"] == "permissioned":
            require("approval" in row, "Each real acquisition requires local approval")
            attestation(row["approval"])
        else:
            require("approval" not in row, "Mixed sources")
    return rows


def decide(job, tests, rows, contingent):
    if rows and "abort" in rows[-1]:
        return dict(status="aborted", reason=rows[-1]["abort"])
    captured = tests[: len(rows)]
    information = observations(job, captured, rows) if rows else None
    if information and information["status"] == "inconsistent":
        return information
    curve = information["schedule_curve"] if information else adverse(job, [])
    if ordered(job):
        profile, failed = service(job, curve)
    else:
        # The paid schedule is the upper witness. A signed kernel does
        # not justify replacing it by an earliest greedy allocation.
        x = current(contingent)
        profile = None
        if max(x) <= curve[-1][0]:
            readings = [lag(job, x, j) + value(curve, u) for j, u in enumerate(x)]
            if max(readings) <= job.level:
                profile = list(x)
    if profile is not None:
        bound = sufficient(job, curve, profile)
        return dict(
            status="verified",
            observation=information,
            verified_profile_ma=profile,
            peak_bound_mv=max(bound),
            per_slot_upper_mv=bound,
        )
    if len(rows) < len(tests):
        t = tests[len(rows)]
        return dict(
            status="request",
            observation=information,
            request=dict(
                id=t.name,
                command_ma=t.command,
                delivery_ma=t.delivery,
                readback_error_ma=t.readback,
                error_mv=t.error,
                cost=t.cost,
                cost_slots=job.p.fixture.reset + 1,
            ),
        )
    require(
        information and information["linear_excluded"],
        "A linear-compatible branch cannot be refused",
    )
    if not information["upper_attainable"]:
        return dict(
            status="unresolved",
            observation=information,
            reason="The measurement rules out the upper core. The separate lag bounds may be loose.",
        )
    if not ordered(job):
        require(max(x) <= curve[-1][0], "Insufficient tested range")
        return dict(
            status="counterexample",
            observation=information,
            failed_profile_ma=x,
            attained_mv=readings,
            reason="The measured curve contradicts the proposed ringing schedule. Other schedules remain open.",
        )
    block = obstruction(job, curve, failed)
    end = curve[-1][0]
    above = (end // job.unit + 1) * job.unit
    steep = max(information["continuation_ohm"], (job.level + 1) / (above - end))
    return dict(
        status="counterexample",
        observation=information,
        obstruction=dict(**block, upper_units=failed, continuation_ohm=steep),
        reason="A compatible convex loss prevents every schedule within this brief.",
    )


def evaluate(spec, ask, menu, proof, report):
    choices, exclusions, count = prepare(spec, ask, menu)
    fields(proof, ("core", "portfolio"))
    base = dict(
        scope=SCOPE,
        unit=menu["unit"],
        excluded=exclusions,
        request=None,
        slots_per_test=spec["fixture"]["reset_slots"] + 1,
        available_tests=[t.name for t in choices],
        max_tests=count,
    )
    if proof["core"] is None:
        require(proof["portfolio"] is None and report is None, "Unpriced plan cannot collect data")
        return plain(
            dict(
                **base,
                status="unresolved",
                reason="No compatible simultaneous upper impulse was certified. Use the general trace analysis.",
            )
        )
    job = machine(spec, ask, proof["core"])
    original = check_trace(spec, proof["core"]["trace"])
    tests, bounds = defend(job, choices, count, proof["portfolio"])
    parent = sha([FORMAT, spec, ask, menu, proof])
    out = dict(
        **base,
        **bounds,
        plan_id=parent,
        original_linear=original["status"],
        linear_kernel_ohm=job.h,
        charge_pc=sum(job.p.load) * job.p.period,
        spent=0,
        spent_slots=0,
        remaining=menu["budget"],
        remaining_slots=job.p.fixture.budget,
    )
    if any("acquired" in history for history in spec["history"]):
        out["evidence_scope"] = (
            "Conditional on the submitted reduced impulse intervals. Replay the original waveform files to check the reduction."
        )
    if bounds["minimum_credits"] is None or bounds["minimum_credits"] > menu["budget"]:
        require(report is None, "No authorized portfolio")
        if bounds["minimum_credits"] is None:
            out.update(
                status="insufficient_menu",
                reason="No listed portfolio guarantees the brief within the slot allowance.",
            )
        else:
            out.update(
                status="over_budget",
                reason="The least sufficient plan exceeds the credit allowance.",
            )
        return plain(out)
    rows = read_rows(spec, report, parent, tests)
    if any("acquired" in row for row in rows):
        out["evidence_scope"] = (
            "Conditional on submitted slot intervals. Waveform validation requires the original raw manifests."
        )
    state = decide(job, tests, [], bounds["contingent_ma"])
    for j in range(1, len(rows) + 1):
        require(state["status"] == "request", "No test was issued after this stopping point")
        state = decide(job, tests, rows[:j], bounds["contingent_ma"])
    spent = cost(tests[: len(rows)])
    slots = len(rows) * (1 + job.p.fixture.reset)
    out.update(
        state,
        spent=spent,
        spent_slots=slots,
        remaining=menu["budget"] - spent,
        remaining_slots=job.p.fixture.budget - slots,
    )
    return plain(out)


def check(spec, ask, menu, document, *, report=None):
    fields(document, ("format", "question", "requirements", "menu", "reading", "proof", "result"))
    require(
        document["format"] == FORMAT
        and document["question"] == sha(spec)
        and document["requirements"] == sha(ask)
        and document["menu"] == sha(menu)
        and document["reading"] == (sha(report) if report is not None else None),
        "Different brief, evidence or permitted tests",
    )
    result = evaluate(spec, ask, menu, document["proof"], report)
    require(encode(result) == encode(document["result"]), "Modified decision or price")
    return result


def run(spec, ask, menu, *, report=None, previous=None):
    if previous is None:
        require(report is None, "Use the prior decision to attach a return")
        from .portfolio_search import plan

        proof = plan(spec, ask, menu)
    else:
        require(report is not None, "Use qualify-check for an existing plan")
        rows = items(report["readings"], 12)
        earlier = dict(report, readings=rows[:-1]) if len(rows) > 1 else None
        prev = check(spec, ask, menu, previous, report=earlier)
        require(prev["status"] == "request", "No outstanding purchase")
        proof = previous["proof"]
    return plain(
        dict(
            format=FORMAT,
            question=sha(spec),
            requirements=sha(ask),
            menu=sha(menu),
            reading=sha(report) if report is not None else None,
            proof=proof,
            result=evaluate(spec, ask, menu, proof, report),
        )
    )
