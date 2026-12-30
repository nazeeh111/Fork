"""Evaluate locked cold pulse predictions against the raw indexed voltages.

Expected controls use exact fractions. No masked outcome is filled in. Matched
permutation is an offline comparison with the identical distribution of prices
within each temperature, including all attempts on later censored cases.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork.check import display
from fork.io import Q, plain, q, read, require, sha, write
from tools.read_pulses import runs

from .pulse import CFG, COLD, DEFAULT, OK, RADII, STEPS, charge, locked, verify_forecasts

METHODS = tuple(CFG["comparators"])


def rates(values):
    counts = Counter(values)
    return {str(j): str(Q(c, counts.total())) for j, c in sorted(counts.items())}


def policy(row, distribution):
    if not row["pilot"] or row["terminal"]:
        return {k: {"0": "1"} for k in METHODS}
    result = {
        "Pilot only": {"0": "1"},
        "Fork": {str(row["fork"]): "1"},
        "Learned": {str(row["learned"]["step"]): "1"},
        "Uniform": rates(STEPS),
        "Matched": distribution,
    }
    for j in STEPS:
        result[f"{j // 2} s"] = {str(j): "1"}
    require(set(result) == set(METHODS), "Different policies")
    return result


def extract(outcome, rest):
    if not outcome:
        return {"status": "unavailable", "low": None, "high": None, "point": None}
    claim = outcome["receipt"]["result"]
    a, b = claim["claim"]["outer"]
    low, high = (None, None) if None in (a, b) else (str(rest - q(b)), str(rest - q(a)))
    return dict(status=claim["status"], low=low, high=high, point=outcome["single_mv"])


def rows(folder, a, f, radius, temp):
    group = [r for r in a["rows"].values() if r["radius"] == radius and r["temperature"] == temp]
    distribution = rates(r["fork"] for r in group if r["pilot"] and not r["terminal"])
    for raw in runs(temp):
        key = f"{raw.key}/{radius}"
        row = a["rows"][key]
        output = {}
        clock = {}
        if row["pilot"] is not None:
            table = read(folder / "predictions" / str(radius) / (raw.key + ".json"))
            require(f["files"][key] == sha(table), "Unregistered forecast")
            rest = q(row["pilot"]["rest_mv"])
            output = {k: extract(v, rest) for k, v in table["outcomes"].items()}
            clock = {k: (v["elapsed_us"] if v else None) for k, v in table["readings"].items()}
        else:
            require(f["files"][key] is None, "Forecast without pilot")
            output = {"0": extract(None, None)}
        yield dict(
            run=raw.key,
            temperature=temp,
            endpoint=raw.endpoint(),
            predictions=output,
            reading_us=clock,
            pilot=row["pilot"],
            guard=row.get("guard"),
            weights=policy(row, distribution),
        )


def metric(row, j, limit, guard):
    """One possible decision. Costs are charged even if a run stopped early."""
    z = row["predictions"][j]
    value = row["endpoint"]["mv"]
    decision = z["status"] in OK
    verified = z["status"] == "verified"
    fail = z["status"] == "falsified"
    interrupted = value is None
    metrics = dict(
        starts=1,
        pilot=int(row["pilot"] is not None),
        attempts=int(j != "0"),
        cost=charge(int(j)),
        unavailable_attempts=int(j != "0" and z["status"] == "unavailable"),
        censored=int(interrupted),
        censored_pass=int(interrupted and verified),
        censored_fail=int(interrupted and fail),
    )
    if interrupted:
        return metrics
    y = q(value)
    below = y < limit
    metrics.update(
        observed=1,
        actual_violations=int(below),
        resolved=int(decision),
        false_release=int(verified and below),
        false_rejection=int(fail and not below),
        decided_violations=int(below and fail),
        missed_violations=int(below and not fail),
        correct=int(decision and (verified != below)),
        inconsistent=int(z["status"] == "inconsistent"),
        outside_guard=int(abs(y - limit) >= guard),
    )
    if z["low"] is not None:
        lo, hi = q(z["low"]), q(z["high"])
        require(lo <= hi, "Invalid interval")
        span = max(0, lo - y, y - hi)
        estimate = (lo + hi) / 2
        metrics.update(
            finite=1,
            covered=int(lo <= y <= hi),
            width=hi - lo,
            miss=span,
            wrong_pass_threshold_length=max(0, lo - y),
            wrong_reject_threshold_length=max(0, y - hi),
            mid_error=abs(y - estimate),
            point_error=abs(y - q(z["point"])),
            gap_opposite=int(
                (y >= limit + guard and lo <= limit - guard)
                or (y <= limit - guard and hi >= limit + guard)
            ),
        )
    return metrics


def aggregate(dataset, method):
    totals = Counter()
    for row in dataset:
        weights = row["weights"][method]
        require(
            sum(map(q, weights.values())) == 1 and min(map(q, weights.values())) > 0,
            "Probability error",
        )
        for step, prob in weights.items():
            for k, v in metric(row, step, CFG["minimum_mv"], CFG["guard_mv"]).items():
                totals[k] += q(prob) * v
    zero = (
        "pilot",
        "censored",
        "unavailable_attempts",
        "censored_pass",
        "censored_fail",
        "inconsistent",
        "observed",
        "actual_violations",
        "correct",
        "cost",
        "false_release",
        "false_rejection",
        "attempts",
        "resolved",
        "missed_violations",
        "decided_violations",
        "starts",
        "outside_guard",
        "finite",
        "covered",
        "gap_opposite",
        "miss",
        "wrong_pass_threshold_length",
        "wrong_reject_threshold_length",
    )
    out = {k: str(totals[k]) for k in (*zero, "width", "mid_error", "point_error")}

    def ratio(x, y):
        return display(totals[x] / totals[y], digits=6) if totals[y] else None

    out.update(
        correct_per_start=ratio("correct", "starts"),
        correct_per_observed=ratio("correct", "observed"),
        cost_per_correct=ratio("cost", "correct"),
        coverage=ratio("covered", "finite"),
        mean_width=ratio("width", "finite"),
        mean_threshold_miss=ratio("miss", "finite"),
        mae_midpoint=ratio("mid_error", "finite"),
        mae_single_mode=ratio("point_error", "finite"),
    )
    require(
        totals["starts"] == totals["observed"] + totals["censored"]
        and totals["resolved"]
        == totals["correct"] + totals["false_release"] + totals["false_rejection"]
        and totals["actual_violations"]
        == totals["missed_violations"] + totals["decided_violations"],
        "Incomplete scoring",
    )
    return out


def comparison(table):
    result = {method: aggregate(table, method) for method in METHODS}
    for name in ("starts", "attempts", "cost", "observed", "actual_violations"):
        require(
            result["Fork"][name] == result["Matched"][name],
            "Permutation control changed the budget or split",
        )
    return result


def prediction_errors(data):
    """All point predictors on identical observed, purchased, finite rows."""
    records = []
    for row in data:
        weights = row["weights"]["Fork"]
        j = next(iter(weights))
        outcome = row["predictions"][j]
        y = row["endpoint"]["mv"]
        if j == "0" or outcome["low"] is None or y is None:
            continue
        v = q(y)
        base = row["predictions"]["0"]

        def middle(record):
            return (q(record["low"]) + q(record["high"])) / 2

        records.append(
            dict(
                key=row["run"],
                action=j,
                midpoint_before=abs(v - middle(base)),
                midpoint_after=abs(v - middle(outcome)),
                constant=abs(v - q(base["point"])),
                single_mode=abs(v - q(outcome["point"])),
            )
        )

    def mean(k):
        return display(sum(r[k] for r in records) / len(records), digits=6) if records else None

    return plain(
        dict(
            n=len(records),
            mae_mv={
                k: mean(k) for k in ("midpoint_before", "midpoint_after", "constant", "single_mode")
            },
            rows=records,
        )
    )


def evaluate(folder, expected, *, deep=False, save=False, prechecked=None):
    if prechecked is None:
        assignments, predictions = verify_forecasts(folder, expected, deep=deep)
    else:
        assignments, predictions = prechecked
        require(
            predictions == locked(folder, "predictions", expected)
            and sha(assignments) == predictions["assignments"],
            "Source changed",
        )
    results = {}
    for e in RADII:
        sets = {str(t): list(rows(folder, assignments, predictions, e, t)) for t in COLD}
        all_rows = [r for block in sets.values() for r in block]
        times = [z["endpoint"]["elapsed_us"] for z in all_rows if z["endpoint"]["mv"] is not None]
        priced = Counter(next(iter(r["weights"]["Fork"])) for r in all_rows if r["pilot"])
        p = dict(
            cases=all_rows,
            methods=comparison(all_rows),
            by_temperature={k: comparison(v) for k, v in sets.items()},
            purchases_by_step=dict(priced),
            clock_us=[min(times), max(times)],
            paired=prediction_errors(all_rows),
            guard_counts=dict(Counter(r["guard"] or "no_pilot" for r in all_rows)),
        )
        results[str(e)] = p
    doc = dict(format="fork.pulse-score/1", lock=expected, results=results)
    if save:
        write(folder / "score.json", doc)
    require(sha(read(folder / "score.json")) == sha(doc), "Pulse outcomes or scoring changed")
    return doc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected", required=True)
    p.add_argument("--folder", type=Path, default=DEFAULT)
    p.add_argument("--save", action="store_true")
    p.add_argument("--deep", action="store_true")
    a = p.parse_args()
    obj = evaluate(a.folder, a.expected, deep=a.deep, save=a.save)
    for key, table in obj["results"].items():
        print(key, "mV")
        for name, v in table["methods"].items():
            print(
                name,
                *[
                    v[k]
                    for k in (
                        "correct",
                        "false_release",
                        "false_rejection",
                        "missed_violations",
                        "cost",
                        "finite",
                        "covered",
                    )
                ],
            )
        print(table["paired"]["n"], table["paired"]["mae_mv"])
    print("Score", sha(obj))


if __name__ == "__main__":
    main()
