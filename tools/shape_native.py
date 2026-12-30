"""Host-side tests of the streaming monitor against exact independent bounds."""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from bench.arts_audit import DIR, check_files
from fork.io import read, require, sha, write

from .cases import ROOT

HERE = ROOT / "integrations"
OUT = DIR / "native.json"
CODE = ("integrations/fork_shape.h", "integrations/shape_host.c", "tools/shape_native.py")
CONDITIONS = ((3650000, 5000), (3200000, 5000), (3800000, 5000), (3650000, 25000))
MAX = 10_000_000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source():
    return {k: digest((ROOT / k).read_bytes()) for k in CODE}


def cases(study):
    for filename, ledger in study["records"].items():
        a, b = [read(DIR / k / (filename + ".json")) for k in ("assignments", "forecasts")]
        for name, row in ledger.items():
            ref, pilot = a[name]["pilot"]
            values = [ref - pilot, *[ref - v for v in b[name]["intermediate"].values()]]
            if row["endpoint_uv"] is not None:
                values.append(ref - row["endpoint_uv"])
            for f, e in CONDITIONS:
                limit = ref - f
                history = [(i, drop, e) for i, drop in enumerate(values, 1)]
                yield "archive", 10, limit, e, history
                for r in history[1:9]:
                    yield "archive_pair", 10, limit, e, [history[0], r]
    # All strings of five observations from a seven-symbol alphabet.
    alphabet = ((-1, 0), (0, 0), (1, 1), (2, 0), (3, 2), (4, 0), (7, 1))
    for word in product(alphabet, repeat=5):
        yield "exhaustive", 7, 5, 1, [(t, x, r) for t, (x, r) in enumerate(word, 1)]
    rand = Random(3312091)
    for k in range(2500):
        n = rand.randint(2, 17)
        ticks = sorted(rand.sample(range(1, MAX + 1), n))
        rate = rand.randint(50, 300) * 1000
        scale = rand.randrange(10000, 1000000)
        history = []
        for t in ticks:
            val = rate * t // (scale + t)
            e = rand.randint(0, 200)
            sim = val + rand.randint(-e, e)
            if k % 3 == 0 and rand.random() < 0.12:
                sim += rand.randint(-100000, 100000)
            history.append((t, sim, e))
        yield "irregular", MAX, rand.randint(0, 400000), rand.randint(0, 60), history
    yield "limits", MAX, MAX, MAX, [(1, MAX, MAX), (MAX - 1, MAX, 0), (MAX, MAX, 0)]
    yield "limits", MAX, -MAX, MAX, [(1, -MAX, MAX), (MAX, 0, MAX)]
    # Each new exact reading changes the limiting tangent, wrapping the ring.
    yield "wrap", 10000, 8000000, 0, [(k, k * (5000 - k), 0) for k in range(1, 260)]
    yield (
        "wrap",
        10000,
        8000000,
        0,
        [(k, k * (5000 - k), rand.randrange(12)) for k in range(1, 260)],
    )


def material(study):
    data = bytearray()
    for _, end, limit, e, history in cases(study):
        data.extend(f"{len(history)} {end} {limit} {e}\n".encode())
        for t, x, r in history:
            data.extend(f"{t} {x} {r}\n".encode())
    return bytes(data)


def reference(boxes, pair, peak, entry):
    """Extend all earlier chord inequalities with the new right endpoint."""
    t, (lwr, hi) = entry
    if peak > hi or (
        pair and pair[0] * (t - pair[2]) + (pair[3] - t) * pair[1] < lwr * (pair[3] - pair[2])
    ):
        return None
    for a, (lo, _) in boxes.items():
        if pair is None or (hi - lo) * (pair[3] - pair[2]) < (pair[0] - pair[1]) * (t - a):
            pair = (hi, lo, a, t)
    return pair


def audit(study, output):
    lines = iter(output.splitlines())
    counts = Counter()
    groups = {}
    for kind, end, limit, e, history in cases(study):
        m = groups.setdefault(kind, Counter())
        m["streams"] += 1
        boxes = {0: (0, 0)}
        peak = 0
        pair = None
        contradiction = False
        for t, x, r in history:
            m["updates"] += 1
            obs = (x - r, x + r)
            bound = reference(boxes, pair, peak, (t, obs)) if not contradiction else None
            # Full independent replay of all new triples for short histories.
            if len(history) <= 20 and not contradiction:
                inconsistent = obs[1] < peak or any(
                    (t - b) * boxes[a][0] + (b - a) * obs[0] > (t - a) * boxes[b][1]
                    for a, b in combinations(boxes, 2)
                )
                require(inconsistent == (bound is None), "Oracle conflict disagreement")
            boxes[t] = obs
            peak = max(peak, obs[0])
            st, lo, num, den, k, i, j, z = map(int, next(lines).split())
            if bound is None:
                contradiction = True
                require(st == 4 and i < j and i in boxes and j in boxes, "Missing conflict")
                if z:
                    require(
                        z in boxes
                        and z > j
                        and (z - j) * boxes[i][0] + (j - i) * boxes[z][0] > (z - i) * boxes[j][1],
                        "Incorrect chord conflict",
                    )
                else:
                    require(boxes[i][0] > boxes[j][1], "Incorrect monotonicity conflict")
                m["conflict_or_latched"] += 1
                continue
            pair = bound
            hi, low, a, b = pair
            expected = (end - a) * hi - (end - b) * low + e * (b - a)
            require(
                den > 0 and lo == peak - e and num * (b - a) == den * expected,
                f"Endpoint mismatch on {kind} at {t}",
            )
            require(
                k in boxes
                and boxes[k][0] == peak
                and i in boxes
                and j in boxes
                and i < j
                and (num - e * den) * (j - i)
                == den * ((end - i) * boxes[j][1] - (end - j) * boxes[i][0]),
                "Wrong supporting samples",
            )
            if len(history) <= 20:
                require(
                    all(
                        (num - e * den) * (y - x0)
                        <= den * ((end - x0) * boxes[y][1] - (end - y) * boxes[x0][0])
                        for x0, y in combinations(boxes, 2)
                    ),
                    "Tighter bound ignored",
                )
            verdict = 2 if lo > limit else 1 if num <= den * limit else 3
            require(st == verdict, "Different threshold decision")
            m[("verified", "falsified", "ambiguous")[st - 1]] += 1
        counts.update({"streams": 1, "updates": len(history)})
    require(next(lines, None) is None, "Extra C output")
    return dict(totals=dict(counts), groups={k: dict(v) for k, v in groups.items()})


def launch(cc, mode, data, scratch, sanitize=False):
    binary = Path(scratch) / "shape"
    cmd = [cc, "-std=c99", "-Wall", "-Wextra", "-pedantic", "-Werror", mode]
    if sanitize:
        cmd += ["-fsanitize=undefined", "-fno-sanitize-recover=all"]
    subprocess.run([*cmd, HERE / "shape_host.c", "-o", binary], check=True, timeout=300)
    return subprocess.run(
        [binary], input=data, stdout=subprocess.PIPE, check=True, timeout=600
    ).stdout


# Keep the output pin separate from the validator's own source digest.
# This is an integrity check against the frozen reference, not evidence of
# a new execution. Use exercise() to rebuild and check actual outputs.
EXPECTED = "24f023822417a3c5aa236c5bab38e31da0c7dea7ce9668d36cbf5ab727ed97f5"


def validate_receipt(saved):
    require(
        sha({k: v for k, v in saved.items() if k != "code"}) == EXPECTED,
        "Host record differs from the independently replayed test vectors",
    )
    require(saved.get("code") == source(), "Host sources changed")


def validate():
    saved = read(OUT)
    validate_receipt(saved)
    require(
        saved["outcomes"] == sha(check_files())
        and list(saved["digests"]) == ["-O0", "-O2"]
        and len(set(saved["digests"].values())) == 1,
        "Detached host tests",
    )
    return saved


def exercise(cc, record=None, sanitize=False):
    study = check_files()
    inputs = material(study)
    hashes = {}
    with TemporaryDirectory() as scratch:
        for mode in ("-O0", "-O2"):
            data = launch(cc, mode, inputs, scratch)
            hashes[mode] = digest(data)
            if mode == "-O0":
                checks = audit(study, data)
                print(checks, flush=True)
            require(hashes["-O0"] == hashes[mode], "Optimizations disagree")
            print("Matched", mode, hashes[mode], flush=True)
        if sanitize:
            ub = launch(cc, "-O2", inputs, scratch, True)
            require(digest(ub) == hashes["-O0"], "Sanitizer run differs")
            print("Undefined-behavior sanitizer agreed", flush=True)
    result = dict(
        format="fork.shape-host/1",
        code=source(),
        outcomes=sha(study),
        inputs=digest(inputs),
        digests=hashes,
        **checks,
        scope="C99 host tests. Counts include overlapping prefixes, repeated thresholds, and latched conflicts. No device validation.",
    )
    validate_receipt(result)
    if record:
        write(record, result)
    require(read(record or OUT) == result, "Different native evidence")
    print("Shape host record", sha(result), flush=True)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path)
    p.add_argument("--cc", default=os.environ.get("CC", "cc"))
    p.add_argument("--sanitize", action="store_true")
    a = p.parse_args()
    exercise(a.cc, a.record, a.sanitize)
