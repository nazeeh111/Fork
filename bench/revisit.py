"""Count follow-up acquisitions on the previously disclosed delayed-loss jobs.

Both controls use the same authorized prefixes and the same three-arm
simulation. Existing evidence is individually checked and charged. Saved
records contain a cover proof, the entire observation log and a final
decision digest. The verifier derives each intermediate decision anew.
"""

from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path

from fork import reassessment as policy
from fork.carryover import RETURNS
from fork.io import plain, q, read, require, sha, write
from tools.cases import ROOT

from .carryover_compare import ORDERS
from .carryover_orders import DEST, cases
from .carryover_score import simulate

SCORE = "ed9795274098ee7267fc640b0ecac8e2c0f7d32a58e7b49412c0b713598b42e3"
FIXTURE = ROOT / "research/revisit-fixture.json"
PLAN = ROOT / "research/revisit-plan.json"


def enumerate_cover(z):
    """A separate subset control using the published coverage incidence."""
    if z["status"] == "verified":
        return 0
    if "minimum_cost" not in z:
        return None
    covered = list(z["covers"].values())
    universe = set(z.get("unresolved_slots", []))
    # With insufficient tests the missing targets may be absent from all sets.
    if z["status"] == "insufficient_menu":
        universe.update(z["uncovered_slots"])
    universe.update(v for s in covered for v in s)
    for n in range(len(covered) + 1):
        for choice in combinations(covered, n):
            if set().union(*choice) >= universe:
                require(n == z["minimum_cost"], "Independent subset cost differs")
                return n
    require(z["minimum_cost"] is None, "A recorded cover is impossible")
    return "insufficient"


def trial(spec, prior, fixed, model):
    grant = dict(fixed, model=model)
    if model == "independent":
        del grant["retention"]
    inputs = {k: v for k, v in spec.items() if k != "probes"}
    return policy.prepare(**inputs, fixture=grant, prior=prior)


def simulate_read(rail, task, request):
    slot = int(request["id"].split("-")[1])
    x = task.xs[: slot - 1]
    require(0 < len(x) <= 15 and max(x) <= 35, "Proposed history exceeds the approved envelope")
    drives = [[*x, 10], [*x, 0], [*([0] * len(x)), 10]]
    require(
        drives == [list(map(q, row)) for row in request["arms_ma"]], "Different matched trajectory"
    )
    values = [simulate(rail, row, True)[-1] for row in drives]
    y = values[0] - values[1] - values[2]
    require(abs(y - round(y, 9)) < float(q(request["error_mv"])), "Inadequate numerical tolerance")
    return dict(
        id=request["id"], reference="Matched numerical prefix", contrast_mv=str(round(y, 9))
    )


def evaluate(key, data, prior, fixed, name, saved=None):
    task = trial(data, prior, fixed, name)
    if saved is None:
        from fork.reassessment_search import plan

        proof = plan(task)
    else:
        proof = saved["proof"]
    first = policy.document(task, proof, None)
    count = enumerate_cover(first["result"])
    if count == 0:
        low, _, service = policy.initial(task)
        require(
            policy.compatible(low, service) and first["result"]["status"] == "verified",
            "An immediate guarantee requires a compatible reference and a checked release",
        )
    profile = data["base"]["result"]["verified_profile_ma"]
    require(tuple(map(q, profile)) == task.xs, "Changed schedule")
    peak = max(simulate(key[0], profile, True))
    rows = []
    z = first["result"]
    while z["status"] == "request":
        rows.append(simulate_read(key[0], task, z["request"]))
        actual = dict(format=RETURNS, parent=z["plan_id"], readings=rows)
        z = policy.replay(task, proof, actual)
    verified = z["status"] == "verified"
    if verified:
        require(
            peak <= float(q(z["peak_bound_mv"])) + 1e-8 and z["verified_profile_ma"] == profile,
            "The matched-history result misses its target",
        )
    require(z["spent"] == len(rows) <= fixed["budget"], "Wrong additional invoice")
    old = prior["document"]["result"]
    require(old["spent"] == z["prior"]["spent"], "Missing earlier price")
    unsafe = peak > 17
    metrics = dict(
        n=1,
        listed_credits=old["spent"],
        listed_contrasts=old["contrasts"],
        guaranteed=int(type(count) is int),
        immediately_verified=int(count == 0),
        positive_price=int(type(count) is int and count > 0),
        no_guarantee=int(type(count) is not int),
        early_stops=int(type(count) is int and len(rows) < count),
        guaranteed_measurements=count if isinstance(count, int) else 0,
        additional=len(rows),
        additional_arms=3 * len(rows),
        unsafe=int(unsafe),
        verified=int(verified),
        false_release=int(verified and unsafe),
        withheld_good=int(not verified and not unsafe),
    )
    metrics["final_" + z["status"]] = 1
    entry = dict(
        proof=proof,
        initial=sha(first),
        independent_count=count,
        readings=rows,
        terminal=z["status"],
        final=sha(z),
        peak_mv=str(round(peak, 9)),
    )
    return entry, metrics


def run(folder, path, *, create=False):
    old = read(folder / "score.json")
    orders = read(folder / "orders.json")
    require(
        sha(old) == SCORE and sha(orders) == ORDERS and old["orders"] == ORDERS,
        "Expected the frozen decision and delayed response logs",
    )
    saved = None if create else read(path)
    grant = read(FIXTURE)
    groups = {
        name: {scope: Counter() for scope in ("all", "earlier_refusals")}
        for name in ("ordered", "independent")
    }
    records = {}
    for key, data in cases():
        if not data:
            continue
        outcome = old["records"][key]["delayed"]
        paid = outcome["acquisitions"]
        prior = dict(
            probes=data["probes"],
            document=paid[-1]["decision"] if paid else orders["records"][key],
            returns=paid[-1]["returns"] if paid else None,
        )
        require(
            prior["document"]["result"]["status"] == outcome["terminal"], "Changed prior verdict"
        )
        rows = {}
        for model, counters in groups.items():
            previous = None if create else saved["records"][key][model]
            row, metrics = evaluate(key, data, prior, grant, model, previous)
            require(row["peak_mv"] == outcome["peak_mv"], "Numerical outcome changed")
            rows[model] = row
            counters["all"].update(metrics)
            if outcome["terminal"] != "verified":
                counters["earlier_refusals"].update(metrics)
        records[key] = rows
        if create:
            print(
                key,
                outcome["terminal"],
                *(f"{k} {v['terminal']} {len(v['readings'])}" for k, v in rows.items()),
                flush=True,
            )
    require(
        len(records) == 61 and all(v["earlier_refusals"]["n"] == 55 for v in groups.values()),
        "A cohort changed",
    )
    result = plain(
        dict(
            format="fork.revisit-results/1",
            source=SCORE,
            plan=sha(read(PLAN)),
            fixture=sha(grant),
            records=records,
            summary=groups,
        )
    )
    if create:
        write(path, result)
    require(read(path) == result, "Different follow-up observations, invoices or decisions")
    print("Revisit", sha(result), result["summary"], flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=DEST)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    run(args.folder, args.save or DEST / "revisit.json", create=args.save is not None)
