"""Translate a desired decision guarantee into two asymmetric separation tasks."""

from __future__ import annotations

from .io import encode, fields, plain, q, require, sha
from .step import Step, check_plan

DETECT = "detect"
ACCEPT = "accept"


def shifted(spec, goal):
    c = Step(spec)
    require(
        goal in (DETECT, ACCEPT) and c.guard > 2 * c.error,
        "Use a known direction and margin greater than twice the endpoint error",
    )
    half = c.guard / 2
    threshold = q(spec["minimum_mv"]) + (-half if goal == DETECT else half)
    return plain(dict(spec, minimum_mv=threshold, guard_mv=half))


def needed(outcome, step):
    if outcome["status"] in (
        "pass_margin_impossible",
        "failure_margin_impossible",
        "both_margins_impossible",
    ):
        return True
    for row in outcome["comparisons"]:
        if row["step"] == step:
            return {"separates": True, "overlap": False, "unresolved": None}[row["status"]]
    return None


def combine(c, det, acc):
    if c.h < 0:
        return dict(status="inconsistent", minimum=None, step=None)
    if det["minimum"] == 0 and acc["minimum"] == 0:
        return dict(status="no_test", minimum=0, step=None)
    incomplete = False
    for j in c.allowed:
        x, y = needed(det, j), needed(acc, j)
        if x and y:
            if incomplete:
                break
            k = c.actions[j]["cost"]
            return dict(
                status="request" if k <= c.budget else "over_budget",
                minimum=k,
                step=j if k <= c.budget else None,
            )
        if False not in (x, y):
            incomplete = True
    return dict(status="unresolved" if incomplete else "indistinguishable", minimum=None, step=None)


def report(spec, proof):
    fields(proof, (DETECT, ACCEPT))
    c = Step(spec)
    solutions = {goal: check_plan(shifted(spec, goal), proof[goal]) for goal in (DETECT, ACCEPT)}
    joint = combine(c, solutions[DETECT], solutions[ACCEPT])
    return dict(
        question=sha(spec),
        **{k: {z: v[z] for z in ("step", "minimum", "status")} for k, v in solutions.items()},
        both=joint,
        guard_mv=str(c.guard),
        scope="One sample. Detect every failure at least the guard below the floor. Accept every pass at least the guard above it. Use the original unshifted question for the endpoint certificate. No hardware authorization.",
    )


def choose(spec):
    from .pulse import plan

    proof = {goal: plan(shifted(spec, goal)) for goal in (DETECT, ACCEPT)}
    return dict(format="fork.pulse-decision/1", proof=proof, result=report(spec, proof))


def verify(spec, document):
    fields(document, ("format", "proof", "result"))
    require(document["format"] == "fork.pulse-decision/1", "Unsupported decision profile")
    result = report(spec, document["proof"])
    require(encode(document["result"]) == encode(result), "One-sided promise changed")
    return result


def triage(spec, result):
    """Exploratory policy. The last branch carries no margin guarantee."""
    c = Step(spec)
    for k in ("both", DETECT, ACCEPT):
        if j := result[k]["step"]:
            return j, k
    feasible = [j for j in c.allowed if c.actions[j]["cost"] <= c.budget]
    return (max(feasible), "latest") if feasible and c.h >= 0 else (0, "none")
