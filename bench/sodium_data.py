"""Read-only voltage masks for CC0 Hakadi HPPC logs.

The source files are public. Temporal barriers constrain the evaluation code,
not access by an adversary who already holds the raw archive.
"""

from __future__ import annotations

import csv
import gzip
import io
from decimal import Decimal
from hashlib import sha1, sha256
from itertools import groupby

from fork.io import read, require
from tools.cases import ROOT

SOURCE = ROOT / "data/sodium"
PLAN = ROOT / "research/sodium-plan.json"
PLAN_HASH = "d6ec527cff522a2d5c04747982ca12208dd83f9b337ecd9921fd19f1df71b93a"
HEADER = ["step", "mode", "time", "voltage", "current"]


def sources():
    require(sha256(PLAN.read_bytes()).hexdigest() == PLAN_HASH, "Study plan changed")
    path = SOURCE / "index.json"
    require(sha256(path.read_bytes()).hexdigest() == read(PLAN)["index"], "Source manifest changed")
    m = read(path)
    require(m["license"] == "CC0-1.0" and len(m["files"]) == 9, "Permission or inventory changed")
    h = m["files"]["LICENSE"]["sha256"]
    require(
        sha256((SOURCE / "LICENSE.txt").read_bytes()).hexdigest() == h, "Check the source terms"
    )
    return [(k, v) for k, v in sorted(m["files"].items()) if k.endswith(".csv")]


def csv_rows(name, entry):
    path = SOURCE / (name + ".gz")
    require(not path.is_symlink() and path.stat().st_size < 5_000_000, "Unexpected compressed log")
    with gzip.open(path, "rb") as f:
        data = f.read(entry["bytes"] + 1)
    git = sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()
    require(
        git == entry["blob"]
        and len(data) == entry["bytes"]
        and sha256(data).hexdigest() == entry["sha256"],
        "Unexpected HPPC log",
    )
    return csv.reader(io.StringIO(data.decode("ascii")))


def visible(stage):
    if stage == "pilot":
        return (0, 1)
    if stage == "forecast":
        return tuple(range(10))
    require(stage == "score", "Unknown mask")
    return tuple(range(11))


def quantity(s):
    return round(Decimal(s) * 1000000)


def masked(rows, stem, stage):
    allowed = visible(stage)
    require(next(rows) == HEADER, "Changed measurement header")
    result = {}
    total = 0
    repeats = 0
    rest = None
    for key, group in groupby(rows, key=lambda z: tuple(z[:2])):
        if key == ("step", "mode"):
            for row in group:
                require(row == HEADER and total == 0, "Unexpected reset")
                repeats += 1
            rest = None
            continue
        t, m = map(int, key)
        if m != 2 or t % 6 != 3:
            for r in group:
                total += 1
                rest = r
            continue
        require(rest is not None and t in range(3, 58, 6), "Unbounded or unknown step")
        name = stem + f"_step{t:02d}"
        require(name not in result, "Reused discharge start")
        block = list(group)
        require(len(block) >= 50, "Short holdout. Keep the case and revise the missingness audit.")
        voltage = [quantity((block[5 * j - 1] if j else rest)[3]) for j in allowed]
        z = dict(cell=stem[0], uv=voltage, step=t)
        if stage == "score":
            elapsed = [int(block[5 * j - 1][2]) - int(rest[2]) for j in range(1, 11)]
            amps = [quantity(block[5 * j - 1][4]) for j in range(1, 11)]
            z["audit"] = dict(
                row=total + 1,
                elapsed_ms=elapsed,
                pulse_ua=[min(amps), max(amps)],
                reference_ua=quantity(rest[4]),
                size=len(block),
            )
        result[name] = z
        rest = block[-1]
        total += len(block)
    require(len(result) == 10, "Mode-only onset count changed")
    return result, dict(rows=total, duplicate_headers=repeats)


def frames(stage):
    cases = {}
    files = {}
    for name, entry in sources():
        stem = name.split("1500mah_")[1][:-4]
        d, metadata = masked(csv_rows(name, entry), stem, stage)
        require(not set(d) & set(cases), "ID collision")
        cases.update(d)
        files[stem] = metadata
    return cases, files
