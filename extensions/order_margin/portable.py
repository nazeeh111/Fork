"""Portable bootstrap. Only fixed, synthetic, content-checked cases are embedded."""

from __future__ import annotations

import argparse
import sys
from zipfile import ZipFile

from fork.io import loads, q, require, sha

from .__main__ import decimal, evaluate, main, options
from .audit import reconstruct
from .contrast import decide

DEMO = {"D-2-3": "11", "F-4-2": "1"}


def example(argv):
    p = argparse.ArgumentParser(description="Audit an archived simulated case.")
    p.add_argument("case", choices=list(DEMO))
    options(p)
    a = p.parse_args(argv)
    try:
        with ZipFile(sys.argv[0]) as z:
            sample = loads(z.read("demo/" + a.case + ".json"))
        release = reconstruct(
            sample["job"], sample["decision"], sample["returns"], sample["profile"].encode()
        )
        require(
            release.task.origin == "synthetic"
            and release.decision == sample["pin"]
            and release.csv_hash == sample["csv_pin"],
            "Different simulated archive",
        )
        if not a.json:
            print(f"{a.case}   ·   {len(release.bought)} earlier matched contrasts")
        doc = evaluate(release, a)
        result = doc["result"]
        if not a.json and not a.gate and not a.check and result["status"] == "needs_evidence":
            # Comparison bytes are unnecessary to compute or recheck a receipt.
            sys.stdout.flush()
            with ZipFile(sys.argv[0]) as z:
                other = loads(z.read("comparison/" + a.case + ".json"))
            require(sha(other) == sample["archive_pin"], "Different comparison file")
            measured = {s: q(other[f"slot-{s}"]) for s in result["necessary_matches"]}
            follow = decide(release, a.slack_mohm, measured)
            print("\nSeparate simulated transcript, replayed after selection")
            for s, y in measured.items():
                print(f"  Slot {s}   recorded contrast {decimal(y, digits=9)} mV")
            require(follow["status"] == "covered", "Archived reading does not cover this case")
            print(f"  Updated peak bound   ≤ {decimal(follow['peak_upper_mv'], up=True)} mV")
            print("The saved audit uses only the original evidence.")
        return int(a.gate and result["status"] != "retained")
    except (ValueError, ArithmeticError, OSError, KeyError, TypeError, IndexError) as exc:
        p.error(str(exc))


def run(argv):
    if not argv or argv == ["demo"]:
        print("FORK   /   When can a stronger pulse stand in for a weaker one?\n")
        for name, level in DEMO.items():
            example([name, "--slack-mohm", level])
            print()
        print("Replay uses simulated responses. No new hardware measurements.")
        print("For a different allowance use margin demo D-2-3 --slack-mohm 10")
        return 0
    if argv[0] == "demo":
        return example(argv[1:])
    return main(argv)


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
