"""Price simulated contrasts for 29 earlier headroom specifications under bounded transfer."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from fork.io import encode, require, sha, write

from ..order_margin.__main__ import decimal
from .calculate import saved
from .transfer import analyze, assemble, capacity, curve, milliohms, parse, quote


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--slack-mohm", default="50", help="Within-job departure from order, in mΩ")
    p.add_argument(
        "--spread-mohm", default="0", help="Between-job difference at identical histories, in mΩ"
    )
    p.add_argument("--budget", type=int, help="Return largest tolerated spread at this price")
    p.add_argument("--study", action="store_true", help="Recompute all stored sensitivity curves")
    p.add_argument("--json", action="store_true")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--out", type=Path)
    g.add_argument("--check", type=Path)
    args = p.parse_args()
    try:
        groups = assemble()
        if args.study:
            require(
                args.budget is None and args.slack_mohm == "50" and args.spread_mohm == "0",
                "Study parameters are pinned",
            )
            data = analyze(groups)
            require(encode(data) == encode(saved("transfers")), "Study replay differs")
            lines = [f"Residual {d} mΩ  {row['bills']}" for d, row in data["counts"].items()]
        else:
            d, s = map(parse, (args.slack_mohm, args.spread_mohm))
            report = quote(groups, d, s, audit=True)
            data = dict(
                format="fork.shared-quote/1",
                scope="Illustrative budgets only. No new permission or actuation.",
                endpoints=sha(saved("prices")),
                slack_mohm=milliohms(d),
                spread_mohm=milliohms(s),
                result=report,
            )
            lines = [
                f"{report['contrasts']} further contrasts   ·   {report['resets']} separate reset runs",
                f"Residual {args.slack_mohm} mΩ   ·   cross-job difference {args.spread_mohm} mΩ",
            ]
            if args.budget is not None:
                bound = capacity(curve(groups, d), args.budget)
                data.update(budget=args.budget, maximum_spread_mohm=bound)
                text = bound if isinstance(bound, str) else f"{decimal(bound)} mΩ (rounded down)"
                lines.append(f"Maximum difference for {args.budget} contrasts   {text}")
            lines.append(
                "All 29 original headroom requirements, ordered references, six separate network groups."
            )
        if args.check:
            require(
                args.check.is_file()
                and not args.check.is_symlink()
                and args.check.read_bytes() == encode(data),
                "Different query or report",
            )
        if args.out:
            write(args.out, data)
        if args.json:
            sys.stdout.buffer.write(encode(data))
        else:
            print(
                *lines,
                "Simulation only. A separate grant is required. No instrument operation.",
                sep="\n",
            )
    except (ArithmeticError, KeyError, TypeError, OSError, ValueError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
