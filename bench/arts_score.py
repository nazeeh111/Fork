"""Real indexed outcomes for the ARTS-Lab device holdout, with explicit censoring.

The empirical-transport policy is fixed before exposing the later readings.
In contrast to posterior decision yield, scoring charges wrong decisions and
abstentions separately, never scoring a censored measurement as a violation.
"""

from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
from pathlib import Path

from fork.check import display
from fork.io import Q, plain, read, require, sha, write
from fork.pulse import h, inverse

from .arts import ACTIONS, CONDITIONS, DEFAULT, METHODS, OK, prefix_status, record_lock, tag
from .arts_source import records

ONLINE = "First proof"
PROPOSED = "Transport"
PRIMARY = tag(*CONDITIONS[0])
NAMES = (*METHODS, ONLINE)


def correction(drops, e):
    """Outward errors needed to fit the complete observed record.

    Compute with integral cross products before forming the final fraction.
    The reference at index zero stays fixed.
    """
    lower = [0, *[v - e for v in drops]]
    upper = [0, *[v + e for v in drops]]
    gap = 0
    base = 1
    for a, lo in enumerate(lower):
        for b in range(a + 1, len(upper)):
            err = lo - upper[b]
            norm = 2 if a else 1
            if err * base > gap * norm:
                gap, base = err, norm
            for c in range(b + 1, len(lower)):
                err = (c - b) * lo + (b - a) * lower[c] - (c - a) * upper[b]
                norm = (c - a) + (b - a) + ((c - b) if a else 0)
                if err * base > gap * norm:
                    gap, base = err, norm
    return Q(gap, base)


def best_readings(history, end, limit, e):
    # One or two rows suffice for any verdict in this envelope. The origin
    # and pilot are free, all other retained readings cost one storage slot.
    below = [0, *[v - e for v in history]]
    cost = 3
    for j, b in enumerate(below):
        if b - e > limit:
            cost = min(cost, int(j > 1))
        for i in range(j):
            if (end - i) * (b + 2 * e) - (end - j) * below[i] <= (limit - e) * (j - i):
                cost = min(cost, int(i > 1) + int(j > 1))
    require(cost <= 2, "Missing deciding subset")
    return cost


def forecast_point(first, buy, values):
    initial = max(0, first)
    if buy == 0 or initial == 0:
        return initial
    x = inverse(buy, min(Q(buy), max(Q(1), Q(values[buy - 1], initial))), bits=26)[0]
    return round(initial * h(10, x))


def outcome(status, wait, reads, y, limit):
    censored = y is None
    stats = Counter(
        starts=1,
        reads=reads,
        wait=wait,
        observed=int(not censored),
        censored=int(censored),
        unavailable=int(status == "missing"),
        inconsistent=int(status == "inconsistent"),
    )
    score = Q(wait, 40)
    if not censored:
        bad = y > limit
        missed = bad and status != "falsified"
        wrong = bad and status == "verified"
        reject = not bad and status == "falsified"
        open_ = status not in OK
        stats.update(
            violations=int(bad),
            missed=int(missed),
            false_pass=int(wrong),
            false_rejection=int(reject),
            unresolved=int(open_),
            correct=int(not open_ and not (wrong or reject)),
        )
        score += int(open_) + 10 * wrong + 5 * reject
    stats["loss"] = score
    return stats


def predicted(proj, wait, reads, status, y, limit, radius):
    metrics = outcome(status, wait, reads, y, limit)
    if proj and y is not None:
        lo, un, den = proj[:3]
        hi = Q(un, den)
        metrics["finite"] = 1
        metrics["covered"] = int(lo <= y <= hi)
        metrics["total_width_uv"] = hi - lo
        metrics["mid_abs_uv"] = abs((lo + hi) / 2 - y)
    if y is not None and status in OK:
        metrics["contradicted_later"] = int(radius > 0)
    return metrics


def analyze(pilot, replay, target):
    ref, v = pilot["pilot"]
    values = [
        ref - v,
        *(
            ref - replay["intermediate"][str(j)]
            for j in ACTIONS
            if str(j) in replay["intermediate"]
        ),
    ]
    y = ref - target if target is not None else None
    costs = {}
    result = {}
    stamps = {}
    for f, e in CONDITIONS:
        key = tag(f, e)
        query = pilot["questions"][key]
        limit = ref - f
        if e not in costs:
            costs[e] = correction([*values, y] if y is not None else values, e)
        radius = costs[e]
        outcomes = {}
        for j in (0, *ACTIONS):
            if j > len(values):
                d = None
                z = "missing"
            else:
                d = replay["single"][str(e)][str(j)]
                z = prefix_status(d, limit)
            outcomes[j] = predicted(d, max(0, j - 1), int(j != 0), z, y, limit, radius)
        early = replay["stops"].get(key)
        if early:
            j = early["at"]
            status = early["status"]
            proj = replay["prefix"][str(j)][str(e)]
        else:
            j = len(values) + 1
            status = "missing"
            proj = None
        online = predicted(proj, j - 1, j - 1, status, y, limit, radius)
        if status in OK and y is not None:
            online["retained"] = best_readings(values[:j], 10, limit, e)
        pick = query["choice"][PROPOSED]
        chosen = outcomes[pick]
        keep = y is not None and pick > 0 and chosen["finite"] == 1
        extra = Counter()
        if keep:
            if pick not in stamps:
                stamps[pick] = forecast_point(values[0], pick, values)
            extra.update(
                bought_pair=1,
                pilot_abs_uv=abs(y - values[0]),
                fit_abs_uv=abs(y - stamps[pick]),
                mid_paid_abs_uv=chosen["mid_abs_uv"],
            )
        result[key] = dict(
            schedule=query["choice"],
            settled=query["prior"] != "ambiguous",
            universal=online,
            selected=outcomes,
            extra=extra,
            additional=radius,
        )
    return result


def tally(out, source, weight=1):
    for k, v in source.items():
        out[k] += v * weight


def tally_file(rows, key):
    cases = [z[key] for z in rows]
    mix = Counter(x["schedule"][PROPOSED] for x in cases if not x["settled"])
    total = {name: Counter() for name in NAMES}
    for z in cases:
        for name, k in z["schedule"].items():
            tally(total[name], z["selected"][k])
        if z["settled"]:
            for name in ("Uniform", "Matched"):
                tally(total[name], z["selected"][0])
        else:
            for k in ACTIONS:
                tally(total["Uniform"], z["selected"][k], Q(1, 8))
            for k, n in mix.items():
                tally(total["Matched"], z["selected"][k], Q(n, mix.total()))
        tally(total[ONLINE], z["universal"])
        tally(total[PROPOSED], z["extra"])
        if z["additional"] > 0 and z["universal"]["observed"]:
            total[ONLINE]["shape_violations"] += 1
    for k in ("reads", "wait", "starts", "observed"):
        require(total[PROPOSED][k] == total["Matched"][k], "Mismatched allocation control")
    return total


def merge(level):
    totals = {k: Counter() for k in NAMES}
    for group in level:
        for name, d in group.items():
            tally(totals[name], d)
    return totals


def package(v):
    def ratio(a, b, scale=1):
        return display(Q(v[a], v[b] * scale), digits=6) if v[b] else None

    require(
        v["starts"] == v["observed"] + v["censored"]
        and v["observed"]
        == v["correct"] + v["false_pass"] + v["false_rejection"] + v["unresolved"],
        "Incorrect denominator",
    )
    keys = (
        "starts",
        "observed",
        "censored",
        "reads",
        "wait",
        "inconsistent",
        "violations",
        "missed",
        "false_pass",
        "false_rejection",
        "unresolved",
        "correct",
        "finite",
        "covered",
        "loss",
    )
    return dict(
        raw={k: str(v[k]) for k in sorted(set(keys) | set(v))},
        rate=ratio("correct", "starts"),
        observed_rate=ratio("correct", "observed"),
        mean_loss=ratio("loss", "starts"),
        wait_per_correct=ratio("wait", "correct"),
        width_mv=ratio("total_width_uv", "finite", 1000),
        mae_midpoint_mv=ratio("mid_abs_uv", "finite", 1000),
        bought_pilot_mv=ratio("pilot_abs_uv", "bought_pair", 1000),
        bought_fit_mv=ratio("fit_abs_uv", "bought_pair", 1000),
        bought_midpoint_mv=ratio("mid_paid_abs_uv", "bought_pair", 1000),
    )


def resamples(vals):
    a, b, c = vals
    average = (a + b + c) / 3
    signed = [
        sum(x * y for x, y in zip(vals, s, strict=True)) / 3 for s in product((-1, 1), repeat=3)
    ]
    draws = [(x + y + z) / 3 for x, y, z in product(vals, repeat=3)]
    p = Q(sum(abs(d) >= abs(average) for d in signed), 8)
    return plain(
        dict(
            cell_effects=vals,
            mean=average,
            sign_p=p,
            all_signed=signed,
            ordered_draws=draws,
            descriptive_range=[min(draws), max(draws)],
        )
    )


def report(data):
    labels = sorted({k[:5] for k in data})
    require(labels == ["DNN01", "DNN02", "DNN03"], "Cell grouping changed")
    out = {}
    for f, e in CONDITIONS:
        key = tag(f, e)
        files = {k: tally_file(d, key) for k, d in data.items()}
        cells = {
            k: merge(v for name, v in files.items() if name.startswith(k + "_")) for k in labels
        }
        all_runs = merge(cells.values())
        groups = {k: {name: package(v) for name, v in block.items()} for k, block in cells.items()}
        aggregates = {name: package(v) for name, v in all_runs.items()}
        stats = {}
        if key == PRIMARY:
            for name in NAMES:
                if name == PROPOSED:
                    continue
                pair = {}
                for metric in ("correct", "loss", "false_pass", "wait"):
                    differences = []
                    for cell in labels:
                        d = cells[cell]
                        differences.append(
                            Q(d[PROPOSED][metric] - d[name][metric], d[name]["starts"])
                        )
                    pair[metric] = resamples(differences)
                stats[name] = pair
        out[key] = dict(
            aggregate=aggregates,
            by_cell=groups,
            paired=stats,
            by_file={
                k: {
                    name: {
                        s: str(v[s])
                        for s in (
                            "starts",
                            "observed",
                            "correct",
                            "false_pass",
                            "false_rejection",
                            "missed",
                            "wait",
                            "loss",
                        )
                    }
                    for name, v in scores.items()
                }
                for k, scores in files.items()
            },
        )
    return out


def score(folder, expected, save=False):
    final = record_lock(folder, "forecasts", expected)
    choices = record_lock(folder, "assignments", final["pilots"])
    data = {}
    agreement = {}
    for name, group, audit in records():
        pilots = read(folder / "assignments" / (name + ".json"))
        table = read(folder / "forecasts" / (name + ".json"))
        require(
            sha(table) == final["files"][name]
            and sha(pilots) == choices["files"][name]
            and choices["current_audit"][name] == audit,
            "Changed ARTS case",
        )
        ledger = {}
        data[name] = []
        for raw in group:
            a, b = pilots[raw.key], table[raw.key]
            y = raw.target()
            r = analyze(a, b, y)
            data[name].append(r)
            ledger[raw.key] = dict(
                onset=raw.start,
                observed_rows=raw.terminal - raw.start,
                endpoint_uv=y,
                deviation_uv=str(r[PRIMARY]["additional"]),
                first_proof=r[PRIMARY]["universal"]["correct"] == 1,
                **{
                    k: dict(
                        status=prefix_status(b["single"][k][str(j)], a["pilot"][0] - 3650000)
                        if str(j) in b["single"][k]
                        else "missing",
                        at=j,
                    )
                    for k, j in [
                        (str(ee), r[tag(3650000, ee)]["schedule"][PROPOSED]) for ee in (5000, 25000)
                    ]
                },
            )
        agreement[name] = ledger
        if save:
            print("Outcome", name, len(group), flush=True)
    doc = plain(
        dict(
            format="fork.arts-scores/1",
            forecast=expected,
            units="microvolts",
            records=agreement,
            results=report(data),
        )
    )
    if save:
        write(folder / "score.json", doc)
    require(sha(read(folder / "score.json")) == sha(doc), "ARTS metrics changed")
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEFAULT)
    p.add_argument("--expected", required=True)
    p.add_argument("--save", action="store_true")
    args = p.parse_args()
    result = score(args.folder, args.expected, args.save)
    for key, stats in result["results"].items():
        print(key)
        for name, z in stats["aggregate"].items():
            print(
                name,
                *[
                    z["raw"][k]
                    for k in ("correct", "false_pass", "false_rejection", "missed", "reads", "wait")
                ],
                z["mean_loss"],
            )
    print("Score", sha(result))
