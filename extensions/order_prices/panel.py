"""Price a group of verified releases supplied by the operator.

All selected contrasts are hypothetical. There is no instrument command.
Each job has its own unused slots, remaining count, read accuracy and price.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

from extensions.order_margin.audit import load_case
from fork.io import encode, label, natural, plain, read, require, words, write
from fork.predict import key
from fork.retention import difference, exposure, positive_point

from .returns import evaluate, template
from .transfer import History, Site, above, after, covers, milliohms, optimum, parse, state

FORMAT = "fork.repeat-panel/1"
LIMIT = 150000
SCOPE = (
    "Advisory. Same clock, reset and response contract within the group. "
    "Preserves each earlier headroom requirement for every compatible ordered reference. "
    "Error applies to the calibrated difference of all three means. "
    "No permission, acquisition or release. A contrast uses three separate resets."
)


def prepare(records):
    """Return product-order data and the minimum feasible reference spread."""
    require(records, "Supply at least one verified job")
    first = next(iter(records.values()))
    if first.task.origin == "permissioned":
        require(
            len({r.task.identity for r in records.values()}) == len(records),
            "A permissioned job cannot supply its quota under multiple labels",
        )
    signature = (first.task.period, first.band, first.retention, first.task.origin)
    boxes = defaultdict(list)
    active = defaultdict(list)
    for name, r in sorted(records.items()):
        label(name)
        require(
            signature == (r.task.period, r.band, r.retention, r.task.origin),
            "Jobs need the same clock, linear band, retention range and source type",
        )
        for i, lo, hi in r.boxes:
            boxes[key(r.task.prefixes[i])].append((lo, hi, name))
        for i in range(len(r.task.slots)):
            active[key(r.task.prefixes[i])].append((name, i))

    @cache
    def poly(p):
        return exposure(p, first.band)

    direct = {p: min((hi, k) for _, hi, k in values) for p, values in boxes.items()}
    common = {}
    wall = 0
    reason = None
    for p in sorted(set(active) | set(boxes)):
        candidates = [
            (hi, k, u)
            for u, (hi, k) in direct.items()
            if positive_point(difference(poly(p), poly(u)), *first.retention) is None
        ]
        require(candidates, "Missing an upper certificate")
        high, owner, anchor = min(candidates)
        common[p] = high
        for low, _, source in boxes.get(p, []):
            if low - high > wall:
                wall = low - high
                reason = dict(
                    lower_job=source,
                    lower_prefix_ma=p,
                    lower_ohm=low,
                    upper_job=owner,
                    upper_prefix_ma=anchor,
                    upper_ohm=high,
                )
    groups = []
    for p, members in sorted(active.items()):
        rows = []
        for name, i in members:
            r = records[name]
            t = r.task
            bound = min((hi for _, hi, k in boxes.get(p, []) if name == k), default=None)
            index = t.slots[i]
            eligible = i not in r.bought and any(a == i for a, _ in t.offers)
            rows.append(Site(name, index, t.caps[i], r.upper[i], bound, eligible, t.xs[index - 1]))
        groups.append(
            History("panel", p, common[p], direct[p][0] if p in direct else None, tuple(rows))
        )
    return groups, wall, reason


def menus(groups, records, costs, d, s):
    """Only unused matches with the exact approved read/error and command limits."""
    for group in groups:
        top, upper, needs, _ = state(group, d, s)
        tests = {}
        for a in group.members:
            if a.offered:
                record = records[a.job]
                t = record.task
                p = t.test(t.slots.index(a.slot))
                tests[a.job] = (top[a.job] + 2 * p.error / p.read, costs[a.job])
        yield group, top, upper, needs, tests


def possible(needs, tests, s):
    """Every sufficient set contains at least one of these options."""
    if not needs:
        return [(0, ())]
    found = set()
    for j in tests:
        must = [k for k, b in needs.items() if not covers(j, k, b, tests, s)]
        if all(covers(k, k, needs[k], tests, s) for k in must):
            found.add(tuple(sorted(set([j, *must]))))
    return sorted((sum(tests[k][1] for k in keys), keys) for keys in found)


def allocate(blocks, remaining, s, *, limit=LIMIT):
    """Exact prices under count quotas. Return uncertainty on search exhaustion."""
    cheapest = [optimum(need, tests, s) for need, tests in blocks]
    if any(c is None for c, _ in cheapest):
        return dict(
            status="insufficient_menu",
            cost=None,
            uncovered=[
                [i, k]
                for i, (need, tests) in enumerate(blocks)
                for k, b in need.items()
                if not any(covers(j, k, b, tests, s) for j in tests)
            ],
        )
    low = sum(c for c, _ in cheapest)
    count = Counter(j for _, items in cheapest for j in items)
    if all(count[k] <= remaining[k] for k in count):
        return dict(
            status="optimal", cost=low, chosen=[q for _, q in cheapest], method="separate_histories"
        )
    # Every one-period option has one best cross-job donor. Only jobs whose
    # quota can bind need a coordinate in the dynamic program.
    used = Counter(k for need, tests in blocks if need for k in tests)
    names = sorted(k for k in used if used[k] > remaining[k])
    start = tuple(remaining[k] for k in names)
    frontier = {start: (0, ())}
    attempts = 0
    for need, tests in blocks:
        choices = possible(need, tests, s)
        nxt = {}
        for left, (spent, path) in frontier.items():
            for cost, cover in choices:
                attempts += 1
                if attempts > limit:
                    return dict(
                        status="unresolved",
                        lower_bound=low,
                        reason="Quota search limit reached. No minimum established.",
                    )
                rest = tuple(x - int(k in cover) for k, x in zip(names, left, strict=True))
                if min(rest, default=0) < 0:
                    continue
                offer = (spent + cost, (*path, cover))
                if rest not in nxt or offer < nxt[rest]:
                    nxt[rest] = offer
        frontier = nxt
        if not frontier:
            return dict(
                status="insufficient_quota",
                cost=None,
                lower_bound=low,
                reason="No combination fits the remaining per-job counts.",
            )
    amount, chosen = min(frontier.values())
    return dict(status="optimal", cost=amount, chosen=chosen, method="count_quotas")


def assess(records, *, basis, costs, slack_mohm, spread_mohm, budget):
    words(basis)
    require(set(costs) == set(records), "Give one price for each job")
    for c in costs.values():
        natural(c)
    natural(budget, zero=True)
    d, s = parse(slack_mohm), parse(spread_mohm)
    groups, minimum, reason = prepare(records)
    inputs = {
        k: dict(
            receipt=v.decision,
            profile=v.csv_hash,
            job=v.task.identity,
            price=costs[k],
            remaining=v.remaining,
        )
        for k, v in records.items()
    }
    report = dict(
        format=FORMAT,
        basis=basis,
        source=next(iter(records.values())).task.origin,
        scope=SCOPE,
        inputs=inputs,
        slack_mohm=milliohms(d),
        spread_mohm=milliohms(s),
        budget=budget,
        required_reference_spread_mohm=1000 * minimum,
    )
    if s is not None and s < minimum:
        return plain(dict(**report, status="no_shared_reference", conflict=reason))
    entries = list(menus(groups, records, costs, d, s))
    remaining = {k: r.remaining for k, r in records.items()}
    result = allocate([(n, t) for _, _, _, n, t in entries], remaining, s)
    if result["status"] != "optimal":
        if "uncovered" in result:
            require(result["uncovered"], "No proof of an uncovered site")
            result["uncovered"] = [
                dict(job=k, prefix_ma=groups[i].prefix) for i, k in result["uncovered"]
            ]
        return plain(dict(**report, **result))
    total = result["cost"]
    used = Counter()
    actions = []
    for (group, top, high, needs, tests), chosen in zip(entries, result["chosen"], strict=True):
        require(
            all(not above(after(high, tests, chosen, k, s), b) for k, b in needs.items()),
            "Purchased contrasts fail to cover a target",
        )
        for name in chosen:
            r = records[name]
            t = r.task
            a = next(v for v in group.members if v.job == name)
            p = t.test(t.slots.index(a.slot))
            used[name] += 1
            require(a.offered and used[name] <= r.remaining, "Ineligible or excessive purchase")
            customers = [k for k, b in needs.items() if covers(name, k, b, tests, s)]
            require(customers, "Unused purchase")
            cutoff = min((needs[k] - (0 if k == name else s)) * p.read - p.error for k in customers)
            require(cutoff >= top[name] * p.read + p.error, "Unreliable contrast threshold")
            actions.append(
                dict(
                    job=name,
                    slot=a.slot,
                    prefix_ma=p.prefix,
                    read_ma=p.read,
                    contrast_error_mv=p.error,
                    price=costs[name],
                    covers=sorted(customers),
                    highest_ordered_report_mv=top[name] * p.read + p.error,
                    sufficient_if_consistent_at_most_mv=cutoff,
                )
            )
    require(sum(a["price"] for a in actions) == total, "Expense mismatch")
    state_name = (
        "retained" if not actions else "over_budget" if total > budget else "needs_evidence"
    )
    return plain(
        dict(
            **report,
            status=state_name,
            minimum_cost=total,
            contrasts=len(actions),
            resets=3 * len(actions),
            method=result["method"],
            proposed=actions,
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--job",
        nargs=4,
        action="append",
        required=True,
        metavar=("LABEL", "JOB_FOLDER", "VERIFIED_STEP", "PRICE"),
        help="Repeat once per workload, with a positive integer cost per contrast",
    )
    parser.add_argument(
        "--basis", required=True, help="Reference for the shared response assumption"
    )
    parser.add_argument("--slack-mohm", required=True)
    transfer = parser.add_mutually_exclusive_group(required=True)
    transfer.add_argument("--spread-mohm", help="Asserted cross-replica bound in mΩ, or unlimited")
    transfer.add_argument(
        "--capacity", action="store_true", help="Largest spread the budget can serve"
    )
    parser.add_argument("--budget", required=True, type=int)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--out", type=Path)
    action.add_argument("--check", type=Path)
    parser.add_argument(
        "--gate", action="store_true", help="Exit zero only for retained or covered obligations"
    )
    parser.add_argument(
        "--using", type=Path, help="Previously saved plan for these jobs and prices"
    )
    parser.add_argument(
        "--returns", type=Path, help="Cumulative panel observations in the proposed order"
    )
    parser.add_argument(
        "--previous-sha256",
        metavar="HEX",
        help="Check one new attempt against the externally pinned previous assessment "
        "(plan for the first attempt). Required for permissioned returns.",
    )
    parser.add_argument(
        "--template", type=Path, help="Write a blank return sheet for an affordable proposal"
    )
    models = parser.add_mutually_exclusive_group()
    models.add_argument(
        "--models", type=Path, help="Export compatible responses for an exposed site"
    )
    models.add_argument("--check-models", type=Path, help="Rebuild and compare a saved model file")
    args = parser.parse_args()
    try:
        require(
            args.previous_sha256 is None or args.returns is not None,
            "--previous-sha256 requires --using and --returns",
        )
        records = {}
        costs = {}
        for name, job, step, cost in args.job:
            require(label(name) not in records, "Workload labels must be distinct")
            records[name] = load_case(job, step)
            costs[name] = natural(int(cost))
        query = dict(basis=args.basis, costs=costs, slack_mohm=args.slack_mohm, budget=args.budget)
        if args.capacity:
            from .capacity import capacity

            require(
                not any(
                    (
                        args.using,
                        args.returns,
                        args.template,
                        args.gate,
                        args.models,
                        args.check_models,
                    )
                ),
                "Capacity is a sensitivity calculation. A gate or measurement requires an asserted spread.",
            )
            quote = capacity(records, **query)
        else:
            quote = assess(records, spread_mohm=args.spread_mohm, **query)
        initial = quote
        response = None
        require(
            bool(args.returns) == bool(args.using),
            "An update needs both the original plan and its returns",
        )
        if args.using:
            require(args.template is None, "A return sheet belongs to the original quote")
            require(
                quote["source"] != "permissioned" or args.previous_sha256 is not None,
                "Permissioned returns require --previous-sha256",
            )
            require(
                args.using.is_file()
                and not args.using.is_symlink()
                and encode(read(args.using)) == encode(quote),
                "Different earlier plan or inputs",
            )
            require(
                args.returns.is_file() and not args.returns.is_symlink(),
                "Use the externally supplied cumulative observations",
            )
            response = read(args.returns)
            quote = evaluate(records, quote, response, previous_sha256=args.previous_sha256)
        if args.check:
            require(
                args.check.is_file()
                and not args.check.is_symlink()
                and encode(read(args.check)) == encode(quote),
                "The original inputs or price changed",
            )
        if args.models or args.check_models:
            from .opponent import build

            worlds = build(records, initial, response)
            if args.check_models:
                require(
                    args.check_models.is_file()
                    and not args.check_models.is_symlink()
                    and args.check_models.stat().st_size <= 24_000_000
                    and encode(read(args.check_models)) == encode(worlds),
                    "Models changed",
                )
            else:
                require(
                    not any(
                        p and p.resolve() == args.models.resolve()
                        for p in (args.out, args.template)
                    ),
                    "Save the model export separately",
                )
        if args.template:
            require(
                args.out and args.template.resolve() != args.out.resolve(),
                "Save the plan separately from the blank sheet",
            )
            blank = template(quote)
        if args.models:
            write(args.models, worlds)
        if args.out:
            write(args.out, quote)
        if args.template:
            write(args.template, blank)
        sys.stdout.buffer.write(encode(quote))
        return int(args.gate and quote["status"] not in ("retained", "covered"))
    except (OSError, ArithmeticError, ValueError, TypeError, KeyError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
