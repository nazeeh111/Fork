"""Check the whole cost versus delay curve for the same fixed job.

Endpoints certify intervals by inclusion of the admissible schedules.
The two hypothetical best-case instruments are diagnostics only.
"""

from __future__ import annotations

from dataclasses import replace

from .io import Q, encode, fields, items, plain, require, sha
from .portfolio import defend, machine, obstruction, ordered, prepare, program, sufficient

FORMAT = "fork.delay-cost/1"


def limits(job, choices, count):
    achievable = max((o.low for o in choices), default=job.knee) if count else job.knee
    return dict(perfect=max(job.knee, achievable), linear=job.cap)


def line(job, peak):
    return ((Q(0), Q(0)), (peak, job.h[0] * peak))


def best_case(job, peak, evidence):
    fields(evidence, ("schedule_ma", "block"))
    curve = line(job, peak)
    if evidence["schedule_ma"] is not None:
        require(evidence["block"] is None, "Unexpected obstruction")
        volts = sufficient(job, curve, evidence["schedule_ma"])
        return dict(feasible=True, exposure_ma=peak, peak_mv=max(volts))
    if ordered(job):
        failure = obstruction(job, curve, evidence["block"])
    else:
        from .calendar import verify_empty

        failure = dict(integer_cut=verify_empty(program(job, curve), evidence["block"]))
    return dict(feasible=False, exposure_ma=peak, obstruction=failure)


def compare(a, b):
    return a is None or (b is not None and b <= a)


def evaluate(spec, ask, menu, proof):
    options, _, count = prepare(spec, ask, menu)
    fields(proof, ("core", "ends", "controls"))
    if proof["core"] is None:
        require(proof["ends"] == [] and proof["controls"] == [], "Unproved trade-off")
        return dict(status="unresolved", reason="A simultaneous upper impulse is missing.")
    job = machine(spec, ask, proof["core"])
    spans = []
    last = -1
    for end in items(proof["ends"], job.n):
        fields(end, ("delay", "portfolio"))
        d = end["delay"]
        require(type(d) is int and last < d < job.n, "Invalid delay point")
        _, v = defend(replace(job, delay=d), options, count, end["portfolio"])
        price = v["minimum_credits"]
        if last < 0 or spans[-1]["minimum_credits"] != price:
            require(d == last + 1, "Missing a possible price breakpoint")
            if spans:
                require(
                    compare(spans[-1]["minimum_credits"], price), "Price increased with freedom"
                )
            spans.append(
                dict(
                    first=d,
                    last=d,
                    minimum_credits=price,
                    tests=v["tests"],
                    fits_budget=price is not None and price <= menu["budget"],
                )
            )
        else:
            spans[-1]["last"] = d
        last = d
    require(last == job.n - 1, "Incomplete delay curve")
    by_delay = {i: r for r in spans for i in range(r["first"], r["last"] + 1)}
    controls = []
    peaks = limits(job, options, count)
    delays = sorted({job.delay, job.n - 1})
    require(len(items(proof["controls"], 2)) == len(delays), "Missing diagnostic")
    for d, control in zip(delays, proof["controls"], strict=True):
        fields(control, ("delay", "perfect", "linear"))
        require(
            type(control["delay"]) is int and control["delay"] == d, "Wrong diagnostic deadline"
        )
        row = {k: best_case(replace(job, delay=d), peak, control[k]) for k, peak in peaks.items()}
        require(not row["perfect"]["feasible"] or row["linear"]["feasible"], "Invalid relaxation")
        cost = by_delay[d]["minimum_credits"]
        if cost is not None:
            require(row["perfect"]["feasible"], "Incompatible frontier proof")
        reason = (
            "budget"
            if cost is not None and cost > menu["budget"]
            else "available"
            if cost is not None
            else "linear_core"
            if not row["linear"]["feasible"]
            else "exposure"
            if not row["perfect"]["feasible"]
            else "instrument_choices"
        )
        controls.append(dict(delay=d, limiting_factor=reason, **row))
    return plain(
        dict(
            status="analyzed",
            unit=menu["unit"],
            submitted_delay=job.delay,
            budget=menu["budget"],
            ranges=spans,
            diagnostics=controls,
            first_within_budget=next((r["first"] for r in spans if r["fits_budget"]), None),
            finish_slot=job.n,
            proof_points=len(proof["ends"]),
            scope="Counterfactual delay allowances. Fixed completion slot and charge. No measurement request or authorization.",
        )
    )


def check(spec, ask, menu, document):
    fields(document, ("format", "inputs", "proof", "result"))
    require(
        document["format"] == FORMAT and document["inputs"] == sha([spec, ask, menu]),
        "Different pilot, timing or instrument contract",
    )
    z = evaluate(spec, ask, menu, document["proof"])
    require(encode(z) == encode(document["result"]), "Modified price or deadline")
    return z


def run(spec, ask, menu):
    from .portfolio_search import contacts, optimize, try_curve

    options, _, count = prepare(spec, ask, menu)
    core = contacts(spec)
    proof = dict(core=core, ends=[], controls=[])
    if core:
        job = machine(spec, ask, core)
        evaluated = {}

        def visit(d):
            if d not in evaluated:
                target = replace(job, delay=d)
                p = optimize(target, options, count)
                _, summary = defend(target, options, count, p)
                evaluated[d] = (p, summary["minimum_credits"])
            return evaluated[d][1]

        def split(a, b):
            pa, pb = visit(a), visit(b)
            if a + 1 < b and pa != pb:
                mid = (a + b) // 2
                split(a, mid)
                split(mid, b)

        split(0, job.n - 1)
        keys = sorted(evaluated)
        for j, d in enumerate(keys):
            # The first and last proof of a constant price suffice.
            if 0 < j < len(keys) - 1 and visit(keys[j - 1]) == visit(d) == visit(keys[j + 1]):
                continue
            proof["ends"].append(dict(delay=d, portfolio=evaluated[d][0]))
        for d in sorted({job.delay, job.n - 1}):
            entry = dict(delay=d)
            for name, peak in limits(job, options, count).items():
                target = replace(job, delay=d)
                x, failed = try_curve(target, line(target, peak))
                entry[name] = dict(schedule_ma=x, block=failed)
            proof["controls"].append(entry)
    proof = plain(proof)
    return dict(
        format=FORMAT,
        inputs=sha([spec, ask, menu]),
        proof=proof,
        result=evaluate(spec, ask, menu, proof),
    )
