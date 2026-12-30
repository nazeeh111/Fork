"""Close the integer timing brackets left by a single-filter analysis."""

from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random

from fork.code_tree import check_tree, code_header, solve
from fork.io import read, require, sha, write
from tools.cases import ROOT

from .clocked import DEST as CLOCK
from .digital import DEST as DIGITAL
from .firmware import PIN as CLOCK_PIN
from .firmware import host

PIN = "21f8e0cdf64e8ed7bbc4445b4e6c36dfa7a8e1a16ae547957399d26350917b19"
PLAN = ROOT / "research/code-tree-plan.json"
DEST = ROOT / "results/code-tree"


def test_vectors(node, box):
    if "tick" in node:
        k = node["tick"] - 2
        a, b = box[k]
        for child, interval in (("left", (a, node["cut"])), ("right", (node["cut"] + 1, b))):
            updated = list(box)
            updated[k] = interval
            yield from test_vectors(node[child], updated)
    else:
        rng = Random(827)

        def expectations(c):
            value = -sum(i * j for i, j in zip(node["weights"], c, strict=True))
            return int(value > node["pass_max"]) + 2 * int(value < node["fail_min"])

        for c in product(*box):
            yield c, expectations(c)
        for _ in range(512):
            c = tuple(rng.randint(a, b) for a, b in box)
            yield c, expectations(c)


def run(folder, *, make=False, native=False):
    require(sha256(PLAN.read_bytes()).hexdigest() == PIN, "Code study plan changed")
    summary = read(DIGITAL / "summary.json")
    original = read(CLOCK / "assignments.json")
    require(sha(original) == CLOCK_PIN, "Different monitor study")
    cases = {}
    batch = []
    vectors = []
    truth = []
    for key, meta in summary["rows"].items():
        if meta["exact"]:
            continue
        initial = read(CLOCK / "plans" / (key + ".json"))
        adc = read(DIGITAL / key / "receipt.json")
        require(
            sha(initial) == original["assignments"][key]["proof"] and sha(adc) == meta["receipt"],
            "Unpinned clock or digital artifact",
        )
        args = (initial["spec"], initial["clock"], adc, (DIGITAL / key / "filter.h").read_bytes())
        path = folder / key
        if make and not (path / "tree.json").exists():
            print("Refine", key, flush=True)
            write(path / "tree.json", solve(*args))
        doc = read(path / "tree.json")
        result = check_tree(*args, doc)
        count = 0
        if result["status"] == "separated":
            labels, raw = code_header(*args, doc)
            if make:
                write(path / "filter.h", raw)
            require(raw == (path / "filter.h").read_bytes(), "Different code tree")
            width = result["earliest_tick"] - 1
            for c, v in test_vectors(result["program"], [(0, result["max_code"])] * width):
                if native:
                    vectors.append(f"{len(batch)} {width} {' '.join(map(str, c))}\n")
                truth.append(v)
                count += 1
            batch.append((key, labels, raw))
        cases[key] = dict(
            receipt=sha(doc),
            status=result["status"],
            tick=result["earliest_tick"],
            relaxed=result["relaxation_overlap"],
            nodes=result["nodes"],
            host_vectors=count,
        )
        print(key, cases[key], flush=True)
    if native and batch:
        host(batch, vectors, truth)
    confirmed = sum(k["status"] == "obstructed" for k in cases.values())
    solved = sum(k["status"] == "separated" for k in cases.values())
    counts = summary["summary"]
    rows = dict(
        n=counts["n"],
        exact=counts["exact"] + confirmed + solved,
        delay_proved=counts["outcomes"]["delay_proved"] + confirmed,
        tree_separators=solved,
    )
    obj = dict(
        format="fork.tree-study/1",
        digital=sha(summary),
        plan=PIN,
        paths=cases,
        summary=rows,
        outputs=sha256(bytes(truth)).hexdigest(),
    )
    if make:
        write(folder / "summary.json", obj)
    require(sha(read(folder / "summary.json")) == sha(obj), "Code analysis changed")
    print(rows, flush=True)
    return obj


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--generate", action="store_true")
    p.add_argument("--native", action="store_true")
    a = p.parse_args()
    run(a.folder, make=a.generate, native=a.native)
