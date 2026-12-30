"""Recreate omitted public archives and individual pulse ledgers locally.

No network without --download. Inputs may instead be copied from the data
folder of a complete release. Existing nonidentical files are never replaced.
A content check precedes every normalization and replay.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fork.io import read, require, sha, write

from . import read_arts
from .bit_data import export
from .cases import ROOT
from .read_bit import COMMIT, SHA
from .read_leaf import INDEX as LEAF
from .read_pulses import INDEX as PULSE

HISTORY = ROOT / "research/history"
RECIPES = "6c52419f49f9c7c13ab6c17b71900c861d35b72e7966fbab8956e5392a6b9868"
DATA = ROOT / "data"
RESULTS = ROOT / "results"
EXPECT = {
    "sodium": "7723a378e73493d7f38c0c9e4474e772354c8bc3024ada06803c0b59fa9b0f23",
    "pulse": PULSE,
    "leaf": LEAF,
    "arts": "b53f5d6c96485b6e679020f620851fb99305de4a27c898a1105b0c8915b2524e",
}


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def inputs():
    root = "https://raw.githubusercontent.com/"
    yield (
        "bit/bit_eis.bin",
        SHA,
        596848,
        root + "LinZK-BIT/bit-eis-vary-temperature-dataset/" + COMMIT + "/bit_eis.pkl",
    )
    for folder, pin in EXPECT.items():
        index = DATA / folder / "index.json"
        require(hash_bytes(index.read_bytes()) == pin, "Changed input index for " + folder)
        for name, f in sorted(read(index)["files"].items()):
            require(Path(name).name == name and name not in (".", ".."), "Invalid input name")
            url = read_arts.uri(name) if folder == "arts" else f["url"]
            require(url.startswith(root) and 0 < f["bytes"] < 9_000_000, "Invalid archive entry")
            file = name + ".gz" if folder in ("arts", "sodium") and name.endswith(".csv") else name
            if folder == "sodium" and name == "LICENSE":
                file = "LICENSE.txt"
            yield (folder + "/" + file, f["sha256"], f["bytes"], url)


def local(path, n):
    require(not path.is_symlink() and path.stat().st_size <= 9_000_000, "Unexpected source type")
    if path.suffix == ".gz":
        with gzip.open(path, "rb") as f:
            return f.read(n + 1)
    return path.read_bytes()


def accept(path, data, digest, n):
    require(
        len(data) == n and hash_bytes(data) == digest, "Unexpected source bytes for " + path.name
    )


def restore_data(*, download=False, source=None):
    """Use whitelisted GitHub raw URLs and the pinned byte counts only."""

    def acquire(entry):
        name, digest, n, url = entry
        dest = DATA / name
        require(
            dest.resolve().is_relative_to(DATA.resolve()) and not dest.is_symlink(),
            "Invalid input path",
        )
        if not dest.exists():
            if source is not None:
                raw = local(source / name, n)
            elif download:
                with urllib.request.urlopen(url, timeout=90) as response:
                    require(
                        response.status == 200
                        and response.geturl().startswith("https://raw.githubusercontent.com/"),
                        "Unexpected response",
                    )
                    raw = response.read(n + 1)
            else:
                raise FileNotFoundError(
                    "Missing " + name + ". Choose --download or --from-data PATH."
                )
            accept(dest, raw, digest, n)
            write(
                dest, gzip.compress(raw, compresslevel=7, mtime=0) if dest.suffix == ".gz" else raw
            )
        accept(dest, local(dest, n), digest, n)
        return name

    with ThreadPoolExecutor(4) as pool:
        files = list(pool.map(acquire, inputs()))
    print("Verified", len(files), "source files including licenses and protocol", flush=True)
    export(DATA / "bit/bit_eis.bin", DATA / "bit")
    from .capture_samples import artifacts

    artifacts(ROOT / "examples/capture", True)


def source_archives():
    """Reconstruct original ZIP metadata, order and pinned old source files.

    This recreates the historic ZIPs locally. No ZIPs with embedded inputs
    are committed. Files in the snapshots are never imported or executed.
    """
    recipes = read(HISTORY / "sources.json")
    require(sha(recipes) == RECIPES, "Changed source snapshot recipes")
    for name, record in recipes.items():
        target = RESULTS / (name + "-sources.zip")
        if not target.exists():
            buf = io.BytesIO()
            with ZipFile(buf, "w") as z:
                for item in record["members"]:
                    rel = item["path"]
                    file = HISTORY / name / (rel + ".txt") if item["archived"] else ROOT / rel
                    require(
                        file.resolve().is_relative_to(ROOT) and not file.is_symlink(),
                        "External source in recipe",
                    )
                    raw = file.read_bytes()
                    require(hash_bytes(raw) == item["sha256"], "Different frozen source " + rel)
                    h = ZipInfo(rel)
                    h.create_system = 3
                    h.external_attr = item["mode"]
                    h.compress_type = ZIP_DEFLATED
                    z.writestr(h, raw, compresslevel=record["level"])
            require(
                hash_bytes(buf.getvalue()) == record["sha256"],
                "Different ZIP encoding for " + name + ". Use a compatible zlib build.",
            )
            write(target, buf.getvalue())
        require(
            not target.is_symlink() and hash_bytes(target.read_bytes()) == record["sha256"],
            "Changed historical archive " + name,
        )
        print("Matched original", target.name, flush=True)


def aggregates(name, score):
    """Reporting views retain study accounting, never raw input columns."""
    from copy import deepcopy

    view = deepcopy(score)
    if name == "pulse":
        for r in view["results"].values():
            del r["cases"], r["paired"]["rows"]
    elif name == "leaf":
        del view["cases"], view["results"]["threshold_mean_per_pulse"]
    elif name == "clock":
        del view["rows"]
    elif name == "arts":
        del view["records"]
    else:
        raise ValueError("Unknown study")
    view["full_record"] = sha(score)
    view["format"] = "fork.aggregate/1"
    return view


def check_summaries():
    for name in ("pulse", "leaf", "clock", "arts"):
        folder = RESULTS / name
        expected = read(folder / "summary.json")
        require(
            expected == aggregates(name, read(folder / "score.json")),
            "Different aggregate for " + name,
        )
    print("All four aggregate reports match the underlying records", flush=True)


def observations():
    from bench import arts, arts_score, clocked
    from bench.arts_audit import LOCK, SCORE

    from .legacy import run
    from .short_score import run as short

    for name in ("pulse", "leaf"):
        folder = RESULTS / name
        locks = read(folder / "locks.json")
        if name == "pulse":
            run("bench.pulse", "train")
            run("bench.pulse", "assign", "--expected", locks["training"])
        else:
            run("bench.leaf", "assign")
        run("bench." + name, "forecast", "--expected", locks["assignments"])
        run("bench." + name + "_score", "--expected", locks["predictions"], "--save")
        print("Restored", name, "records", flush=True)
    f = RESULTS / "clock"
    assignments = clocked.design(f)
    reports = clocked.readout(f, assignments, True)
    clocked.score(f, assignments, reports, True)
    short(generate=True)
    f = RESULTS / "arts"
    locks = read(f / "locks.json")
    require(sha(locks) == LOCK, "Different ARTS plan")
    pilots = arts.freeze(f, True)
    require(sha(pilots) == locks["assignments"], "Different observation advice")
    forecast = arts.forecasts(f, pilots, True)
    require(sha(forecast) == locks["forecasts"], "Different endpoint predictions")
    score = arts_score.score(f, sha(forecast), True)
    require(sha(score) == SCORE, "Different ARTS results")
    check_summaries()
    from bench.sodium_audit import verify as sodium_replay

    sodium_replay(restore=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    src = p.add_mutually_exclusive_group()
    src.add_argument("--download", action="store_true", help="Fetch missing pinned upstream data")
    src.add_argument("--from-data", type=Path, help="Copy from an existing release's data folder")
    src.add_argument("--offline", action="store_true", help="Read installed inputs only")
    p.add_argument("--inputs-only", action="store_true", help="Omit the individual pulse replays")
    a = p.parse_args()
    pending = [name for name, *_ in inputs() if not (DATA / name).is_file()]
    if not (a.download or a.from_data or a.offline):
        print(len(pending), "missing upstream files. No writes or network.")
        print("Use --download or --from-data PATH, or --offline if all data are already local.")
        return
    print("Checking local inputs.", len(pending), "missing sources.", flush=True)
    restore_data(download=a.download, source=a.from_data)
    source_archives()
    if not a.inputs_only:
        observations()
    print("Reconstruction complete", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        sys.exit(f"Restore stopped. {e}")
