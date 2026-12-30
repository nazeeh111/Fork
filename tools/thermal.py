"""Export and run the portable thermal adapter."""

from __future__ import annotations

import argparse
from pathlib import Path

from fork import check, verify
from fork.identify import check_identification, identify
from fork.io import read, require, write
from integrations.thermal import exact_demo, make

from .cases import ROOT, export


def run(root, generate):
    for key, make_input in [("thermal", make), ("telemetry", exact_demo)]:
        inp = make_input()
        src = root / "examples" / key
        path = root / "results" / key
        if generate:
            export(inp, src)
            if not (path / "receipt.json").exists():
                doc = verify(**inp, steps=10)
                write(path / "receipt.json", doc)
        for item, data in inp.items():
            require(read(src / (item + ".json")) == data, "Interface changed")
        doc = read(path / "receipt.json")
        result = check(doc, **inp)
        print(
            key,
            result["status"],
            result["claim"],
            result["plan"]["status"],
            result["plan"]["request"],
            flush=True,
        )
        if generate:
            write(path / "identify.json", identify(doc))
        cost = check_identification(doc, read(path / "identify.json"))
        print(
            key,
            "exact",
            cost["status"],
            cost["minimum"],
            cost.get("affine_dimension"),
            cost.get("upper", {}).get("formula"),
            flush=True,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.root, a.generate)
