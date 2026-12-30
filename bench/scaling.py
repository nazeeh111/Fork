"""Deterministic scaling stress. Process CPU time excludes time spent contending with other jobs."""

from __future__ import annotations

import argparse
import platform
from pathlib import Path
from time import perf_counter_ns, process_time_ns

from fork import check, verify
from fork.io import encode, read, require, sha, write
from tools.cases import ROOT
from tools.octaves import proof


def reset():
    from fork.model import values
    from fork.poly import basis, combine, maximize, nonnegative

    for func in (values, maximize, combine, nonnegative, basis):
        func.cache_clear()


def snapshot():
    import numpy as np
    import scipy

    return dict(
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        machine=platform.machine(),
        system=platform.system(),
    )


def one(n, grid, folder, generate):
    f0 = proof(n, max(40, 2 * n))
    x = f0["inputs"]
    out = folder / f"{n:02}-{grid:02}.json"
    if generate and not out.exists():
        perf = []
        for trial in range(3):
            reset()
            diag = {}
            start = process_time_ns()
            t = perf_counter_ns()
            doc = verify(**x, grid=grid, steps=8, diagnostics=diag)
            solve = process_time_ns() - start
            elapsed = perf_counter_ns() - t
            reset()
            start = process_time_ns()
            check(doc, **x)
            test = process_time_ns() - start
            perf.append(
                dict(
                    run=trial,
                    solver_and_seal_cpu_ms=round(solve / 1e6, 3),
                    solver_and_seal_elapsed_ms=round(elapsed / 1e6, 3),
                    checker_cpu_ms=round(test / 1e6, 3),
                )
            )
            if trial == 0:
                first = sha(doc)
                stats = diag
            else:
                require(sha(doc) == first and stats == diag, "Inconsistent scaling trials")
        write(out, dict(certificate=doc, timings=perf, environment=snapshot(), stats=stats))
    artifact = read(out)
    result = check(artifact["certificate"], **x)
    return dict(
        tones=n,
        quality=f0["quality"],
        grid=grid,
        decision=result["status"],
        bounds=result["claim"]["outer"],
        outer_width_gap_mW=result["claim"]["gap_upper"].get("max"),
        analytic_lower_ratio=f0["certificate"]["ratio_lower"],
        bytes=len(encode(artifact["certificate"])),
        solver=artifact["stats"],
        median_generation_cpu_ms=sorted(
            float(v["solver_and_seal_cpu_ms"]) for v in artifact["timings"]
        )[1],
        median_checker_cpu_ms=sorted(float(v["checker_cpu_ms"]) for v in artifact["timings"])[1],
        sha256=sha(artifact),
    )


def run(folder, generate):
    rows = []
    for n in (2, 4, 8, 12, 16, 20, 24):
        for grid in (n - 1, 5):
            r = one(n, grid, folder, generate)
            rows.append(r)
            print(
                n,
                grid,
                r["decision"],
                r["median_generation_cpu_ms"],
                r["median_checker_cpu_ms"],
                r["bytes"],
                flush=True,
            )
    result = dict(
        format="fork.scaling/1",
        rows=rows,
        scope="Analytical octave construction. Three runs per setting with numerical caches cleared. Process CPU time, single-thread LP, shared host. Ratios measure extra hidden dissipation, never time or measurement improvement.",
    )
    if generate:
        write(folder / "summary.json", result)
    require(sha(result) == sha(read(folder / "summary.json")), "Scaling record mismatch")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "results/scaling")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.folder, a.generate)
