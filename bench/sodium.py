"""Independent transfer to a CC0 cell archive. Two explicit forecast barriers."""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path

from fork.io import plain, read, require, sha, write
from fork.policy import single_read
from tools.cases import ROOT

from .arts import CODE, calibration
from .arts_audit import sharp
from .arts_score import forecast_point
from .sodium_agents import MENU, forest, policies
from .sodium_data import PLAN_HASH, frames

FOLDER = ROOT / "results/sodium"
FILES = (
    *CODE,
    *(
        f"bench/{name}.py"
        for name in (
            "arts_score",
            "arts_audit",
            "sodium",
            "sodium_data",
            "sodium_agents",
            "sodium_score",
        )
    ),
    "fork/check.py",
    "fork/pulse.py",
)


def pins():
    return dict(
        plan=PLAN_HASH, code={k: sha256((ROOT / k).read_bytes()).hexdigest() for k in FILES}
    )


def confirm(root, name, z, save):
    dest = root / (name + ".json")
    if save:
        write(dest, z)
    require(sha(read(dest)) == sha(z), "Different sealed " + name)
    return plain(z)


def opened(root, name, expected):
    t = read(root / (name + ".json"))
    require(sha(t) == expected and t["source"] == pins(), "Forecast or source differs")
    return t


def assign(root, save=False):
    reference = calibration()
    require(len(reference) == 121, "Different development cohort")
    model = forest(reference)
    confirm(root, "forest", model, save)
    masked, meta = frames("pilot")
    records = {}
    for key, v in masked.items():
        require(len(v["uv"]) == 2, "Pilot mask failed")
        records[key] = policies(v["uv"], reference, model)
    return confirm(
        root,
        "assignments",
        dict(
            format="fork.na-pilots/1",
            source=pins(),
            files=meta,
            trained=sha(reference),
            model=sha(model),
            records=records,
        ),
        save,
    )


def predictions(root, expected, save=False):
    roster = opened(root, "assignments", expected)
    masked, meta = frames("forecast")
    require(
        meta == roster["files"] and set(masked) == set(roster["records"]), "Different episode split"
    )
    records = {}
    for key, v in masked.items():
        ref, *history = v["uv"]
        require(
            v["uv"][:2] == roster["records"][key]["pilot"] and len(history) == 9,
            "Future reading in forecast",
        )
        drops = [ref - r for r in history]
        estimate = {}
        summary = {}
        for j in MENU:
            estimate[str(j)] = forecast_point(drops[0], j, drops)
            for e in (5000, 25000):
                proj = single_read(drops[0], e, 10, j or 1, drops[(j or 1) - 1])
                compact = proj.compact() if proj else None
                sharp([(1, drops[0]), (j, drops[j - 1])] if j else [(1, drops[0])], e, compact)
                summary.setdefault(str(e), {})[str(j)] = compact
        records[key] = dict(drops=drops, bounds=summary, estimate=estimate)
    return confirm(
        root,
        "forecasts",
        dict(format="fork.na-forecasts/1", source=pins(), pilots=expected, records=records),
        save,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("assign", "predict"))
    p.add_argument("--expected")
    p.add_argument("--folder", type=Path, default=FOLDER)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    data = (
        assign(a.folder, a.write)
        if a.phase == "assign"
        else predictions(a.folder, a.expected, a.write)
    )
    print(a.phase, len(data["records"]), sha(data))
