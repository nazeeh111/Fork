"""Audit a fixed Fork release against bounded departures from ordered histories."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from fork.io import encode, q, read, require, write
from fork.trace_files import decimal as exact

from .audit import assess, check, load_case


def decimal(value, *, up=False, digits=6):
    # Never round a displayed tolerance upward or an upper bound downward.
    if value is None:
        return "unbounded"
    a = q(value) * 10**digits
    n = -((-a.numerator) // a.denominator) if up else a.numerator // a.denominator
    whole, frac = divmod(abs(n), 10**digits)
    return ("-" if n < 0 else "") + f"{whole}.{frac:0{digits}d}"


def lines(doc):
    result = doc["result"]
    threshold = result["tolerance_mohm"]
    yield f"{result['status'].upper()}   ·   {doc['source']}   ·   order assumption"
    yield "Tolerated residual   " + (
        f"{decimal(threshold)} mΩ  (rounded down)"
        if threshold is not None
        else "No bound needed on the residual"
    )
    yield f"Requested residual   {doc['slack_mohm']} mΩ"
    peak = result["peak_upper_mv"]
    yield (
        "Peak slot mean       "
        + (f"≤ {decimal(peak, up=True)} mV" if peak is not None else "no finite upper bound")
        + f"   ·   limit {doc['limit_mv']} mV"
    )
    models = doc["models"]
    if models is not None:
        slot = models["breach_slot"]
        yield (
            f"Slot {slot}   {decimal(models['ordered_mv'][slot - 1], up=True)} mV under "
            f"the ordered model, {decimal(models['adverse_mv'][slot - 1])} mV under the alternative"
        )
        yield "Exposed slots        " + ", ".join(map(str, result["exposed_slots"]))
        if result["unavailable"]:
            yield "Cannot cover         " + ", ".join(map(str, result["unavailable"]))
        if result["necessary_matches"]:
            yield "Exact matches needed " + ", ".join(map(str, result["necessary_matches"]))
        for row in result["rows"]:
            m = row["match"]
            if row["requirement"] == "no_unused_exact_match":
                yield f"  Slot {row['slot']}   no unused exact match in the fixture"
            elif row["requirement"] == "insufficient_precision":
                yield (
                    f"  Slot {row['slot']}   needs error ≤ {exact(row['maximum_error_mv'])} mV"
                    f" at {exact(m['read_ma'])} mA, available ±{exact(m['error_mv'])} mV"
                )
            elif row["requirement"] == "matched_contrast":
                yield (
                    f"  Slot {row['slot']}   read at {exact(m['read_ma'])} mA with ±{exact(m['error_mv'])} mV error"
                    f"   ·   consistent contrast ≤ {decimal(m['sufficient_at_most_mv'])} mV"
                )
    if result["minimum_extra_contrasts"] is not None:
        yield (
            f"Additional contrasts {result['minimum_extra_contrasts']}   ·   "
            f"{result['minimum_reset_runs']} reset runs   ·   "
            f"unused budget {result['unused_budget']}"
        )
    yield "Contrast   combined mean minus history-only and read-only means, with separate resets"
    yield "Error must cover the complete difference, including timing, drift and offsets."
    yield "Cost criterion   cover every ordered response compatible with prior evidence."
    yield "Advisory only. No new permission, instrument command or release."


def options(p):
    p.add_argument("--slack-mohm", required=True, help="Nonnegative milliohms or unlimited")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--out", type=Path, help="New audit receipt")
    g.add_argument("--check", type=Path, help="Verify saved receipt against original files")
    p.add_argument("--json", action="store_true")
    p.add_argument(
        "--gate", action="store_true", help="Exit zero only if the old evidence still suffices"
    )


def evaluate(rec, a):
    if a.check:
        require(
            a.check.is_file() and not a.check.is_symlink() and a.check.stat().st_size <= 24_000_000,
            "Use a regular receipt up to 24 MB",
        )
        data = read(a.check)
        check(rec, a.slack_mohm, data)
    else:
        data = assess(rec, a.slack_mohm)
        require(len(encode(data)) <= 24_000_000, "Reduce the number of histories")
        if a.out:
            write(a.out, data)
    if a.json:
        sys.stdout.buffer.write(encode(data))
    else:
        print(chr(10).join(lines(data)))
    return data


def main(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__,
        epilog="In the portable edition, run without arguments for two simulated cases.",
    )
    p.add_argument("job", type=Path)
    p.add_argument("step", type=Path, help="Directory with decision.json and verified.csv")
    options(p)
    a = p.parse_args(argv)
    try:
        status = evaluate(load_case(a.job, a.step), a)["result"]["status"]
        return int(a.gate and status != "retained")
    except (ValueError, ArithmeticError, OSError, KeyError, TypeError, IndexError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
