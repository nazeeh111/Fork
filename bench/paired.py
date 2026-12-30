"""Release diagnostics computed directly from each paid path, including missed cases."""

from __future__ import annotations

from collections import Counter

from fork.io import read, require, sha, write
from tools.cases import ROOT

from .analyze import LOCK
from .score_boards import PUBLISHED_SCORES


def analysis():
    scores = read(ROOT / "results/boards/scores.json")
    bit = read(ROOT / "results/bit/scores.json")
    require(sha(scores) == PUBLISHED_SCORES and bit["lock"] == LOCK, "Unexpected inputs")
    records = {
        m: {r["id"]: r for r in scores["rows"] if r["stage"] == "after" and r["method"] == m}
        for m in scores["aggregate"]["after"]
    }
    ref = records["Full envelope"]
    diffs = {}
    for method, v in records.items():
        require(set(v) == set(ref) and len(v) == 48, "Unmatched panel")
        changes = Counter()
        for i, s in ref.items():
            other = v[i]
            changes["different_verdict"] += s["decision"] != other["decision"]
            changes["full_correct_only"] += s["correct"] and not other["correct"]
            changes["other_correct_only"] += other["correct"] and not s["correct"]
            changes["full_cheaper"] += s["cost"] < other["cost"]
            changes["other_cheaper"] += s["cost"] > other["cost"]
            changes["same_cost"] += s["cost"] == other["cost"]
            changes["full_minus_other_cost"] += s["cost"] - other["cost"]
        diffs[method] = dict(changes)
    cases = {
        name: dict(Counter(", ".join(r["path"]) or "skip" for r in v.values()))
        for name, v in records.items()
    }
    high = [r for r in ref.values() if r["false_release"]]
    paid = [r for r in bit["rows"] if r["method"] == "Fork" and not r["decided"] and r["probes"]]
    short = [r["run"] for r in read(ROOT / "data/bit/index.json")["runs"] if r["points"] == 41]
    return dict(
        format="fork.paired-audit/1",
        paired_boards=diffs,
        purchased_paths=cases,
        false_releases=[
            dict(id=r["id"], family=r["family"], paid=r["cost"], guards=r["has_guards"])
            for r in high
        ],
        paid_abstentions=dict(runs=[r["run"] for r in paid], cost=sum(r["cost"] for r in paid)),
        short_sweeps=short,
        battery_cost_lower=dict(
            Counter(
                str(r["lower_cost"])
                for r in bit["rows"]
                if r["method"] == "Fork" and r["pilot_status"] == "ambiguous"
            )
        ),
        battery_stage_0=dict(
            Counter(r["scale_free"] for r in bit["rows"] if r["method"] == "Fork")
        ),
    )


if __name__ == "__main__":
    result = analysis()
    write(ROOT / "results/paired.json", result)
    print(result)
