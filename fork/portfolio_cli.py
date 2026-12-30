"""Operator handoff for a priced menu. Never send an instrument command."""

from __future__ import annotations

from .io import q
from .portfolio import READINGS
from .spectral import up
from .trace_files import decimal


def summary(spec, result):
    rows = [f"{result['status'].upper()}    {spec['id']}  ·  {spec['source']}  ·  reset tests"]

    def amount(n, unit):
        singular = {
            "credits": "credit",
            "slots": "slot",
            "proof nodes": "proof node",
            "sets of tests": "set of tests",
            "case proofs": "case proof",
        }
        return f"{n} {singular.get(unit, unit) if n == 1 else unit}"

    price = result.get("minimum_credits")
    if price is not None:
        rows.append(
            f"Minimum worst-case cost    {amount(price, result['unit'])}   ·   "
            + (" then ".join(result["tests"]) or "no measurement needed")
        )
    if "covered_subsets" in result:
        rows.append(
            f"Ruled out    {amount(result['covered_subsets'], 'sets of tests')}   ·   "
            f"{amount(len(result['opponents']), 'case proofs')}"
        )
        for w in result["opponents"][:3]:
            names = " + ".join(w["tests"]) or "no tests"
            if "integer_cut" in w:
                rows.append(
                    f"  {names}    no feasible schedule on the grid ({amount(w['integer_cut']['nodes'], 'proof nodes')})"
                )
                continue
            rows.append(
                f"  {names}    at most {decimal(w['at_most_pc'])} pC by slot {w['slot']}"
                f" with {decimal(w['required_pc'])} pC due"
            )
    if result["excluded"]:
        rows.append("Excluded    " + ", ".join(f"{k} ({v})" for k, v in result["excluded"].items()))
    if "spent" in result:
        rows.append(
            f"Spent    {amount(result['spent'], result['unit'])} and {amount(result['spent_slots'], 'slots')}"
            f"   ·   remaining {amount(result['remaining'], result['unit'])} and {amount(result['remaining_slots'], 'slots')}"
        )
    if result.get("reason"):
        rows.append(result["reason"])
    if result.get("observation") and result["observation"]["linear_excluded"]:
        rows.append("No compatible linear-only response explains these readings.")
    if result.get("obstruction"):
        w = result["obstruction"]
        rows.append(
            f"Opponent    {decimal(w['at_most_pc'])} of {decimal(w['required_pc'])} pC "
            f"possible by slot {w['slot']}"
        )
    test = result.get("request")
    if test:
        rows.append(
            f"Next    {test['id']}   ·   {decimal(test['command_ma'])} mA from rest"
            f"   ·   {amount(test['cost'], result['unit'])}, {amount(test['cost_slots'], 'slots')} including reset"
        )
        rows.append(
            f"Meter limits    ±{decimal(test['readback_error_ma'])} mA, "
            f"±{decimal(test['error_mv'])} mV    ·    delivery ±{decimal(test['delivery_ma'])} mA"
        )
    elif result.get("verified_profile_ma"):
        rows.append(
            "Verified schedule in mA    " + "  ".join(map(decimal, result["verified_profile_ma"]))
        )
        rows.append(
            "Worst slot mean    at most " + decimal(up(q(result["peak_bound_mv"]), 100000)) + " mV"
        )
    rows.append(
        "Assumes a stationary passive core and convex excess drop. Slot means only. No device control."
    )
    return rows


def handoff(result, report):
    out = {}
    if result.get("request"):
        request = result["request"]
        out["request.json"] = dict(**request, parent=result["plan_id"])
        out["return-template.json"] = dict(
            format=report["format"] if report else READINGS,
            parent=result["plan_id"],
            readings=[
                *(report["readings"] if report else []),
                dict(id=request["id"], readback_ma=None, drop_mv=None, reference=""),
            ],
        )
    return out
