"""Verify previously frozen pulse targets and cross-simulator timing results."""

from __future__ import annotations

import argparse
from hashlib import sha256

from fork.io import q, read, require, sha
from fork.transient import exact

from .cases import ROOT
from .pulse_examples import digitized, specimen
from .short_score import run as short_check

R = ROOT / "results"
LOCKS = {
    "pulse": (
        "d55c018ede3c529c5c1a322abf7969038f322b5316f7826fe46c2abacf6cea66",
        "0a07c6578d8ec954a6c8481aa751ae7b7f0f0da52fd17144d7ace11955edf509",
    ),
    "leaf": (
        "1e2dbe8eb598a454a48e751de7e72abc84ecb404d4bc5855eded3ce53ef65284",
        "5aaac9564771947cb9e04acdce6a69a1bd8f4e81930b9588434fb133ad259fc1",
    ),
}
CHECKS = {
    "stream/summary": "e68a4d4b0f389ffa652b8ef9fb7af6aa4e2a194818a8186e2fd7828327a931f8",
    "clock/score": "95ec7934a1a646207c7f5eeebed56d3f90bef7d7f67587fbda074f4e80741529",
    "integer/summary": "68c2917602bbe20ff61951c2d91aafa0cbc000779c9bd67bec721a19fe5b55c3",
    "digital/summary": "e3f697ab21d3edd98036e941e036be27e277b789fc94c19d205d56b5c08af575",
    "code-tree/summary": "fc307cfadc4673db4c997e78ad4611fbee41d6b919250e49d814ead4408bdd9a",
    "short/certificate": "3f5202bd334611a4a4002a501b918b932a42d94a1dcfd0fc8e287859f668cc61",
    "reprice/summary": "473da2e7c5d6fe7522d1e8bca5101be10b30101c6d066a895f6ba82c31063148",
    "detune/summary": "9c01e930851125cea5d43826b508e571a0e4f1c6c306ac8f5d8de536736cf199",
    "matched/summary": "baa6845e7e0bb5c5e09c9e62b5428b2cb731b0be637b6748b4a05817e1bbcd5d",
}


def integrity():
    for path, pin in CHECKS.items():
        require(sha(read(R / (path + ".json"))) == pin, "Study result differs at " + path)
    for name, (lock, score) in LOCKS.items():
        folder = R / name
        meta = read(folder / "locks.json")
        require(
            sha(meta) == lock and sha(read(folder / "score.json")) == score,
            "Study locks changed for " + name,
        )
        for k in ("training", "assignments", "predictions"):
            if k in meta:
                require(sha(read(folder / (k + ".json"))) == meta[k], "Forecast differs at " + k)
        scorer = ROOT / "bench" / (name + "_score.py")
        require(sha256(scorer.read_bytes()).hexdigest() == meta["scorer_sha256"], "Scorer changed")
    print(
        "Matched both pulse studies, forecasts, metric code and timing records to their locks",
        flush=True,
    )


def traces():
    spec = specimen()
    digitized()
    obj = read(R / "stream/model.json")["document"]
    a = read(R / "stream/replay/ngspice.json")
    require(a["artifact"] == sha(obj), "Detached ngspice circuit")
    width = spec["period_ms"] / (1000 * obj["proof"]["lower"]["scale"])
    for key in ("passing", "failing"):
        world = a["worlds"][key]
        source = obj["proof"]["lower"][key]
        worst = max(
            abs(float(q(v)) - exact(source, float(q(t)) / width))
            for t, v in zip(a["times_s"], world["drop_mv"], strict=True)
        )
        require(
            worst < 0.00008 and abs(worst - float(q(world["max_error_mv"]))) < 1e-7,
            "Transient differs from exact transfer function",
        )
    print("Replayed pulse, integer and clock examples and both saved transient traces", flush=True)


def verify(full=False, native=False):
    from .native_audit import STORE
    from .native_audit import verify as verify_builds

    integrity()
    verify_builds(read(STORE))
    traces()
    short_check(native=native)
    if full:
        from bench import clocked, detune, reprice, stream

        from .legacy import run

        for name in ("pulse", "leaf"):
            folder = R / name
            run(
                "bench." + name + "_score",
                "--folder",
                str(folder),
                "--expected",
                read(folder / "locks.json")["predictions"],
                "--deep",
            )
            print("Recomputed", name, "inputs, pilot choices, bounds and scores", flush=True)
        reprice.run(R / "reprice")
        stream.run(R / "stream")
        clocked.replay(R / "clock")
        detune.run(R / "detune")
    if full or native:
        from bench import code_tree, digital, firmware

        firmware.run(R / "integer", native=native)
        digital.run(R / "digital", native=native)
        code_tree.run(R / "code-tree", native=native)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", action="store_true")
    p.add_argument("--native", action="store_true")
    a = p.parse_args()
    verify(a.full, a.native)
