"""Verify the test manifest or recompute every forecast in the second laboratory."""

from __future__ import annotations

import argparse
from collections import Counter

from fork.io import q, read, require, sha

from .arts_audit import sharp
from .sodium import FOLDER, assign, opened, pins, predictions
from .sodium_agents import CONDITIONS, MENU
from .sodium_data import frames, sources
from .sodium_score import PRIMARY, summary

LOCK = "794e8a10c78232fe8c9f77f9694c5f45947e664f63355062ec24dbc5af24b3a8"
REPORT = "38786541efd7417acf23365342ea11ecafe86148a0979ff41bc6c555356813da"


def integrity():
    m = read(FOLDER / "locks.json")
    v = read(FOLDER / "summary.json")
    require(sha(m) == LOCK and sha(v) == REPORT, "New transfer report or registration")
    require(
        sha(v["source"]) == sha(pins()) == m["code"]
        and v["assignments"] == m["assignments"]
        and v["trained"] == m["training"]
        and v["forecast"] == m["forecasts"]
        and v["model"] == m["model"],
        "Different transfer source",
    )
    sources()
    return m, v


def recount():
    locks, scored = integrity()
    a = opened(FOLDER, "assignments", locks["assignments"])
    b = opened(FOLDER, "forecasts", locks["forecasts"])
    raw, _ = frames("score")
    metrics = Counter()
    for key, d in raw.items():
        ref, pilot, *rest = d["uv"]
        history = [ref - pilot, *[ref - r for r in rest[:-1]]]
        target = rest[-1]
        require(
            a["records"][key]["pilot"] == [ref, pilot] and b["records"][key]["drops"] == history,
            "Pilot or candidate differs",
        )
        for limit, e in CONDITIONS:
            table = b["records"][key]["bounds"][str(e)]
            for j in MENU:
                values = [(1, history[0])]
                if j:
                    values.append((j, history[j - 1]))
                sharp(values, e, table[str(j)])
            if f"{limit}-{e}" != PRIMARY:
                continue
            t = a["records"][key]["questions"][PRIMARY]["choice"]["Transport"]
            result = table[str(t)]
            accept = result is not None and result[1] <= (ref - limit) * result[2]
            reject = result is not None and result[0] > ref - limit
            called = accept or reject
            metrics.update(
                correct=int(called and (accept == (target >= limit))),
                unresolved=int(not called),
                missed=int(not reject and target < limit),
                false_pass=int(accept and target < limit),
                false_rejection=int(reject and target >= limit),
                reads=int(t > 0),
                wait=max(0, t - 1),
            )
    expect = scored["results"][PRIMARY]["aggregate"]["Transport"]["raw"]
    require(all(q(expect[key]) == v for key, v in metrics.items()), "Different independent counts")
    print("Sodium-ion decisions", dict(metrics), flush=True)


def verify(*, restore=False, full=False):
    locks, v = integrity()
    if full or restore:
        if restore or not (FOLDER / "forest.json").exists():
            print("Reconstructing frozen action forest and response tables", flush=True)
        a = assign(FOLDER, restore)
        require(sha(a) == locks["assignments"], "New pilot assignment")
        b = predictions(FOLDER, sha(a), restore)
        require(sha(b) == locks["forecasts"], "New voltage forecast")
        require(summary(FOLDER, sha(b)) == v, "New transfer score")
        recount()
    print("Checked transfer summary and ledger", REPORT, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", action="store_true")
    p.add_argument("--restore", action="store_true")
    a = p.parse_args()
    verify(restore=a.restore, full=a.full)
