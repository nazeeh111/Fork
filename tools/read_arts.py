"""Unmodified ARTS-Lab pulse subset. Download on request, verify and replay offline.

Raw data released by ARTS-Lab under CC BY-SA 4.0. No upstream code is loaded.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fork.io import read, require, write
from tools.cases import ROOT

REPO = "ARTS-Laboratory/Dataset-electro-thermal-mechanical-characterization-for-Samsung-30Q"
REVISION = "aa8953e02d925a3308d1690ffb7c123a46b23206"
BASE = "data/HPPC/dataset-2/data/"
DIR = ROOT / "data/arts"
PATTERN = r"DNN0[123]_HPPC_(?:1C|2C|C2)_[234]0amb_processed_scrubbed\.csv"


def uri(name):
    if name != "LICENSE.txt":
        require(re.fullmatch(PATTERN, name) is not None, "Not a registered public experiment")
        name = BASE + name
    return f"https://raw.githubusercontent.com/{REPO}/{REVISION}/{name}"


def member(folder, name):
    return folder / name if name == "LICENSE.txt" else folder / (name + ".gz")


def verify(raw, pin):
    require(len(raw) == pin["bytes"], "Different file size")
    gid = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()
    require(gid == pin["blob"], "Upstream Git object changed")
    return hashlib.sha256(raw).hexdigest()


def raw_bytes(folder, name):
    uri(name)
    file = member(folder, name)
    require(file.stat().st_size < 5500000 and not file.is_symlink(), "Invalid raw file")
    if name == "LICENSE.txt":
        return file.read_bytes()
    with gzip.open(file, "rb") as z:
        return z.read(5500000)


def fetch(folder, tree=None):
    if tree:
        source = read(tree)
        require(source["sha"] == REVISION and not source["truncated"], "Incomplete upstream list")
        files = {
            Path(v["path"]).name: dict(blob=v["sha"], bytes=v["size"])
            for v in source["tree"]
            if (v["path"].startswith(BASE) and v["path"].endswith(".csv"))
            or v["path"] == "LICENSE.txt"
        }
    else:
        files = read(DIR / "index.json")["files"]
    require(len(files) == 28, "Expected the license and 27 traces")

    def download(name):
        address = uri(name)
        p = member(folder, name)
        if not p.exists():
            with urllib.request.urlopen(address, timeout=120) as response:
                require(response.status == 200, "Source did not return the object")
                data = response.read(5500000)
            verify(data, files[name])
            write(
                p, data if name == "LICENSE.txt" else gzip.compress(data, compresslevel=7, mtime=0)
            )
        value = verify(raw_bytes(folder, name), files[name])
        if "sha256" in files[name]:
            require(value == files[name]["sha256"], "Unexpected downloaded digest")
        files[name]["sha256"] = value
        print(name, files[name]["bytes"], flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download, sorted(files)))
    write(
        folder / "index.json",
        dict(repo=REPO, revision=REVISION, subdirectory=BASE, license="CC BY-SA 4.0", files=files),
    )


def names(folder=DIR):
    m = read(folder / "index.json")
    require(
        (m["repo"], m["revision"], m["subdirectory"]) == (REPO, REVISION, BASE), "Wrong raw archive"
    )
    require(
        verify(raw_bytes(folder, "LICENSE.txt"), m["files"]["LICENSE.txt"])
        == m["files"]["LICENSE.txt"]["sha256"],
        "Missing permission",
    )
    out = sorted(k for k in m["files"] if re.fullmatch(PATTERN, k))
    require(len(out) == 27, "Missing runs")
    return out


def rows(name, folder=DIR):
    u = raw_bytes(folder, name)
    pin = read(folder / "index.json")["files"][name]
    require(verify(u, pin) == pin["sha256"], "Different lab record")
    yield from csv.reader(io.StringIO(u.decode("utf-8-sig")))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--download", type=Path)
    p.add_argument("--from-tree", type=Path)
    args = p.parse_args()
    if args.download:
        fetch(args.download, args.from_tree)
    else:
        for name in names():
            print(name, sum(1 for _ in rows(name)))
