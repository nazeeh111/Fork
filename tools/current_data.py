"""Reconstruct the transformed commands from only the licensed PPK2 exports.

The large recordings stay in a private directory. Network use requires an
explicit --download flag. The current function never opens packets or native
profiler sessions. Only short integer design proposals leave the loader.
"""

from __future__ import annotations

import argparse
import gzip
import io
import urllib.request
from decimal import Decimal
from hashlib import sha1, sha256
from pathlib import Path
from urllib.parse import quote

from fork.io import read, require, sha, write

from .cases import ROOT

INDEX = ROOT / "data/current/index.json"
PLAN = ROOT / "research/calibration-plan.json"
OUTPUT = ROOT / "results/current/loads.json"
INDEX_HASH = "436687351996b296df72a1163e4005b78cd68c404ffefaa5bf1e154eaa87653c"
PLAN_HASH = "3bbaf6952e756bd8f155c5da15fb271a8e4b6e8560ad0047fd16d6bb21b617c8"


def register():
    require(
        sha256(INDEX.read_bytes()).hexdigest() == INDEX_HASH
        and sha256(PLAN.read_bytes()).hexdigest() == PLAN_HASH,
        "Revision or protocol differs",
    )
    return read(INDEX)


def verified(data, meta):
    require(
        len(data) == meta["nbytes"]
        and sha256(data).hexdigest() == meta["sha256"]
        and sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == meta["blob"],
        "Current export hash mismatch",
    )


def payload(directory, archive, name, download):
    meta = archive["files"][name]
    path = directory / (name + ".gz")
    require(not path.is_symlink(), "No input links")
    if path.is_file():
        with gzip.open(path, "rb") as h:
            data = h.read(meta["nbytes"] + 1)
    else:
        require(download, "Missing PPK2 export. Run python -m tools.current_data --download once.")
        link = (
            "https://raw.githubusercontent.com/"
            + archive["repository"]
            + "/"
            + archive["revision"]
            + "/"
            + quote(meta["path"])
        )
        with urllib.request.urlopen(link, timeout=240) as response:
            data = response.read(meta["nbytes"] + 1)
        verified(data, meta)
        write(path, gzip.compress(data, compresslevel=2, mtime=0))
    verified(data, meta)
    return data


def extract(data):
    source = io.BytesIO(data)
    require(source.readline().strip() == b"Timestamp(ms),Current(uA)", "Unexpected PPK2 columns")
    bins = []
    total = 0
    count = 0
    clock = 0
    irregular = 0
    for row in source:
        raw, amp = row.strip().split(b",")
        t = Decimal(raw.decode("ascii")) * 100
        require(t == int(t) and t >= clock, "Invalid sample clock")
        irregular += int(count > 0 and int(t) - clock != 1)
        clock = int(t)
        v = Decimal(amp.decode("ascii")) * 1000
        require(v == int(v), "Use finer resolution than nanoamperes")
        total += int(v)
        count += 1
        if count % 20 == 0:
            bins.append(total)
            total = 0
    loads = []
    for j in range(4):
        a, b = len(bins) * j // 4, len(bins) * (j + 1) // 4
        k = max(range(a, b), key=bins.__getitem__)
        start = min(max(a, k - 5), b - 12)
        height = bins[k]
        require(height > 0 and a <= start <= k < start + 12 <= b, "Missing positive load")
        amps = [(100 * max(0, r) + height) // (2 * height) for r in bins[start : start + 12]]
        loads.append(
            dict(
                quarter=j + 1,
                first_row=20 * start + 1,
                peak_bin=k - start + 1,
                load_ma=[*amps, 0, 0, 0, 0],
            )
        )
    return dict(
        rows=count,
        discarded=count % 20,
        nonstandard_intervals=irregular,
        last_tick=clock,
        commands=loads,
    )


def run(folder, *, download=False, record=None):
    src = register()
    verified((INDEX.parent / "LICENSE.txt").read_bytes(), src["files"]["LICENSE"])
    profiles = {}
    for name in sorted(src["files"]):
        if name.endswith(".csv"):
            result = extract(payload(folder, src, name, download))
            print(name, result["rows"], result["nonstandard_intervals"], flush=True)
            profiles[name] = result
    report = dict(
        format="fork.current-commands/1",
        plan=PLAN_HASH,
        origin=INDEX_HASH,
        records=profiles,
        attribution="Adapted from the OpenThread Sleepy End Device power consumption archive by xaver-zak, CC BY-SA 4.0. See data/current. Normalized loads, not raw samples.",
    )
    if record:
        write(record, report)
    require(read(record or OUTPUT) == report, "Transformed workload differs")
    print("Command digest", sha(report))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "work/open-current")
    p.add_argument("--record", type=Path)
    p.add_argument("--download", action="store_true")
    a = p.parse_args()
    run(a.folder, download=a.download, record=a.record)
