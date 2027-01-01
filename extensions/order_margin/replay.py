"""Re-use existing simulated measurements to test the audit's prescriptions.

The other session's exposures are kept out of the calculation of which
measurements are needed. This retrospective cross-check is not a blind trial.
"""

from __future__ import annotations

import argparse
from collections import Counter

from bench.revisit import simulate_read
from fork.io import encode, plain, q, read, require, sha, write
from fork.witness import bank
from tools.history_case import checked

from .audit import parse_slack, summary
from .contrast import decide
from .study import HERE, records
from .witness import build, bump


def test(record, z, models, level, saved):
    task = record.task
    held, old, fail = {}, {}, {}
    for slot in z["necessary_matches"]:
        i = task.slots.index(slot)
        test = task.test(i)
        held[slot] = saved[test.name]
        old[slot] = record.upper[i] * test.read + test.error
        # Favorable meter error on the new adverse response.
        raised = record.upper[i] + bump(models["residual"], test.prefix)
        fail[slot] = raised * test.read - test.error
    a = decide(record, level, held)
    b = decide(record, level, old)
    c = decide(record, level, fail)
    require(b["status"] == "covered", "Ordered endpoint not served")
    require(c["status"] == "still_exposed", "Alternative falsely served")
    return dict(reused=a, ordered=b, alternative=c)


def run():
    study = read(HERE / "study.json")
    require(
        sha(study) == "8b2ea5d04144045dd74bdb907ddfd10f937ab0b864a21d5161a7487595c2095e",
        "Check the original order margins first",
    )
    source = checked("opportunity")
    observations, results = 0, {}
    counts = Counter()
    for key, _, r in records():
        if r is None:
            continue
        t = r.task
        law = bank(t.prefixes, r.upper, r.band, r.retention)
        matches = {}
        out = {}
        record = study["cases"][key]
        require(
            r.decision == record["decision"] and r.csv_hash == record["profile"],
            "Unmatched release",
        )
        # Freeze the list before inspecting the other archive.
        plans = {}
        for level, report in record["scenarios"].items():
            z = summary(r, parse_slack(level))
            require(
                report["status"] == z["status"]
                and report["necessary_matches"] == z["necessary_matches"],
                "Selection changed",
            )
            if z["status"] == "needs_evidence":
                plans[level] = z
        tests = {
            t.test(t.slots.index(s)).name: t.test(t.slots.index(s))
            for z in plans.values()
            for s in z["necessary_matches"]
        }
        previous = source[key]["independent"]
        require(previous["terminal"] == "verified", "Unexpected comparison outcome")
        for row in previous["readings"]:
            name = row["id"]
            if name in tests:
                require(
                    row == simulate_read(key[0], t, tests[name].request()) and name not in matches,
                    "Measurement mismatch",
                )
                matches[name] = q(row["contrast_mv"])
        require(set(matches) == set(tests), "Insufficient archived contrasts")
        observations += len(matches)
        for level, z in plans.items():
            models = build(r, z, parse_slack(level), law=law)
            require(sha(models) == record["scenarios"][level]["model_digest"], "Model differs")
            row = test(r, z, models, level, matches)
            counts[row["reused"]["status"]] += 1
            out[level] = row
        results[key] = dict(reused_mv=matches, checks=out)
    return plain(
        dict(
            format="fork.order-replay/1",
            margin_sha256=sha(study),
            distinct_job_slot_pairs=observations,
            compared_scenarios=sum(counts.values()),
            reused_outcomes=dict(counts),
            data=results,
        )
    )


if __name__ == "__main__":
    from pathlib import Path

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    tested = run()
    if args.out:
        write(args.out, tested)
    else:
        require((HERE / "replay.json").read_bytes() == encode(tested), "Replay differs")
    print({k: v for k, v in tested.items() if k != "data"})
    print("Digest", sha(tested))
