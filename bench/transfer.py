"""Post-score sensitivity to model expansion, with all historical actions fixed."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from statistics import mean, median

from fork import check, verify
from fork.io import q, read, require, sha, write
from tools.cases import ROOT, archive_rows, cell

from .analyze import LOCK, pins_for

PLAN = ROOT / "research/transfer-plan.json"
BASE = ROOT / "results/transfer"


def totals(rows):
    ci = [x for x in rows if x["distance"] is not None]

    def num(k):
        return sum(x[k] for x in rows)

    return dict(
        n=len(rows),
        finite=len(ci),
        contained=num("contained"),
        overlap=num("overlap"),
        decisions=num("decided"),
        correct=num("correct"),
        false_assurance=num("false_assurance"),
        false_rejection=num("false_rejection"),
        missed=num("missed"),
        above=num("above"),
        cost=num("cost"),
        median_width_mW=round(median(float(x["width"]) for x in ci), 7) if ci else None,
        mean_distance_mW=round(mean(float(x["distance"]) for x in ci), 7) if ci else None,
        max_distance_mW=max((round(float(x["distance"]), 7) for x in ci), default=None),
        statuses=dict(Counter(x["status"] for x in rows)),
    )


def compare(root, tag, group, expanded, generate):
    source = ROOT / "results/bit"
    lock = read(source / "lock.json")
    require(sha(lock) == LOCK, "Primary forecasts changed")
    plan = read(PLAN)
    suffix = "plus-RL" if expanded else "original"
    records = []
    for key, rec in group.items():
        if tag == "assessment":
            frozen = read(source / key / "freeze.json")
            require(sha(frozen) == lock["cases"][key], "Wrong action record")
            old = next(v for v in frozen["forecasts"] if v["method"] == "Fork")
            action = old["action"]
            inp = pins_for(rec, action)
        else:
            action = None
            inp = cell(rec)
        if expanded:
            inp["design"]["plant"]["blocks"].append(plan["extra"])
        if tag == "assessment" and not expanded:
            p = source / key / ((action or "initial") + ".json")
        else:
            p = root / tag / suffix / (key + ".json")
            if not p.exists() and generate:
                write(p, verify(**inp, grid=24, steps=6, plan_tests=False))
        doc = read(p)
        outcome = check(doc, **inp)
        if tag == "assessment" and not expanded:
            require(doc["certificate_sha256"] == old["certificate"], "Wrong primary receipt")
        trial = rec[1]
        require(
            q(trial[20]["frequency_hz"]) == 100 and q(trial[10]["frequency_hz"]) == 1000,
            "Wrong protocol",
        )
        truth = q("0.4225") * q(trial[20]["re_mohm"]) + q("0.16") * q(trial[10]["re_mohm"])
        above = truth > q("11.8")
        status = outcome["status"]
        verified = status == "verified"
        rejected = status == "falsified"
        bounds = outcome["claim"]["outer"]
        delta = width = None
        if None not in bounds:
            lo, hi = map(q, bounds)
            width = hi - lo
            delta = max(q(0), lo - truth, truth - hi)
        records.append(
            dict(
                run=key,
                id=doc["certificate_sha256"],
                action=action,
                cost=outcome["plan"]["spent"],
                status=status,
                goal_mW=str(truth),
                bounds=bounds,
                width=float(width) if width is not None else None,
                above=above,
                decided=verified or rejected,
                correct=(verified and not above) or (rejected and above),
                false_assurance=verified and above,
                false_rejection=rejected and not above,
                missed=above and not rejected,
                contained=delta == 0,
                overlap=delta is not None and delta <= q("0.1864"),
                distance=float(delta) if delta is not None else None,
            )
        )
        if generate:
            print(tag, suffix, key, status, flush=True)
    d = dict(
        scope=plan["type"],
        group=tag,
        model=suffix,
        summary=totals(records),
        rows=records,
        plan=sha(plan),
    )
    p = root / (tag + "-" + suffix + ".json")
    if generate:
        write(p, d)
    require(sha(read(p)) == sha(d), "Sensitivity figures changed")
    print("SUMMARY", tag, suffix, d["summary"], flush=True)


def run(root, generate):
    separate = {
        k: v for k, v in archive_rows("separate").items() if v[0]["kind"] == "LFP-18650-1200mAh"
    }
    require(len(separate) == 24, "Expected 24 LFP transfer sweeps")
    for tag, group in (("transfer", separate), ("assessment", archive_rows("assessment"))):
        for exp in (False, True):
            compare(root, tag, group, exp, generate)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=BASE)
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.folder, a.generate)
