"""Score a sealed second laboratory without refitting the observation policy."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from fork.io import Q, plain, q, require, sha

from .arts import ACTIONS, prefix_status
from .arts_score import correction, package, predicted, resamples, tally
from .sodium import FOLDER, confirm, opened
from .sodium_agents import CONDITIONS, MENU, RULES
from .sodium_data import frames

NAMES = (*RULES, "Uniform", "Matched")
PRIMARY = "2500000-5000"


def report(rows, names=NAMES):
    result = {a: Counter() for a in names}
    for r in rows:
        for k in names:
            tally(result[k], r[k])
    return {k: package(total) for k, total in result.items()}


def one(a, b, truth, f, e):
    ref = truth["uv"][0]
    ceiling = ref - f
    delta = [ref - x for x in truth["uv"][1:]]
    require(delta[:9] == b["drops"] and truth["uv"][:2] == a["pilot"], "Different measurement")
    y = delta[-1]
    more = correction(delta, e)
    issued = a["questions"][f"{f}-{e}"]
    candidates = {}
    signs = {}
    for j in MENU:
        d = b["bounds"][str(e)][str(j)]
        z = prefix_status(d, ceiling)
        signs[j] = z
        candidates[j] = predicted(d, max(j - 1, 0), int(j > 0), z, y, ceiling, more)
    require(issued["prior"] == signs[0], "Different pilot")
    schedule = issued["choice"]
    require(signs[0] == "ambiguous" or not any(schedule.values()), "Bought after settling")
    buy = schedule["Transport"]
    fit = b["estimate"][str(buy)]
    pilot = delta[0]
    comparison = {}
    for key, guess in (("Single fit", fit), ("Constant pilot", pilot)):
        comparison[key] = Counter(
            n=1,
            reads=int(buy > 0 and key == "Single fit"),
            wait=max(0, buy - 1) if key == "Single fit" else 0,
            abs_uv=abs(guess - y),
            false_pass=int(guess <= ceiling < y),
            false_rejection=int(y <= ceiling < guess),
            correct=int((guess <= ceiling) == (y <= ceiling)),
        )
    return dict(
        available=candidates,
        schedule=schedule,
        open=signs[0] == "ambiguous",
        conflict=more,
        points=comparison,
        verdict=signs[buy],
    )


def group(cases):
    chosen = Counter(r["schedule"]["Transport"] for r in cases if r["open"])
    out = []
    for r in cases:
        row = {name: r["available"][k] for name, k in r["schedule"].items()}
        for name in ("Uniform", "Matched"):
            if not r["open"]:
                row[name] = r["available"][0]
                continue
            total = Counter()
            weights = Counter(ACTIONS) if name == "Uniform" else chosen
            for j, w in weights.items():
                tally(total, r["available"][j], Q(w, weights.total()))
            row[name] = total
        out.append(row)
    for field in ("reads", "wait"):
        require(
            sum(r["Transport"][field] - r["Matched"][field] for r in out) == 0,
            "Unequal allocation control",
        )
    return out


def compare(by_cell):
    stats = {}
    for name in NAMES:
        if name == "Transport":
            continue
        stats[name] = {}
        for measure in ("loss", "correct", "wait", "false_pass"):
            differences = []
            for v in by_cell.values():
                ours, other = (v[k]["raw"] for k in ("Transport", name))
                diff = q(ours[measure]) - q(other[measure])
                differences.append(diff / q(ours["starts"]))
            stats[name][measure] = resamples(differences)
    return stats


def scores(a, b, truth, f, e):
    files = defaultdict(list)
    points = defaultdict(Counter)
    conflicts = {}
    verdicts = Counter()
    for k, v in truth.items():
        r = one(a[k], b[k], v, f, e)
        files[k.split("_step")[0]].append(r)
        if r["conflict"]:
            conflicts[k] = r["conflict"]
        verdicts[r["verdict"]] += 1
        for source, record in r["points"].items():
            points[source].update(record)
    rows = {name: group(d) for name, d in files.items()}
    pooled = report(r for block in rows.values() for r in block)
    cells = {
        k: report(r for name, block in rows.items() if name[0] == k for r in block)
        for k in ("1", "2", "3")
    }
    strata = {
        k: report(
            r for name, block in rows.items() if name.endswith("low-pulse") == flag for r in block
        )
        for k, flag in (("lower", True), ("higher", False))
    }
    by_file = {
        k: {
            name: {
                t: metrics["raw"][t]
                for t in ("correct", "starts", "false_pass", "false_rejection", "wait", "loss")
            }
            for name, metrics in report(v).items()
        }
        for k, v in rows.items()
    }
    return dict(
        aggregate=pooled,
        by_cell=cells,
        by_file=by_file,
        by_magnitude=strata,
        decisions=dict(verdicts),
        minimum_extra_uv=conflicts,
        points={k: {**dict(z), "mae_mv": Q(z["abs_uv"], 1000 * z["n"])} for k, z in points.items()},
        paired=compare(cells) if f"{f}-{e}" == PRIMARY else {},
    )


def summary(root, expected, save=False):
    b = opened(root, "forecasts", expected)
    a = opened(root, "assignments", b["pilots"])
    truth, meta = frames("score")
    require(
        meta == a["files"] and set(truth) == set(a["records"]) == set(b["records"]),
        "Different start count",
    )
    audit = [row["audit"] for row in truth.values()]
    times = [r["elapsed_ms"][-1] for r in audit]
    conditions = dict(
        files=len(meta),
        starts=len(truth),
        duplicate_headers=sum(x["duplicate_headers"] for x in meta.values()),
        rows=sum(x["rows"] for x in meta.values()),
        terminal_ms=[min(times), max(times)],
        max_offset_ms=max(
            abs(t - 500 * j) for x in audit for j, t in enumerate(x["elapsed_ms"], 1)
        ),
        max_abs_rest_ua=max(abs(x["reference_ua"]) for x in audit),
        current_ua=[min(r["pulse_ua"][0] for r in audit), max(r["pulse_ua"][1] for r in audit)],
    )
    metrics = {f"{f}-{e}": scores(a["records"], b["records"], truth, f, e) for f, e in CONDITIONS}
    result = plain(
        dict(
            format="fork.na-scores/1",
            source=a["source"],
            assignments=b["pilots"],
            forecast=expected,
            model=a["model"],
            trained=a["trained"],
            conditions=conditions,
            results=metrics,
        )
    )
    return confirm(root, "summary", result, save)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected", required=True)
    p.add_argument("--folder", type=Path, default=FOLDER)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    obj = summary(args.folder, args.expected, args.write)
    for key, v in obj["results"].items():
        print(key)
        for name in NAMES:
            total = v["aggregate"][name]
            print(
                name,
                *[
                    total["raw"][k]
                    for k in (
                        "correct",
                        "false_pass",
                        "false_rejection",
                        "missed",
                        "reads",
                        "wait",
                        "covered",
                        "inconsistent",
                    )
                ],
                total["mean_loss"],
            )
        print("Conflicts", len(v["minimum_extra_uv"]), "Point fits", v["points"])
    print(obj["conditions"])
    print("Score", sha(obj))
