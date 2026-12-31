"""Compile two executable world models from an independently checked receipt."""

from __future__ import annotations

import csv
import io

from . import carryover, reassessment
from .io import Q, encode, plain, q, require, sha
from .poly import evaluate
from .predict import records, simulate, simulator
from .retention import difference, exposure, positive_point, score


def bank(prefixes, levels, band, limits):
    """An explicit monotone extension of a finite isotone response table.

    At each nonzero level i, a bank of clipped ramps suppresses its value at
    EVERY lower site. For any separating retention the prefix polynomials of
    i and that site give the two ramp endpoints. Coalesce redundant ramps.
    """
    series = [exposure(prefix, band) for prefix in prefixes]
    terms = []
    a, b = limits
    for i, amount in enumerate(levels):
        if amount == 0:
            continue
        ramps = set()
        for j, low in enumerate(levels):
            if low >= amount:
                continue
            r = positive_point(difference(series[i], series[j]), a, b)
            require(r is not None, "No separating retention for unequal response levels")
            bottom, top = evaluate(series[j], r), evaluate(series[i], r)
            require(bottom < top, "Missing separation")
            ramps.add((r, bottom, top))
        require(ramps, "A positive site needs a lower origin")
        terms.append((amount, sorted(ramps)))
    return dict(kind="ordered", terms=terms)


def matched(task, fixture, returns, alternative, band):
    names = {t.name: i for i, t in task.offers}
    boxes = task.prior
    if returns:
        for row in returns["readings"]:
            i = names[row["id"]]
            test = task.test(i)
            y = q(row["contrast_mv"])
            boxes = (*boxes, (i, (y - test.error) / test.read, (y + test.error) / test.read))
    low, high = task.extrema(boxes)
    adverse = tuple(map(q, alternative["excess_ohm"]))
    require(
        reassessment.compatible(adverse, high)
        and all(x <= y for x, y in zip(low, adverse, strict=True)),
        "Counterexample misses an acquired constraint",
    )

    def compile_law(levels):
        if task.model == "independent":
            return dict(kind="independent", sites=list(zip(task.prefixes, levels, strict=True)))
        return bank(task.prefixes, levels, band, tuple(map(q, fixture["retention"])))

    sites = [(task.prefixes[i], a, b) for i, a, b in boxes]
    return compile_law(low), compile_law(adverse), sites


def scalar_laws(job, doc, returns, alternative):
    spectrum = tuple(tuple(map(q, a)) for a in alternative["retention_mass"])
    adverse = tuple(tuple(map(q, a)) for a in alternative["stress_to_ohm"])
    plan = doc["proof"]["plan"]
    tests = job.rig.probes(plan["steps"]) if job.rig else job.tests(job.mask(plan["tests"] or []))
    rows = returns["readings"] if returns else []
    boxes = carryover.intervals(tests[: len(rows)], [q(r["contrast_mv"]) for r in rows])
    levels = [(score(p, spectrum), low) for p, low, _ in boxes]
    states = {s for s, _ in levels} | {score(p, spectrum) for p in job.exposures}
    lower = [(s, max(v for t, v in levels if t <= s)) for s in sorted(states)]
    sites = [
        ((), Q(0), Q(0)),
        *((t.prefix, a, b) for t, (_, a, b) in zip(tests, boxes[1:], strict=False)),
    ]

    def law(curve):
        return dict(kind="mixture", modes=spectrum, curve=curve)

    return law(lower), law(adverse), sites


def build(spec, ask, base, setup, decision, *, menu=None, report=None, returns=None, prior=None):
    """Replay external data first. The exported model is a consequence, never evidence."""
    kw = dict(menu=menu, report=report)
    kind = decision["format"]
    band = q(ask["linear_through_ma"])
    if kind == reassessment.FORMAT:
        kw.update(prior=prior)
        module = reassessment
    else:
        require(kind == carryover.FORMAT and prior is None, "Check the decision family")
        module = carryover
    z = module.check(spec, ask, base, setup, decision, **kw, returns=returns)
    require("alternative" in z, "This decision supplies no failure witness")
    alt = z["alternative"]
    task = module.prepare(spec, ask, base, setup, **kw)
    if module is reassessment:
        lower, adverse, sites = matched(task, setup, returns, alt, band)
    else:
        lower, adverse, sites = scalar_laws(task, decision, returns, alt)
    for law in (lower, adverse):
        run = simulator(law, band)
        for prefix, lo, hi in sites:
            response = tuple(run((*prefix, Q(0))))[-1]
            require(lo <= response <= hi, "An executable law misses a paid contrast")
    pair = plain(
        dict(
            format="fork.history-pair/1",
            decision=sha(decision),
            source=z["source"],
            slot_ns=spec["slot_ns"],
            linear_through_ma=band,
            profile_ma=z["profile_ma"],
            limit_mv=z["limit_mv"],
            cold=z["cold_contact"],
            lower=lower,
            adverse=adverse,
            observations=[dict(prefix_ma=x, interval_ohm=[lo, hi]) for x, lo, hi in sites],
            scope="Two compatible synthetic explanations. Predictions on other inputs are extrapolations. No hardware operation or release.",
        )
    )
    _, first, second = simulate(pair)
    limit = q(z["limit_mv"])
    require(
        second == tuple(map(q, alt["drop_mv"])) and second[alt["slot"] - 1] > limit,
        "The executable counterexample does not reproduce the reported failure",
    )
    pair.update(disagree_on_claim=max(first) <= limit, breach_slot=alt["slot"])
    require(len(encode(pair)) <= 24000000, "Reduce the size of the history for export")
    return pair


def outputs(pair):
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows(records(pair))
    return {"models.json": pair, "predictions.csv": text.getvalue().encode()}
