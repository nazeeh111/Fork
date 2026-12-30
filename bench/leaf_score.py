"""Score the independent Leaf archive only after proof and input locks match."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork.check import display
from fork.io import plain, q, read, require, sha, write
from tools.read_leaf import pulses

from .leaf import CFG, DEST, FLOORS, PRIMARY, STEPS, TEMP, audit, decision
from .pulse_score import extract, metric, rates

METHODS = tuple(CFG["methods"])


def policies(choice, matched):
    if choice["terminal"]:
        return {k: {"0": "1"} for k in METHODS}
    res = {k: {str(j): "1"} for k, j in choice["actions"].items()}
    res.update({f"{j // 2} s": {str(j): "1"} for j in STEPS})
    res.update({"Pilot only": {"0": "1"}, "Uniform": rates(STEPS), "Matched": matched})
    require(set(res) == set(METHODS), "Incomplete controls")
    return res


def table(folder, a, forecasts):
    dataset = []
    for t in TEMP:
        block = [r for r in a["rows"].values() if r["temperature"] == t]
        distribution = {
            str(k): rates(
                r["choices"][str(k)]["actions"]["Triage"]
                for r in block
                if not r["choices"][str(k)]["terminal"]
            )
            for k in FLOORS
        }
        for run in pulses(t):
            row = a["rows"][run.key]
            raw = read(folder / "predictions" / (run.key + ".json"))
            require(sha(raw) == forecasts["files"][run.key], "Unregistered transfer prediction")
            predicted = {j: extract(d, q(row["pilot"]["rest_mv"])) for j, d in raw.items()}
            dataset.append(
                dict(
                    key=run.key,
                    pilot=row["pilot"],
                    temperature=t,
                    endpoint=run.endpoint(),
                    forecasts=predicted,
                    weights={k: policies(s, distribution[k]) for k, s in row["choices"].items()},
                )
            )
    return dataset


def pack(totals):
    out = {}
    keys = (
        "starts",
        "actual_violations",
        "correct",
        "false_release",
        "false_rejection",
        "resolved",
        "missed_violations",
        "attempts",
        "cost",
        "covered",
        "finite",
        "inconsistent",
        "censored",
        "miss",
        "width",
        "mid_error",
        "point_error",
    )
    for name, v in totals.items():

        def div(k, b, v=v):
            return display(q(v[k]) / v[b], digits=6) if v[b] else None

        out[name] = {k: str(v[k]) for k in keys}
        out[name].update(
            width_mv=div("width", "finite"),
            mae_midpoint=div("mid_error", "finite"),
            mae_single_mode=div("point_error", "finite"),
            cost_per_correct=div("cost", "correct"),
            mean_missed_threshold_length_mv=div("miss", "finite"),
        )
        require(
            v["resolved"] == v["correct"] + v["false_release"] + v["false_rejection"],
            "Leaf metric mismatch",
        )
    for k in ("attempts", "cost"):
        require(out["Matched"][k] == out["Triage"][k], "Mismatched resource control")
    return out


def score(dataset):
    by_limit = {str(f): {k: Counter() for k in METHODS} for f in FLOORS}
    by_file = {str(t): {k: Counter() for k in METHODS} for t in TEMP}
    average = {k: Counter() for k in METHODS}
    per_case = {}
    for row in dataset:
        per_case[row["key"]] = {}
        for floor in FLOORS:
            preds = {k: dict(d, status=decision(d, floor)) for k, d in row["forecasts"].items()}
            case = dict(row, predictions=preds)
            values = {j: metric(case, j, floor, CFG["guard_mv"]) for j in preds}
            for key, weights in row["weights"][str(floor)].items():
                require(
                    sum(map(q, weights.values())) == 1 and min(map(q, weights.values())) > 0,
                    "Invalid mixture",
                )
                for j, p in weights.items():
                    for k, v in values[j].items():
                        z = q(p) * v
                        by_limit[str(floor)][key][k] += z
                        average[key][k] += z / len(FLOORS)
                        if floor == PRIMARY:
                            by_file[str(row["temperature"])][key][k] += z
                    if key in ("Triage", "Guard", "Detect", "Decide"):
                        info = per_case[row["key"]].setdefault(key, Counter())
                        for k in (
                            "correct",
                            "false_release",
                            "false_rejection",
                            "cost",
                            "missed_violations",
                        ):
                            info[k] += q(values[j][k]) / len(FLOORS)
    return plain(
        dict(
            per_floor={f: pack(v) for f, v in by_limit.items()},
            primary_by_file={t: pack(v) for t, v in by_file.items()},
            threshold_mean_per_pulse=per_case,
            mean_counts_per_floor=pack(average),
        )
    )


def evaluate(folder, expected, *, save=False, deep=False):
    a, f = audit(folder, expected, deep)
    dataset = table(folder, a, f)
    obj = dict(format="fork.leaf-score/1", lock=expected, cases=dataset, results=score(dataset))
    if save:
        write(folder / "score.json", obj)
    require(sha(obj) == sha(read(folder / "score.json")), "Leaf original outcomes changed")
    return obj


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected", required=True)
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--save", action="store_true")
    p.add_argument("--deep", action="store_true")
    a = p.parse_args()
    obj = evaluate(a.folder, a.expected, save=a.save, deep=a.deep)
    for name, rs in (
        ("Primary", obj["results"]["per_floor"][str(PRIMARY)]),
        ("Sensitivity", obj["results"]["mean_counts_per_floor"]),
    ):
        print(name)
        for k, r in rs.items():
            print(
                k,
                *[
                    r[v]
                    for v in (
                        "correct",
                        "false_release",
                        "false_rejection",
                        "missed_violations",
                        "cost",
                        "covered",
                    )
                ],
            )
    print("Score", sha(obj))
