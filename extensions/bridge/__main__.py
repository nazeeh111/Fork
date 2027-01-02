"""Choose between checking a reference and repeating device measurements."""

import argparse
import csv
import sys
from pathlib import Path

from fork.io import encode, read, require, sha, write

from .check import check
from .engine import solve, update
from .fixture import demo, table


def load(path):
    require(
        path.is_file() and not path.is_symlink() and path.stat().st_size <= 32_000_000,
        "Expected a regular study file of at most 32 MB",
    )
    return read(path)


def create(root):
    require(not root.exists() and not root.is_symlink(), "Use a new demonstration folder")
    text, inputs = demo()
    job = table(text, inputs)
    plan = solve(job)
    require(
        check(job, plan) == "needs_evidence" and plan["batch"] == ["zero.J13"], "Changed example"
    )
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    write(root / "sites.csv", text.encode())
    write(root / "meter.json", inputs)
    write(root / "study.json", job)
    write(root / "quote.json", plan)
    for label, y in [("low", "-0.12"), ("border", "0.00"), ("high", "0.16")]:
        obs = dict(
            format="fork.bridge-returns/1",
            parent=sha(plan),
            readings=[
                dict(id=plan["batch"][0], value=y, reference="Constructed calibration observation")
            ],
        )
        result = update(job, plan, obs, sha(plan))
        write(root / (label + ".json"), obs)
        print(f"  {y:>6} mΩ   {result['status']}")
    print("Simulation only. Retesting every site costs 25 credits. One midpoint reference costs 1.")
    print("Quote SHA-256", sha(plan))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--study", type=Path, help="Bounded graph in fork.bridge/1 format")
    src.add_argument("--csv", type=Path, help="Ordered site readings with a shared meter")
    src.add_argument("--demo", type=Path, help="Write a simulated study and three possible returns")
    p.add_argument(
        "--window",
        action="store_true",
        help="Exact affordable drift range for --csv, sensitivity only",
    )
    p.add_argument(
        "--jumps",
        type=int,
        default=0,
        help="Maximum number of unlocated breaks in the CSV drift bound",
    )
    p.add_argument("--meter", type=Path, help="Drift and acquisition assumptions for --csv")
    p.add_argument("--challenge", nargs="*", help="Exhibit a common transcript for these probe IDs")
    p.add_argument("--using", type=Path, help="Original quote, required with --returns")
    p.add_argument("--returns", type=Path, help="Cumulative readings through this attempt")
    p.add_argument("--previous-sha256", help="Latest independently pinned quote or decision digest")
    store = p.add_mutually_exclusive_group()
    store.add_argument("--out", type=Path)
    store.add_argument("--check", type=Path)
    p.add_argument("--gate", action="store_true", help="Only covered returns zero")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    try:
        trial = (args.using, args.returns, args.previous_sha256)
        require(bool(args.csv) == bool(args.meter), "Use --meter only with --csv")
        require(
            all(x is None for x in trial) or all(trial),
            "Supply plan, readings and previous digest together",
        )
        require(
            args.jumps == 0 or (args.csv and args.jumps > 0),
            "Use a positive jump count with CSV only",
        )
        if args.window:
            require(
                args.csv and not args.gate and not args.using and args.challenge is None,
                "Drift sensitivity requires CSV and cannot gate or assess",
            )
        if args.demo:
            require(
                args.challenge is None
                and not any((*trial, args.out, args.check, args.gate, args.json)),
                "Use --demo on its own",
            )
            create(args.demo)
            return 0
        if args.csv:
            require(
                args.csv.is_file()
                and not args.csv.is_symlink()
                and args.csv.stat().st_size <= 4_000_000,
                "Use a regular CSV file up to 4 MB",
            )
            text, meter = args.csv.read_text(encoding="utf-8-sig"), load(args.meter)
            job = table(text, meter)
        else:
            job = load(args.study)
        if args.window:
            from .window import window

            result = window(text, meter, args.jumps)
        elif args.jumps:
            from . import jumps

            if args.using:
                require(args.challenge is None, "Return to the original plan without --challenge")
                result = jumps.update(
                    text,
                    meter,
                    args.jumps,
                    load(args.using),
                    load(args.returns),
                    args.previous_sha256,
                )
            else:
                result = jumps.solve(text, meter, args.jumps, challenge=args.challenge)
        elif args.using:
            require(args.challenge is None, "Return to the original plan without --challenge")
            result = update(job, load(args.using), load(args.returns), args.previous_sha256)
        else:
            result = solve(job, challenge=args.challenge)
            if "lower_certificate" in result:
                check(job, result, challenge=args.challenge)
        if args.check:
            require(
                encode(result) == encode(load(args.check)), "Changed report, observations or inputs"
            )
        if args.out:
            write(args.out, result)
        if args.json:
            sys.stdout.buffer.write(encode(result))
        else:
            print(result["source"], "·", result["status"], "·", job["units"])
            if result.get("minimum_cost") is not None:
                print(
                    "Minimum worst-case cost", result["minimum_cost"], "· budget", result["budget"]
                )
            if args.window:
                print("First compatible drift", result.get("first_feasible"))
                if "last_affordable" in result:
                    print("Largest affordable drift per epoch", result["last_affordable"])
                    print(
                        "Beyond that bound the earlier plan exposes",
                        ", ".join(result["above_boundary"]["challenge"]["violates"]),
                    )
                if "reason" in result:
                    print(result["reason"])
            if "jumps" in result:
                print("Unknown jumps allowed", result["jumps"])
            if result.get("batch"):
                print("Least-cost batch", ", ".join(result["batch"]))
            if "spent" in result:
                print("Spent", result["spent"], "· remaining", result["remaining"])
            if "next" in result:
                a = result["next"]
                print("Proposed", a["id"], "· absolute error", a["error"], "· cost", a["cost"])
            if "challenge" in result:
                print("Exposed by challenge", ", ".join(result["challenge"]["violates"]) or "none")
                if "break_before" in result["challenge"]:
                    print("Break before", ", ".join(result["challenge"]["break_before"]))
            if "unreachable" in result:
                print("Unresolved even with all probes", ", ".join(result["unreachable"]))
            if "conflict" in result:
                print("Evidence conflict", result["conflict"])
            if "minimum_jumps" in result:
                print("Minimum jumps consistent with readings", result["minimum_jumps"])
            if "reason" in result and not args.window:
                print(result["reason"])
            if result.get("forced"):
                print("Forced above limit", ", ".join(result["forced"]))
            if result.get("reference_error"):
                print("Reference", result["reference_error"])
            print("SHA-256", sha(result))
            print("Conditional on the supplied contract. No authorization or instrument control.")
        return int(args.gate and result["status"] != "covered")
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        OSError,
        csv.Error,
        ArithmeticError,
        RecursionError,
    ) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
