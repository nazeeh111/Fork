"""How long can even a continuous monitor be fooled after the early pilot?"""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
from statistics import median

from fork.io import plain, q, read, require, sha, write
from fork.step import check_plan
from fork.stream import check_stream
from tools.cases import ROOT

from .pulse import DEFAULT, question

PLAN = ROOT / "research/stream-plan.json"
PIN = "e5c33018d182ef44da0f0caa4f64db82ba25efb1a06693a4cb63d957ab28c47d"
DEST = ROOT / "results/stream"


def questions():
    require(sha256(PLAN.read_bytes()).hexdigest() == PIN, "Changed stream question")
    a = read(DEFAULT / "assignments.json")
    require(sha(a) == read(PLAN)["assignment_sha256"], "Different pilot subset")
    fixture = dict(
        question("step", dict(rest_mv="3770", pilot_mv="3430"), 5),
        source="synthetic",
        condition="step model test",
        reference="synthetic fixture",
    )
    yield "model", fixture, 4000
    for r in a["rows"].values():
        if r["radius"] == 5 and r.get("guard") in ("request", "indistinguishable"):
            key = r["key"]
            doc = read(DEFAULT / "plans" / "5" / (key + ".json"))
            require(sha(doc) == r["proof"], "Different original pulse plan")
            result = check_plan(doc["spec"], doc["decision"])
            yield key, doc["spec"], result["nominal_time_ms"]


def one(folder, key, spec, first, generate):
    path = folder / (key + ".json")
    if generate and not path.exists():
        from fork.watch import monitor

        stats = {}
        candidate = monitor(spec, diagnostics=stats)
        write(path, dict(spec=spec, document=candidate, lp_calls=stats["lp_calls"]))
    doc = read(path)
    require(doc["spec"] == spec, "Changed stream pilot")
    d = check_stream(spec, doc["document"])
    item = dict(
        key=key, one_read_ms=first, hash=sha(doc), status=d["status"], lp_calls=doc["lp_calls"]
    )
    if d["bracket_ms"]:
        lo, hi = map(q, d["bracket_ms"])
        refs = d["filter"]["samples"]
        item.update(through_ms=lo, by_ms=hi, width_ms=hi - lo, taps=len(refs))
    return plain(item)


def summary(lines):
    ok = [row for row in lines if row["status"] == "bracket"]
    common = [t for t in ok if t["one_read_ms"]]

    def mid(key, src=ok):
        return median(q(r[key]) for r in src) if src else None

    return plain(
        dict(
            n=len(lines),
            brackets=len(ok),
            incomplete=len(lines) - len(ok),
            median_width_ms=mid("width_ms"),
            max_width_ms=max((q(r["width_ms"]) for r in ok), default=None),
            median_lower_ms=mid("through_ms"),
            median_upper_ms=mid("by_ms"),
            median_taps=mid("taps"),
            priced_single=len(common),
            paired_single_median_ms=mid("one_read_ms", common),
            paired_stream_median_ms=mid("by_ms", common),
            earlier_stream=sum(q(t["by_ms"]) < t["one_read_ms"] for t in common),
            new_brackets_by_6s=sum(t["one_read_ms"] is None and q(t["by_ms"]) <= 6000 for t in ok),
            lp_calls=sum(t["lp_calls"] for t in lines),
        )
    )


def run(folder, generate=False):
    out = []
    for key, spec, first in questions():
        row = one(folder, key, spec, first, generate)
        if generate:
            print(
                key,
                row["status"],
                row.get("through_ms"),
                row.get("by_ms"),
                row["lp_calls"],
                flush=True,
            )
        out.append(row)
    require(len(out) == 56, "Changed cohort")
    result = dict(
        format="fork.telemetry-study/1",
        plan=PIN,
        synthetic=out[0],
        pilot_summary=summary(out[1:]),
        pilots=out[1:],
    )
    if generate:
        write(folder / "summary.json", result)
    require(sha(read(folder / "summary.json")) == sha(result), "Monitor summary changed")
    print(result["pilot_summary"], flush=True)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--generate", action="store_true")
    p.add_argument("--folder", type=Path, default=DEST)
    a = p.parse_args()
    run(a.folder, a.generate)
