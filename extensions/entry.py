"""The portable program retains every standard Fork command."""

from __future__ import annotations

import argparse
import runpy
import sys
from pathlib import Path
from zipfile import ZipFile

from fork.io import encode, loads, q, read, require, write

from .order_margin.__main__ import decimal
from .order_prices.calculate import saved

USAGE = """Fork evidence tools
  bridge             Compare reference calibration with individual tests
  pair               Reconstruct the two replica models and their proposed test
  transfer           Price measurement reuse on 29 archived workloads
  panel              Compare your verified jobs, prices and count limits
  margin             Audit one ordered release
  jobs PATH          Extract two verified jobs and separate simulated outcomes
  demo               Replay the core proof suite
Use COMMAND --help for options. The standard Fork commands follow.
"""


def example(argv):
    from .order_prices.challenge import B, build, pair

    p = argparse.ArgumentParser(
        description="Cross-check two response laws against the same proposed readings."
    )
    g = p.add_mutually_exclusive_group()
    g.add_argument("--out", type=Path)
    g.add_argument("--check", type=Path)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    doc = build()
    require(encode(doc) == encode(saved("pair")), "Counterexample did not reproduce")
    left, right = pair(doc, B)
    extra = doc["extra_match"]
    from .order_prices.transfer import assemble, parse, quote

    groups = assemble()
    cost0 = quote(groups, parse(doc["d_mohm"]), q(0), audit=True)["contrasts"]
    cost2 = quote(groups, parse(doc["d_mohm"]), parse(doc["s_mohm"]), audit=True)["contrasts"]
    require(len(doc["hypothetical_shared_script"]) == cost0, "Different plan")
    slot = extra["slot"]

    def interval(field):
        x, y = extra[field]
        return f"{q(x) * 1000} to {q(y) * 1000} µV"

    if a.check:
        require(
            a.check.is_file() and not a.check.is_symlink() and encode(read(a.check)) == encode(doc),
            "Model or comparison data changed",
        )
    if a.out:
        write(a.out, doc)
    if a.json:
        sys.stdout.buffer.write(encode(doc))
        return 0
    print("FORK    /    Can one measurement qualify two replicas?\n")
    print("29 workloads   ·   6 networks   ·   17 mV ceiling on each slot mean")
    print("Allow 50 mΩ of history-dependent loss beyond the ordered component.")
    print(
        f"{cost0} contrasts suffice under exact sharing. Allowing a {doc['s_mohm']} mΩ difference requires {cost2}."
    )
    print()
    print(f"Both models fit the same {len(doc['hypothetical_shared_script'])} proposed reports.")
    print(
        f"On {B} at slot {slot} they predict {decimal(left[slot - 1])} and {decimal(right[slot - 1])} mV."
    )
    print(
        f"The separating simulation uses ten 25 mA holds of {q(doc['slot_ns']) / 1000} µs, then a 10 mA read."
    )
    print(
        f"Predicted contrast intervals   {interval('ordered_interval_mv')}   and   {interval('alternative_interval_mv')}"
    )
    print(
        f"The ±{q(extra['whole_contrast_error_mv']) * 1000} µV error covers the entire three-run difference."
    )
    print()
    print("Checked simulation. No hardware grant or measured outcome.")
    print("Price another allowance with transfer --spread-mohm 10 --budget 47")
    return 0


def samples(argv):
    from fork.trace_files import save

    from .order_margin.audit import reconstruct
    from .order_prices.example import reports

    p = argparse.ArgumentParser(
        description="Export checked simulated inputs and verified schedules."
    )
    p.add_argument("folder", type=Path)
    args = p.parse_args(argv)
    root = args.folder
    require(not root.exists() and not root.is_symlink(), "Use a new example directory")
    records = {}
    with ZipFile(sys.argv[0]) as archive:
        for key in ("C-3-2", "C-4-2"):
            raw = loads(archive.read("demo/" + key + ".json"))
            job = raw["job"]
            record = reconstruct(job, raw["decision"], raw["returns"], raw["profile"].encode())
            require(
                record.task.origin == "synthetic"
                and record.decision == raw["pin"]
                and record.csv_hash == raw["csv_pin"],
                "Different example",
            )
            records[key] = record
            previous = job["prior"]
            inputs = {
                "spec.json": job["spec"],
                "requirements.json": job["ask"],
                "menu.json": job["menu"],
                "cold.json": job["base"],
                "cold-reading.json": job["report"],
                "revisit.json": job["fixture"],
                "prior.json": previous["document"],
                "probes.json": previous["probes"],
            }
            if previous["returns"] is not None:
                inputs["prior-returns.json"] = previous["returns"]
            save(root / key, inputs)
            save(
                root / key / "verified",
                {
                    "decision.json": raw["decision"],
                    "returns.json": raw["returns"],
                    "verified.csv": raw["profile"].encode(),
                },
            )
        write(root / "NOTICE.md", archive.read("extensions/order_margin/NOTICE.md"))
        write(root / "CC-BY-SA-4.0.txt", archive.read("data/current/LICENSE.txt"))
    save(root / "simulated", reports(records, saved("pair")))
    print("Exported C-3-2 and C-4-2 with four simulated return files.", root)
    return 0


def main():
    try:
        if len(sys.argv) == 1 or sys.argv[1] == "pair":
            return example(sys.argv[2:])
        action = sys.argv[1]
        if action in ("--help", "-h"):
            print(USAGE)
        if action == "bridge":
            from .bridge.__main__ import main as bridge

            return bridge(sys.argv[2:])
        if action == "jobs":
            return samples(sys.argv[2:])
        if action == "margin":
            from .order_margin.portable import run

            return run(sys.argv[2:])
        if action in ("panel", "transfer"):
            if action == "panel":
                from .order_prices.panel import main as command
            else:
                from .order_prices.__main__ import main as command
            sys.argv.pop(1)
            return command()
        runpy.run_module("tools.core_entry", run_name="__main__")
    except (OSError, KeyError, TypeError, ArithmeticError, IndexError, ValueError) as exc:
        print("Fork could not check the input.", str(exc), file=sys.stderr)
        return 2
    return 0
