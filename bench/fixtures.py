"""Independent numerical circuit fixtures for the stress study.

Generation uses circuit elements directly, with no call to Fork's atom or model
implementations. Every element list can be loaded independently in ngspice.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from random import Random

from fork.io import read, require, sha, write
from fork.spice import deck, measure, number
from tools.cases import ROOT

PLAN = ROOT / "research/boards-plan.json"
BASE = ROOT / "results/boards"


def make(index, jitter):
    config = read(PLAN)
    family = config["families"][index]
    rng = Random(config["seed"] + 100 * index + jitter)
    a = rng.randrange(7200, 8801)
    b = rng.randrange(72600, 87501)
    hz = dict(
        low=200,
        start=1000,
        a=a,
        b=b,
        ga=1.02 * a,
        gb=1.02 * b,
        mid=16000,
        spare=35000,
        end=150000,
        high=400000,
    )
    main, other = ("a", "b") if jitter % 4 < 2 else ("b", "a")
    # A lead, a contact and one independent hidden network.
    r = rng.uniform(9.6, 13.1)
    lead = rng.uniform(8.5e-9, 20e-9)
    node = 0
    elements = []

    def branch(c, i, j, value):
        left = "port" if not i else f"p{i}"
        right = "0" if j is None else f"p{j}"
        elements.append(f"{c}{len(elements) + 1} {left} {right} {number(value)}")

    def add_series(elements_in_section, *, last=False):
        nonlocal node
        for c, value in elements_in_section.items():
            branch(c, node, None if last else node + 1, value)
        node += 1

    add_series({"R": r * 1e-3})
    add_series({"L": lead})
    if family == "contact":
        z = rng.uniform(0.3, 2.8) * 1e-3
        add_series({"R": z, "C": 1 / (math.tau * rng.uniform(200, 4000) * z)}, last=True)
    elif family == "ladder":
        # A terminated two-node Cauer RC ladder, with an interior node absent
        # from the inference grammar. Effective DC resistance is below 10 mOhm.
        branch("R", node, None, rng.uniform(5, 10) * 1e-3)
        branch("C", node, None, rng.uniform(0.002, 0.01))
        branch("R", node, node + 1, rng.uniform(1, 3) * 1e-3)
        branch("R", node + 1, None, rng.uniform(3, 10) * 1e-3)
        branch("C", node + 1, None, rng.uniform(0.008, 0.025))
    else:
        q = {"resonant": 22, "split": 22, "sharp": 420, "overload": 22}[family]
        z = rng.uniform(9.0, 19.5) if family != "overload" else rng.uniform(31, 45)
        freq = (
            hz[main] * rng.uniform(0.994, 1.006)
            if q == 22
            else hz[main] * rng.uniform(0.9999, 1.0001)
        )
        peaks = [(z, freq)]
        if family == "split":
            peaks = [(0.56 * z, freq), (0.44 * z, hz[other] * rng.uniform(0.993, 1.007))]
        for i, (z, f) in enumerate(peaks, 1):
            r0 = z / 1000
            # A passive parallel tank with prescribed 3dB quality factor.
            add_series(
                {"R": r0, "C": q / (math.tau * f * r0), "L": r0 / (math.tau * f * q)},
                last=i == len(peaks),
            )
    return dict(
        tones_hz=hz,
        load_rms_A={main: 3, other: 2},
        guards=bool(jitter % 2),
        elements=elements,
        family=family,
        jitter=jitter,
    )


def samples(index):
    config = read(PLAN)
    cases = [(i, k) for i in range(len(config["families"])) for k in range(config["per_family"])]
    Random(config["seed"] + 99).shuffle(cases)
    return cases[index]


def generate(folder, simulate):
    config = read(PLAN)
    all_files = {}
    count = len(config["families"]) * config["per_family"]
    for i in range(count):
        key = f"board-{i:02}"
        base = folder / key
        data = make(*samples(i))
        hz = [v for k, v in sorted(data["tones_hz"].items())]
        name = base / "instrument.json"
        netlist = deck(data["elements"], hz).encode()
        if simulate:
            write(base / "reference.cir", netlist)
            if not name.exists():
                y = measure(data["elements"], hz)
                measured = {
                    k + "." + c: str(v)
                    for k, ab in zip(
                        sorted(data["tones_hz"]), zip(y[::2], y[1::2], strict=True), strict=True
                    )
                    for c, v in zip(("re", "im"), ab, strict=True)
                }
                write(
                    name,
                    dict(
                        format="fork.fixture/1",
                        source="synthetic",
                        simulator="ngspice AC, one-ampere normalization",
                        case=key,
                        specification=data,
                        values_mohm=measured,
                    ),
                )
        obj = read(name)
        require(
            obj["source"] == "synthetic"
            and obj["case"] == key
            and sha(obj["specification"]) == sha(data)
            and (base / "reference.cir").read_bytes() == netlist,
            "Fixture or deck changed",
        )
        require(
            set(obj["values_mohm"])
            == {k + "." + c for k in data["tones_hz"] for c in ("re", "im")},
            "Incomplete simulation",
        )
        all_files[key] = sha(obj)
        if simulate:
            print(key, all_files[key][:10], flush=True)
    doc = dict(format="fork.fixtures/1", plan=sha(config), fixtures=all_files)
    if simulate:
        write(folder / "fixtures.json", doc)
    else:
        require(doc == read(folder / "fixtures.json"), "Input catalog changed")
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=BASE)
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    print(sha(generate(a.folder, a.generate)))
