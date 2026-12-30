"""Compile and cross-examine the proof-derived integer readouts on this CPU."""

from __future__ import annotations

import argparse
import subprocess
import tempfile
from collections import Counter
from hashlib import sha256
from itertools import product
from math import lcm
from pathlib import Path
from random import Random

from fork.fixed import MENU, package
from fork.io import q, read, require, sha, write
from tools.cases import ROOT

from .clocked import DEST as CLOCK

PIN = "e9f02262abd9346204db26ce821b1c50e175fd0533888fc08d2ab957132cac17"
READINGS = "1912b46d394353214204cb66b9e786deec6d061eb5dff24dd33e885618a304e0"
DEST = ROOT / "results/integer"


def boundaries(codes, maxcode, k):
    """Probe both sides of each reachable cutoff holding other codes fixed."""
    base = -sum(x * y for x, y in zip(k["weights"], codes, strict=True))
    for i, a in enumerate(k["weights"]):
        for edge in (k["pass_max"], k["fail_min"]):
            z = codes[i] + (base - edge) // a
            for x in range(z - 1, z + 3):
                if 0 <= x <= maxcode:
                    yield (*codes[:i], x, *codes[i + 1 :])


def challenges(key, doc, readings):
    k = doc["contract"]["kernel"]
    m = k["max_code"]
    n = len(k["weights"])
    yield from product((0, m), repeat=n)
    if key in readings:
        t = readings[key]["readings"]
        c = tuple(
            round(1000 * q(t[str(i)]) / k["quantum_uv"])
            for i in doc["contract"]["signals"]["ticks"]
        )
        yield c
        yield from boundaries(c, m, k)
    rng = Random(629)
    for j in range(2048):
        c = tuple(rng.randint(0, m) for _ in range(n))
        yield c
        if j < 30:
            yield from boundaries(c, m, k)


def expectations(clock, doc, vectors):
    """For each vector test implications on every true input in its bin."""
    f = clock["result"]["filter"]
    c = doc["contract"]
    k = c["kernel"]
    r = c["signals"]["reference_uv"]
    p = 1000 * q(f["pass_upper_mv"])
    h = 1000 * q(f["fail_lower_mv"])
    coefficients = [q(a["weight"]) for a in f["samples"]]
    d = lcm(2 * p.denominator, 2 * h.denominator, *(2 * w.denominator for w in coefficients))
    weights = [int(w * d) for w in coefficients]
    half = sum(map(abs, weights)) * k["quantum_uv"] // 2
    u, v = int(p * d), int(h * d)
    for codes in vectors:
        require(
            len(codes) == len(weights) and min(codes) >= 0 and max(codes) <= k["max_code"],
            "Range error",
        )
        score = -sum(i * code for i, code in zip(k["weights"], codes, strict=True))
        answer = int(score > k["pass_max"]) + 2 * int(score < k["fail_min"])
        real = sum(w * (r - code * k["quantum_uv"]) for w, code in zip(weights, codes, strict=True))
        require(
            answer and (not answer & 1 or real - half > u) and (not answer & 2 or real + half < v),
            "Bad exclusion on a quantization bin",
        )
        yield answer


def driver(inputs):
    headers = []
    cases = []
    for j, (_name, document, raw) in enumerate(inputs):
        # Use the exact checked bytes in memory. Never include a user-supplied path.
        headers.append(raw.decode("ascii"))
        s = document["contract"]["signals"]
        ticks = s["ticks"]
        n = len(ticks)
        func = document["function"]
        mock = f"{func}({s['reference_uv']}, {s['pilot_uv']}, t, c, {n})"
        checks = [
            mock.replace(", t, c,", ", NULL, c,"),
            mock.replace(", t, c,", ", t, NULL,"),
            mock.replace(f", {n})", ", 0)"),
            mock.replace(f"({s['reference_uv']},", "(-1,"),
            mock.replace(f", {s['pilot_uv']},", ", -1,"),
        ]
        parts = " || ".join(x + " != -1" for x in checks)
        m = document["contract"]["kernel"]["max_code"]
        cases.append(f"""case {j}: {{
        uint32_t t[] = {{{",".join(map(str, ticks))}}};
        if (n != {n}) return 7;
        int out = {mock};
        if ({parts}) return 8;
        c[0]=-1;
        if ({mock} != -1) return 9;
        c[0]={m + 1};
        if ({mock} != -1) return 10;
        c[0]=0;
        ++t[0];
        if ({mock} != -1) return 11;
        putchar('0'+out);
        break;
        }}""")
    return "\n".join(
        [
            *headers,
            """#include <stdio.h>
#include <inttypes.h>
int main(void) {
  int item, n;
  int32_t c[32];
  while (scanf("%d%d",&item,&n)==2) {
    if (n<1 || n>32) return 1;
    for(int i=0;i<n;++i) if (scanf("%" SCNd32, &c[i])!=1) return 2;
    switch (item) {""",
            *cases,
            """default: return 3;
    }
  }
  return 0;
}
""",
        ]
    )


def host(inputs, samples, truth):
    with tempfile.TemporaryDirectory() as root:
        p = Path(root)
        (p / "verify.c").write_text(driver(inputs))
        data = "".join(samples).encode()
        answers = "".join(map(str, truth)).encode()
        for opt in ("-O0", "-O2"):
            subprocess.run(
                [
                    "cc",
                    "-std=c99",
                    "-fno-common",
                    opt,
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "verify.c",
                    "-o",
                    "verify",
                ],
                check=True,
                cwd=p,
                timeout=240,
            )
            raw = subprocess.run(
                [p / "verify"], input=data, capture_output=True, check=True, cwd=p, timeout=300
            )
            require(raw.stdout == answers, "Host C mismatch")
            print(opt, len(answers), "valid vectors, invalid input checks passed", flush=True)


def run(folder, *, make=False, native=False):
    profiles = read(CLOCK / "assignments.json")
    captured = read(CLOCK / "readings.json")
    require(sha(profiles) == PIN and sha(captured) == READINGS, "Wrong clock study")
    collected = []
    requests = []
    answers = []
    outputs = {}
    for j, (key, meta) in enumerate(sorted(profiles["assignments"].items())):
        item = read(CLOCK / "plans" / (key + ".json"))
        require(sha(item) == meta["proof"], "Clock certificate changed")
        output = package(item["spec"], item["clock"], folder / key, create=make)
        k = output["contract"]["kernel"]
        require(k["quantum_uv"] in MENU, "Different ADC menu")
        example = list(challenges(key, output, captured["rows"]))
        result = list(expectations(item["clock"], output, example))
        if native:
            requests.extend(f"{j} {len(c)} {' '.join(map(str, c))}\n" for c in example)
            collected.append((key, output, (folder / key / "filter.h").read_bytes()))
        answers.extend(result)
        outputs[key] = dict(
            contract=sha(output),
            quantum_uv=k["quantum_uv"],
            bits=k["bits"],
            n=len(result),
            counts={str(z): v for z, v in Counter(result).items()},
            archived_code_answer=result[2 ** len(k["weights"])]
            if key in captured["rows"]
            else None,
        )
    stats = Counter(str(v["quantum_uv"]) for key, v in outputs.items() if key != "model")
    doc = dict(
        format="fork.integer-study/1",
        clock=PIN,
        inputs=READINGS,
        rows=outputs,
        quantum_counts=dict(stats),
        count=len(answers),
        expectations=sha256(bytes(answers)).hexdigest(),
    )
    if native:
        host(collected, requests, answers)
    if make:
        write(folder / "summary.json", doc)
    require(sha(read(folder / "summary.json")) == sha(doc), "Integer replay changed")
    print("Integer contracts", len(outputs), "bins", len(answers), dict(stats), flush=True)
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--generate", action="store_true")
    p.add_argument("--native", action="store_true")
    a = p.parse_args()
    run(a.folder, make=a.generate, native=a.native)
