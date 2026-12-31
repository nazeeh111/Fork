"""Post hoc follow-on when the earlier guarantee cannot settle a decision.

All saved actions must reproduce the existing guaranteed branches. Any
additional expense requires the explicit try_remaining extension, charged
against the unchanged limit. There is no point-error or validation claim.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork import reassessment
from fork.carryover import RETURNS
from fork.io import plain, q, read, require, sha, write
from tools.cases import ROOT

from .carryover_compare import ORDERS
from .carryover_orders import DEST, cases
from .carryover_score import simulate
from .revisit import FIXTURE, SCORE, simulate_read, trial

PREVIOUS = "f6389068ef3516ead10beb325d5a2104c7d6636f96ec831b8fb913600faaa2d7"
PLAN = ROOT / "research/opportunity-plan.json"


def play(key, task, before, expected=None):
    if expected is None:
        from fork.opportunity import assess
        from fork.reassessment_search import cover

        proof = dict(primary=before["proof"], continuations=[])

        def decision(returns):
            return assess(task, proof, returns, solve=cover)
    else:
        proof = expected["proof"]

        def decision(returns):
            return reassessment.replay(
                task,
                dict(primary=proof["primary"], continuations=proof["continuations"][:needed]),
                returns,
            )

    require(proof["primary"] == before["proof"], "Earlier guaranteed plan changed")
    rows = []
    history = []
    needed = 0
    returns = None
    while True:
        # The replay prefix contains just the lower bounds available at
        # this decision. No later outcome enters that calculation.
        if expected is not None:
            step = expected["states"][len(rows)]
            needed = step["bounds"]
        z = decision(returns)
        if expected is None:
            needed = len(proof["continuations"])
        history.append(
            dict(bounds=needed, status=z["status"], best=z.get("possible_minimum"), digest=sha(z))
        )
        if z["status"] != "request":
            break
        require(len(rows) < task.budget, "Budget exceeded")
        contrast = simulate_read(key[0], task, z["request"])
        rows.append(contrast)
        returns = dict(format=RETURNS, parent=z["plan_id"], readings=rows)
    require(
        needed == len(proof["continuations"]) and len(rows) == z["spent"],
        "Incorrect count or unused proof",
    )
    require(reassessment.replay(task, proof, returns) == z, "A complete replay must agree")
    earlier = before["readings"]
    require(rows[: len(earlier)] == earlier, "Changed earlier acquisitions")
    added = len(rows) - len(earlier)
    require(added == z["additional"], "Incorrect continuation cost")
    good = z["status"] == "verified"
    v = max(simulate(key[0], task.xs, True))
    if good:
        require(v <= float(q(z["peak_bound_mv"])) + 1e-8, "Bound violated in simulation")
    require(good or before["terminal"] != "verified", "Lost an earlier guarantee")
    record = dict(proof=proof, readings=rows, states=history, terminal=z["status"])
    count = dict(
        n=1,
        contrasts=len(rows),
        extra=added,
        extra_arms=3 * added,
        arms=3 * len(rows),
        resumed=int(bool(added)),
        new_passes=int(good and before["terminal"] != "verified"),
        verified=int(good),
        unsafe=int(v > 17),
        false_release=int(good and v > 17),
        withheld_good=int(not good and v <= 17),
    )
    count["terminal_" + z["status"]] = 1
    return record, count


def run(path, *, create=False):
    old = read(DEST / "score.json")
    orders = read(DEST / "orders.json")
    previous = read(DEST / "revisit.json")
    require(
        (sha(previous), sha(old), sha(orders)) == (PREVIOUS, SCORE, ORDERS), "Check prior records"
    )
    grant = dict(read(FIXTURE), try_remaining=True)
    saved = None if create else read(path)
    groups = {
        name: {k: Counter() for k in ("all", "earlier_refusals")}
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
        records[key] = {}
        for name, counts in groups.items():
            task = trial(data, prior, grant, name)
            before = previous["records"][key][name]
            expected = None if create else saved["records"][key][name]
            record, row = play(key, task, before, expected)
            records[key][name] = record
            counts["all"].update(row)
            if outcome["terminal"] != "verified":
                counts["earlier_refusals"].update(row)
            if create and row["extra"]:
                print(key, name, "extra", row["extra"], record["terminal"], flush=True)
    require(
        len(records) == 61 and all(v["earlier_refusals"]["n"] == 55 for v in groups.values()),
        "Cohort mismatch",
    )
    data = plain(
        dict(
            format="fork.opportunity-results/1",
            source=PREVIOUS,
            plan=sha(read(PLAN)),
            fixture=sha(grant),
            records=records,
            summary=groups,
        )
    )
    if create:
        write(path, data)
    require(read(path) == data, "The post hoc decisions or costs differ")
    print("Opportunity", sha(data), data["summary"], flush=True)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    run(args.save or DEST / "opportunity.json", create=args.save is not None)
