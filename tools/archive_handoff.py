"""Retrospective protocol demonstration. A public archive cannot enforce independent blinding."""

from __future__ import annotations

import argparse
from pathlib import Path

from fork.io import encode, q, read, require, sha, write
from integrations.trial import advance, forecast, score

from .cases import ROOT, archive_rows


def run(folder, generate=False):
    a = read(ROOT / "results/cell/receipt.json")
    obs = read(ROOT / "results/loops/archive/1/observation.json")
    b = read(ROOT / "results/loops/archive/1/receipt.json")
    first = forecast(a)
    if generate:
        write(folder / "before.json", first)
    initial = sha(first)
    second = advance(a, read(folder / "before.json"), obs, b, expected=initial)
    if generate:
        write(folder / "after.json", second)
    finish = sha(second)
    # Only the scoring side reconstructs the reserved rows.
    rows = archive_rows("development")["g00-r00"][1]
    target = dict(
        format="fork.reveal/1",
        source="archive",
        reference="MIT BIT-EIS g00-r00 target rows, retrospective",
        condition=a["result"]["condition"],
        before=initial,
        after=finish,
        acceptance=None,
        values={f"f{i}.re": rows[i]["re_mohm"] for i in (10, 20)},
        errors={"f10.re": "0.32", "f20.re": "0.32"},
    )
    if generate:
        write(folder / "target.json", target)
    require(encode(read(folder / "target.json")) == encode(target), "Different reference data")
    result = score(
        a, first, obs, b, read(folder / "after.json"), target, start=initial, finish=finish
    )
    if generate:
        write(folder / "score.json", result)
    require(result == read(folder / "score.json"), "Evaluation changed")
    print("Start", initial, "finish", finish)
    for k in ("target_mW", "pre_error_mW", "post_error_mW", "improvement_mW"):
        print(k, float(q(result[k])))
    print("Improvement range", [float(q(y)) for y in result["improvement_bounds_mW"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "results/handoff")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.folder, a.generate)
