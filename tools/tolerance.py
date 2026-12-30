"""A design where certifying a hidden-impedance allowance changes the optimal test."""

from __future__ import annotations

from fork import check, verify
from fork.expand import expand
from fork.io import read, require, sha, write

from .cases import ROOT, export, rail


def input_case():
    x = rail()
    x["design"]["id"] = "drive-connector"
    x["design"]["plant"]["blocks"] = x["design"]["plant"]["blocks"][:2]
    x["design"]["condition"] = x["evidence"]["condition"] = (
        "Eight-tone contact acceptance at one temperature"
    )
    x["evidence"]["reference"] = (
        "Calculated contact and series trace. Added unmodeled structure is budgeted separately."
    )
    for o in x["evidence"]["observations"]:
        if o["channel"].endswith(".re"):
            o["value"] = "16.5"
    return x


def run():
    x = input_case()
    output = ROOT / "results/contact"
    export(x, ROOT / "examples/contact")
    parent = output / "receipt.json"
    if not parent.is_file():
        write(parent, verify(**x))
    doc = read(parent)
    check(doc, **x)
    for i, val in enumerate(
        [
            "0",
            ".001",
            ".0038",
            ".004",
            ".05",
            ".0738",
            ".074",
            ".10",
            ".20",
            ".35",
            ".5",
            "1",
            "5",
            "50",
        ]
    ):
        out = output / "samples" / f"{i:02}.json"
        if not out.exists():
            d = expand(doc, val) if i else doc
            write(out, dict(input=sha(doc), radius=val, certificate=d))
        saved = read(out)
        require(sha(doc) == saved["input"] and saved["radius"] == val, "Parent changed")
        child = saved["certificate"]
        plan = check(child)["plan"]
        print(
            val,
            plan["status"],
            plan["fixed_minimum"],
            plan["adaptive_lower"],
            plan["batch"],
            plan["upper_crossing_width"],
            flush=True,
        )


if __name__ == "__main__":
    run()
