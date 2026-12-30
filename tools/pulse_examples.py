"""Portable synthetic example and the independently checked integer case."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from fork import replan
from fork.clocked import as_monitor, check_clock
from fork.fixed import package
from fork.io import Q, q, read, require, sha, write
from fork.obligations import choose, verify
from fork.pulse import plan
from fork.step import check_plan
from fork.stream import UNIT, check_stream, enclose, evaluate
from fork.transient import export

from .cases import ROOT

R = ROOT / "results"


def specimen(home=ROOT / "examples" / "step", create=False):
    def file(name, expected):
        path = home / name
        if create:
            write(path, expected)
        require(
            (path.read_bytes() if isinstance(expected, bytes) else read(path)) == expected,
            "Different example " + name,
        )

    s = read(R / "stream/model.json")
    t = read(R / "clock/plans/model.json")
    spec = s["spec"]
    stream = s["document"]
    clock = t["clock"]
    require(t["spec"] == spec and spec["source"] == "synthetic", "Different timing example")
    check_stream(spec, stream)
    check_clock(spec, clock)
    file("spec.json", spec)
    file("stream.json", stream)
    file("clock.json", clock)
    file("plan.json", plan(spec))
    check_plan(spec, read(home / "plan.json"))
    file("decision.json", choose(spec))
    verify(spec, read(home / "decision.json"))
    for name, monitor in (("stream", stream), ("clock", as_monitor(spec, clock))):
        for world in ("passing", "failing"):
            witness = stream["proof"]["lower"]
            filt = monitor["result"]["filter"]
            scale = filt["scale"]
            stride = witness["scale"] // scale
            low, high = enclose(witness[world], witness["scale"] * spec["horizon"])
            values = {}
            for row in filt["samples"]:
                k = row["tick"] * stride
                values[str(row["tick"])] = str(q(spec["rest_mv"]) - Q(low[k] + high[k], 2 * UNIT))
            sample = dict(artifact=sha(monitor), question=sha(spec), voltage_mv=values)
            file(name + "-" + world + ".json", sample)
            r = evaluate(spec, monitor, sample)
            require(
                r["failure_margin_excluded"] == (world == "passing")
                and r["pass_margin_excluded"] == (world == "failing"),
                "Filter contradicts the physical pair",
            )
    package(spec, clock, home / "integer", create=create, quantum_uv=1000)
    with TemporaryDirectory() as d:
        export(spec, stream, d)
        for k in ("passing", "failing"):
            a = k + ".cir"
            require(
                (Path(d) / a).read_text() == (R / "stream/replay" / a).read_text(),
                "Changed step replay",
            )
    return spec


def digitized(key="tn10-p13", home=ROOT / "examples" / "codes", create=False):
    item = read(R / "clock/plans" / (key + ".json"))
    spec = item["spec"]
    clock = item["clock"]
    if create:
        write(home / "spec.json", spec)
        write(home / "clock.json", clock)
        path = R / "digital" / key
        tree = R / "code-tree" / key
        bundle = dict(
            digital=read(path / "receipt.json"),
            fallback=(path / "filter.h").read_text(),
            tree=read(tree / "tree.json"),
            header=(tree / "filter.h").read_text(),
        )
        replan.save_checked(spec, clock, bundle, home / "digital")
    require(
        read(home / "spec.json") == spec and read(home / "clock.json") == clock,
        "Changed lattice pilot",
    )
    r = replan.inspect(spec, clock, home / "digital")
    require(r["uses_tree"] and r["by_tick"] == 5 and r["exact"], "Unexpected timing")
    return r


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    print(specimen(create=a.generate)["id"])
    print(digitized(create=a.generate))
