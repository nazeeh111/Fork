"""Generate a complete, reproducible two-replica transcript for the CLI guide."""

from __future__ import annotations

from copy import deepcopy

from fork.io import plain, q, require
from fork.predict import key

from .challenge import A, B, responses
from .panel import assess
from .returns import template, update

BASIS = "Network C simulated replicas"


def reports(records, pair):
    query = dict(basis=BASIS, costs={A: 1, B: 1}, slack_mohm=50, spread_mohm=2, budget=7)
    plan = assess(records, **query)
    require(
        plan["source"] == "synthetic" and len(plan["proposed"]) == 7, "Unexpected two-replica plan"
    )
    received = template(plan)
    challenge = deepcopy(received)
    for i, (trial, lo, hi) in enumerate(
        zip(plan["proposed"], received["readings"], challenge["readings"], strict=True)
    ):
        first, second = responses(pair, trial["job"], key(tuple(map(q, trial["prefix_ma"]))))
        u, e = q(trial["read_ma"]), q(trial["contrast_error_mv"])
        y = first * u + e
        other = max(y, second * u - e)
        require(
            abs(second * u - other) <= e and (y != other) == (i == 6),
            "Proposed script does not distinguish exactly at the end",
        )
        lo.update(reference="Counterfactual simulation", contrast_mv=str(y))
        hi.update(reference="Counterfactual simulation", contrast_mv=str(other))
    borderline = deepcopy(challenge)
    borderline["readings"][-1]["contrast_mv"] = "0.025"
    borderline["readings"][-1]["reference"] = "Separate sensitivity scenario"
    data = {
        "six.json": dict(received, readings=received["readings"][:-1]),
        "low.json": received,
        "borderline.json": borderline,
        "high.json": challenge,
    }
    for name, expected in zip(
        data, ("incomplete", "covered", "still_exposed", "contact_failure"), strict=True
    ):
        result = update(records, plan, data[name], **query)
        require(result["status"] == expected, "Unexpected decision on a simulated panel")
    return plain(data)
