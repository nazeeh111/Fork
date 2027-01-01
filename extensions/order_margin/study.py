"""Recompute the post-hoc order sensitivity study. All inputs are archived."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from bench.carryover_orders import cases
from bench.revisit import FIXTURE
from fork import reassessment
from fork.carryover import RETURNS
from fork.io import Q, encode, plain, read, require, sha, write
from fork.qualify_cli import schedule_csv
from fork.witness import bank
from tools.history_case import checked

from .audit import parse_slack, reconstruct, summary
from .witness import build

HERE = Path(__file__).parent
SHEET = HERE / "plan.json"
PLAN = "feea7b9c37ed762630ba1b02877dcb61eb82ee0ad932a6053c5ad6a6f3fb8f4c"


def reconstruct_archive(key, job, orders, scores, saved, fixture):
    old = scores[key]["delayed"]["acquisitions"]
    prior = dict(
        document=old[-1]["decision"] if old else orders[key],
        returns=old[-1]["returns"] if old else None,
        probes=job["probes"],
    )
    inputs = dict({k: v for k, v in job.items() if k != "probes"}, fixture=fixture, prior=prior)
    task = reassessment.prepare(**inputs)
    trial = saved[key]["ordered"]
    proof = trial["proof"]
    report = None
    rows = trial["readings"]
    if rows:
        report = dict(format=RETURNS, parent=sha([task.identity, proof["primary"]]), readings=rows)
    doc = reassessment.document(task, proof, report)
    out = doc["result"]
    require(
        out["status"] == trial["terminal"] and sha(out) == trial["states"][-1]["digest"],
        "Incompatible archived record",
    )
    return inputs, doc, report


def records():
    orders, scores, saved = (checked(k) for k in ("orders", "score", "opportunity"))
    require(set(saved) == set(scores) and len(scores) == 61, "Unexpected cohort")
    fixture = dict(read(FIXTURE), model="ordered", try_remaining=True)
    for key, job in cases():
        if not job:
            continue
        inputs, doc, report = reconstruct_archive(key, job, orders, scores, saved, fixture)
        out = doc["result"]
        if out["status"] == "verified":
            yield key, out["status"], reconstruct(inputs, doc, report, schedule_csv(out))
        else:
            yield key, out["status"], None


def run():
    require(sha256(SHEET.read_bytes()).hexdigest() == PLAN, "Audit plan differs")
    levels = read(SHEET)["levels_mohm"]
    counts = {level: Counter() for level in levels}
    old, data = Counter(), {}
    pairs = boundary = 0
    for key, status, r in records():
        old[status] += 1
        if r is None:
            continue
        t = r.task
        law = bank(t.prefixes, r.upper, r.band, r.retention)
        start = summary(r, Q(0))
        margin = start["tolerance_mohm"]
        if margin is not None:
            require(summary(r, margin / 1000)["status"] == "retained", "Equality must pass")
            slip = (margin + Q(1, 1000000)) / 1000
            above = summary(r, slip)
            require(above["status"] != "retained", "The right limit should fail")
            build(r, above, slip, law=law)
            boundary += 1
        record = dict(
            decision=r.decision,
            profile=r.csv_hash,
            matched_spent=len(r.bought),
            tolerance_mohm=margin,
            scenarios={},
        )
        for level in levels:
            slip = parse_slack(level)
            z = summary(r, slip)
            count = counts[level]
            count[z["status"]] += 1
            if z["status"] == "needs_evidence":
                count["additional_contrasts"] += z["minimum_extra_contrasts"]
                count["reset_runs"] += z["minimum_reset_runs"]
            info = {k: v for k, v in z.items() if k not in ("rows", "tolerance_mohm")}
            if z["exposed_slots"]:
                model = build(r, z, slip, law=law)
                info.update(
                    model_digest=sha(model),
                    breach_slot=model["breach_slot"],
                    breach_peak_mv=max(model["adverse_mv"]),
                )
                pairs += 1
            record["scenarios"][level] = info
        data[key] = record
        print(key, "margin mOhm", str(margin), flush=True)
    require(sum(old.values()) == 61 and len(data) == old["verified"] == 29, "Cohort changed")
    return plain(
        dict(
            format="fork.order-study/1",
            plan_sha256=PLAN,
            original=dict(old),
            constructed_pairs=pairs,
            extra_boundary_pairs=boundary,
            scenarios={k: dict(v) for k, v in counts.items()},
            cases=data,
        )
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, help="Write a fresh result into a new file")
    a = cli.parse_args()
    report = run()
    if a.out:
        write(a.out, report)
    else:
        require(encode(report) == (HERE / "study.json").read_bytes(), "Study results changed")
    print(
        "Results",
        report["original"],
        "pairs",
        report["constructed_pairs"],
        "boundary pairs",
        report["extra_boundary_pairs"],
    )
    for level, counts in report["scenarios"].items():
        print(level, counts)
    print("Digest", sha(report))
