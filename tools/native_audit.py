"""Capture host builds and exits separately from reproducible score generation."""

from __future__ import annotations

import argparse
import platform
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from bench import code_tree, digital, firmware
from fork.io import read, require, sha, write
from tools import short_score
from tools.cases import ROOT

R = ROOT / "results"
STORE = R / "native.json"
SOURCES = (
    "tools/native_audit.py",
    "tools/short_score.py",
    "bench/code_tree.py",
    "bench/digital.py",
    "bench/firmware.py",
    "fork/fixed.py",
    "fork/adc.py",
    "fork/code_tree.py",
    "fork/integer_score.py",
)


def now():
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def sources():
    keys = {k: sha256((ROOT / k).read_bytes()).hexdigest() for k in SOURCES}
    for group in ("short", "integer", "digital", "code-tree"):
        for path in sorted((R / group).glob("**/filter.h")):
            keys[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return keys


def expected():
    return {
        "integer": read(R / "integer/summary.json")["count"],
        "digital": read(R / "digital/summary.json")["checks"],
        "code-tree": sum(
            t["host_vectors"] for t in read(R / "code-tree/summary.json")["paths"].values()
        ),
        "short": read(R / "short/reading.json")["all_pairs"],
    }


def verify(doc):
    require(
        doc["format"] == "fork.c99-execution/1" and doc["sources"] == sources(),
        "Recorded implementation changed",
    )
    amounts = expected()
    require(len(doc["events"]) == 16 and doc["end"] >= doc["start"], "Incomplete run")
    events = doc["events"]
    for j, (key, n) in enumerate(amounts.items()):
        for i, flag in enumerate(("-O0", "-O2")):
            k = 4 * j + 2 * i
            build, test = events[k : k + 2]
            require(
                build["kind"] == "compile"
                and build["suite"] == test["suite"] == key
                and build["status"] == test["status"] == 0
                and flag in build["argv"]
                and build["executable"] == test["executable"]
                and test["kind"] == "check"
                and test["vectors"] == n,
                "Unpaired build or test",
            )
            require(
                events[4 * j + 1]["output"] == test["output"]
                and events[4 * j]["source"] == build["source"],
                "Optimization-dependent transcript",
            )
            if key == "short":
                require(
                    test["output"] == sha256(str(n).encode()).hexdigest(), "Incomplete enumeration"
                )
            else:
                wanted = read(R / key / "summary.json")
                require(
                    test["answers"] == wanted.get("expectations", wanted.get("outputs")),
                    "Host C predictions changed",
                )
    print("C99 execution ledger", doc["start"], doc["end"], amounts, flush=True)


def run(path):
    require(not path.exists(), "Choose a new path for a dated run")
    runner = subprocess.run
    info = runner(
        ["cc", "--version"], capture_output=True, text=True, check=True
    ).stdout.splitlines()[0]
    inputs = sources()
    start = now()
    events = []
    suite = ""

    def traced(argv, **opts):
        cwd = Path(opts["cwd"])
        if argv[0] == "cc":
            key = next(a for a in argv if a.endswith(".c"))
            digest = sha256((cwd / key).read_bytes()).hexdigest()
            result = runner(argv, **opts)
            binary = sha256((cwd / argv[-1]).read_bytes()).hexdigest()
            record = dict(kind="compile", source=digest, executable=binary, argv=argv)
        else:
            require(len(argv) == 1 and Path(argv[0]).parent == cwd, "Unexpected test program")
            binary = sha256(Path(argv[0]).read_bytes()).hexdigest()
            result = runner(argv, **opts)
            out = result.stdout
            payload = opts.get("input", b"")
            if isinstance(out, str):
                n = int(out)
                out = out.encode()
                decoded = None
            else:
                require(
                    set(out) <= {49, 50, 51} and payload.count(b"\n") == len(out),
                    "Malformed verdicts",
                )
                n = len(out)
                decoded = sha256(bytes(v - 48 for v in out)).hexdigest()
            record = dict(
                kind="check",
                executable=binary,
                output=sha256(out).hexdigest(),
                stdin=sha256(payload).hexdigest(),
                vectors=n,
                answers=decoded,
            )
        events.append(dict(record, utc=now(), suite=suite, status=result.returncode))
        return result

    with patch.object(subprocess, "run", traced):
        for label, task in (("integer", firmware), ("digital", digital), ("code-tree", code_tree)):
            suite = label
            task.run(task.DEST, native=True)
        suite = "short"
        short_score.run(native=True)
    doc = dict(
        format="fork.c99-execution/1",
        compiler=info,
        machine=platform.machine(),
        system=platform.system(),
        python=platform.python_version(),
        sources=inputs,
        start=start,
        end=now(),
        events=events,
        scope="Host build and check log. No external attestation or instrument execution.",
    )
    verify(doc)
    write(path, doc)
    require(sha(read(path)) == sha(doc), "Stored log changed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path)
    args = p.parse_args()
    if args.record:
        run(args.record)
    else:
        verify(read(STORE))
