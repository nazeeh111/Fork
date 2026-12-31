"""Small proof replay usable from a stripped CPU distribution."""

from __future__ import annotations

from fork import check_carryover, check_revisit
from fork.io import q, require


def explain(get, *, verbose=True):
    cases = get("certificates")
    spec = get("spec")
    ask = get("requirements")
    cold = get("cold")
    report = get("cold-reading")
    menu = get("probes")
    price = check_carryover(spec, ask, cold, menu, cases["probes"], report=report)
    prefix = check_carryover(spec, ask, cold, get("fixture"), cases["fixture"], report=report)
    require(
        price["minimum_cost"] == 3
        and price["tests"] == ["short", "train"]
        and len(price["challenge"]["alternative"]["retention_mass"]) == 2,
        "Different two-mode result",
    )
    require(
        q(prefix["minimum_cost"]) == 16000
        and q(prefix["charge_lower_bound"]["max_charge_pc"]) == 15800,
        "Different charge optimum",
    )
    prior = dict(probes=menu, document=get("memory-decision"), returns=get("memory"))
    for key, cost in [("revisit", 1), ("independent", 3), ("followup", 1), ("favorable", None)]:
        z = check_revisit(
            spec,
            ask,
            cold,
            get(key),
            cases[key],
            report=report,
            prior=prior if key == "followup" else None,
        )
        require(z.get("minimum_cost") == cost and z["status"] == "request", "Changed prefix price")
        if key == "favorable":
            require(
                z["possible_minimum"] == 1 and z["phase"] == "opportunity",
                "Check conditional price",
            )
    for k, status in [("matched-low", "verified"), ("matched-high", "counterexample")]:
        z = check_revisit(
            spec, ask, cold, get("followup"), cases[k], report=report, prior=prior, returns=get(k)
        )
        require(z["status"] == status and z["spent"] == 1, "Wrong matched experiment verdict")
    from fork.witness import build

    pair = build(
        spec, ask, cold, menu, get("memory-decision"), report=report, returns=get("memory")
    )
    require(pair == get("pair") and pair["disagree_on_claim"], "Different executable histories")
    if verbose:
        print("HISTORY  /  synthetic   ·   3.5 mV ceiling")
        print("  A 3 mV cold pass can fail on pulse four. Two decays evade both cheap tests.")
        print("  Use short then train for 3 credits. A separate fixture needs 16,000 pC.")
        print("  After a high reading, reproduce the first three slots and sense at 1 mA.")
        print("  A low contrast verifies the profile. A high contrast leaves a possible breach.")
