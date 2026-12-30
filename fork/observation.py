"""Advisory ranking and append-only updates for exact shape certificates."""

from __future__ import annotations

from .io import Q, fields, items, label, plain, q, require, sha, words
from .policy import select_empirical
from .shape import parse, solve
from .shape_check import check


def advise(spec, prior):
    """Estimate the chance of a conditional decision, keeping it outside the proof.

    Utility is the fraction of a matched development bank which leads to
    either definite verdict, minus a supplied penalty per paid credit.
    Only one pilot and preceding reference can be used as query features.
    """
    c = parse(spec)
    fields(prior, ("format", "reference", "reference_uv", "penalty", "profiles"))
    require(prior["format"] == "fork.shape-prior/1", "Unsupported prior")
    words(prior["reference"])
    require(
        len(c.readings) == 2 and spec["unit"] == "uV" and c.readings[1].t == 1,
        "Supply one indexed pilot in microvolts",
    )
    pilot = c.readings[1]
    require(
        c.instrument == c.error == pilot.e
        and c.end <= 256
        and all(v.denominator == 1 for v in (c.error, c.end, c.ceiling, pilot.v)),
        "Integer microvolts, index horizon at most 256 and common tolerance required",
    )
    ref = prior["reference_uv"]
    require(type(ref) is int, "Reference must be in integer microvolts")
    penalty = q(prior["penalty"])
    require(penalty >= 0, "Negative test penalty")
    weight = {}
    drops = {}
    for row in items(prior["profiles"], 512):
        fields(row, ("id", "reference_uv", "drops_uv"))
        k = label(row["id"])
        series = items(row["drops_uv"], 255)
        require(
            k not in drops
            and len(series) == c.end - 1
            and all(type(x) is int for x in [row["reference_uv"], *series]),
            "Use unique integer profiles ending immediately before the target",
        )
        drops[k] = series
        weight[k] = abs(ref - row["reference_uv"]) + 5 * abs(pilot.v - series[0])
    keys = sorted(weight, key=lambda k: (weight[k], k))[:12]
    n = len(keys)
    permitted = [a for a in c.menu if a.allowed and a.cost <= c.budget]
    require(all(a.time.denominator == 1 for a in permitted), "Prior only supports indexed actions")
    base = solve(spec)
    price = {int(a.time): a.cost for a in permitted}
    hits = {"0": n if base["result"]["status"] in ("verified", "falsified") else 0}
    if price and base["result"]["status"] == "ambiguous":
        _, hits = select_empirical(
            int(pilot.v),
            int(c.ceiling),
            int(c.error),
            int(c.end),
            list(price),
            [drops[k] for k in keys],
        )
    scores = {j: Q(count, n) - penalty * price.get(int(j), 0) for j, count in hits.items()}
    chosen = max(hits, key=lambda j: (scores[j], -price.get(int(j), 0), -int(j)))
    return plain(
        dict(
            format="fork.shape-advice/1",
            question=sha(spec),
            prior=sha(prior),
            status=base["result"]["status"],
            checked_plan=base["result"]["plan"],
            neighbors=keys,
            forecast_hits=hits,
            expected_utility=scores,
            forecast_yield=Q(hits[chosen], n),
            at=int(chosen) or None,
            cost=price.get(int(chosen), 0),
            unit="credits",
            scope="Estimated certificate yield under rescaled profiles. No imputed value enters the proof. Free decision uses the pilot alone.",
        )
    )


def transition(spec, certificate, sample):
    """Consume one supplied observation. No equipment commands are executed."""
    current = check(spec, certificate)
    require(
        current["status"] != "inconsistent",
        "Review conflicting evidence before acquiring another sample",
    )
    c = parse(spec)
    fields(sample, ("format", "parent", "at", "value", "reference"), ("approval",))
    require(
        sample["format"] == "fork.shape-observation/1" and sample["parent"] == sha(certificate),
        "Expected a certificate-bound observation",
    )
    words(sample["reference"])
    t = q(sample["at"])
    a = next((a for a in c.menu if a.time == t), None)
    require(
        a is not None and a.allowed and a.cost <= c.budget, "Not an affordable permitted action"
    )
    child = dict(
        spec,
        history=[
            *spec["history"],
            dict(at=sample["at"], value=sample["value"], error=str(c.instrument), cost=a.cost),
        ],
        budget=c.budget - a.cost,
        actions=[d for d in spec["actions"] if q(d["at"]) > t],
    )
    if spec["source"] == "permissioned":
        require("approval" in sample, "Missing permission for the new observation")
        child["approval"] = sample["approval"]
    else:
        require("approval" not in sample, "Mixed data sources")
    return dict(
        format="fork.shape-update/1",
        observation=sha(sample),
        parent=sha(certificate),
        spent=a.cost,
        spec=child,
    )


def advance(spec, certificate, sample):
    x = transition(spec, certificate, sample)
    return {**x, "certificate": solve(x["spec"])}


def verify_update(spec, certificate, sample, child):
    """Rebuild the question, then check any matching proof without optimizing."""
    # The single update operation is deterministic. Verify the stored inputs
    # explicitly and accept another valid pair of endpoint witnesses.
    fields(child, ("format", "observation", "parent", "spent", "spec", "certificate"))
    expected = transition(spec, certificate, sample)
    require(sha({k: child[k] for k in expected}) == sha(expected), "Different paid update")
    return check(child["spec"], child["certificate"])
