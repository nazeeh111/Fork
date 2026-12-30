"""Score the immutable board paths with a second circuit solution and all cases retained."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from fork.io import q, read, require, sha, write
from fork.model import build

from .boards import checked_cases, exposed
from .fixtures import BASE
from .nodal import equivalents, port


def independent(obj):
    s = obj["specification"]
    raw = obj["values_mohm"]
    z = {k: port(s["elements"], v) for k, v in s["tones_hz"].items()}
    error = max(abs(z[k] - complex(float(raw[k + ".re"]), float(raw[k + ".im"]))) for k in z)
    require(error < 1e-5, "Nodal and ngspice results disagree")
    current = s["load_rms_A"]
    val = sum(float(i) ** 2 * (1.2 + z[k].real) for k, i in current.items())
    truth = sum(q(i) ** 2 * (q("1.2") + q(raw[k + ".re"])) for k, i in current.items())
    require(
        abs(float(truth) - val) < 1e-4 and (truth <= 230) == (val <= 230),
        "Task verdict changed in second solver",
    )
    modes = equivalents(s)
    residual = None
    matches = modes is not None
    outside = []
    if modes is not None:
        m = build(**exposed(obj))
        for k, t, _w in modes:
            g = next(g for g in m.groups if g.name == k)
            if not g.lo <= q(t) <= g.hi:
                outside.append([k, t, str(g.lo), str(g.hi)])
        matches = not outside
        if outside:
            # Allow the analytical ladder poles in the independent circuit
            # cross-check only. Nothing in the pilot or a forecast is revised.
            test = exposed(obj)
            for group in test["design"]["plant"]["blocks"]:
                if group["mode"] == "RC":
                    group["pole_hz"] = [1, 1000000]
            m = build(**test)
        y = m.validate(modes)
        residual = max(abs(float(v) - float(raw[k])) for k, v in zip(m.channels, y, strict=True))
        require(residual < 1e-5, "Proposed bounded-family control failed to replay")
    return truth, dict(
        case=obj["case"],
        family=s["family"],
        max_complex_error_mohm=error,
        mW_nodal=val,
        mW_ngspice=str(truth),
        foster_modes=modes,
        mode_error_mohm=residual,
        validation_envelope_match=matches,
        unexpected_poles=outside,
    )


def row(obj, truth, name, record, stage, certified, path=()):
    s = obj["specification"]
    actual = truth <= 230
    status = record["status"]
    positive = status == "verified"
    negative = status == "falsified"
    ci = record["interval"]
    covered = None
    if ci is not None and certified and ci[0] is not None and ci[1] not in (None, "infinite"):
        covered = q(ci[0]) <= truth <= q(ci[1])
    return dict(
        id=obj["case"],
        family=s["family"],
        has_guards=s["guards"],
        intended_scope="nominal" if s["family"] not in ("overload", "sharp") else "outside",
        stage=stage,
        method=name,
        certified_method=certified,
        decision=status
        if certified
        else "guess_pass"
        if positive
        else "guess_fail"
        if negative
        else status,
        truth_mW=float(truth),
        actual_pass=actual,
        decided=positive or negative,
        correct=(actual and positive) or (not actual and negative),
        false_release=positive and not actual,
        false_reject=negative and actual,
        missed=not actual and not negative,
        found_violation=not actual and negative,
        queries=len(path),
        cost=record.get("spent", 0),
        path=path,
        finite_coverage=covered,
        interval=ci,
    )


def stats(rows):
    counts = {
        k: sum(r[k] for r in rows)
        for k in (
            "correct",
            "decided",
            "false_release",
            "false_reject",
            "missed",
            "found_violation",
            "cost",
            "queries",
        )
    }
    counts.update(
        n=len(rows),
        violations=sum(not r["actual_pass"] for r in rows),
        decisions=dict(Counter(r["decision"] for r in rows)),
        covered=sum(r["finite_coverage"] is True for r in rows),
        finite=sum(r["finite_coverage"] is not None for r in rows),
    )
    counts["cost_per_correct"] = (
        round(counts["cost"] / counts["correct"], 5) if counts["correct"] else None
    )
    counts["cost_per_decision"] = (
        round(counts["cost"] / counts["decided"], 5) if counts["decided"] else None
    )
    return counts


def aggregate(rows, field):
    out = {}
    for stage in ("pilot", "after"):
        part = [r for r in rows if r["stage"] == stage]
        out[stage] = {}
        for name in dict.fromkeys(r["method"] for r in part):
            subs = [r for r in part if r["method"] == name]
            if field:
                out[stage][name] = {
                    value: stats([r for r in subs if r[field] == value])
                    for value in sorted(set(r[field] for r in subs))
                }
            else:
                out[stage][name] = stats(subs)
    return out


def score(folder, expected):
    rows = []
    simulations = []
    work = Counter()
    per = defaultdict(list)
    for obj, d in checked_cases(folder, expected):
        truth, check = independent(obj)
        simulations.append(check)
        for k, v in d["approximations"].items():
            rows.append(row(obj, truth, k, v, "pilot", False))
        for name, path in d["methods"].items():
            if name not in ("Random order", "Fixed pair"):
                rows.append(row(obj, truth, name, path[0], "pilot", True))
            actions = [p["next"] for p in path if p["next"]]
            require(
                len(set(actions)) == len(actions) <= 2 and path[-1]["spent"] <= 12,
                "Inconsistent cap",
            )
            rows.append(row(obj, truth, name, path[-1], "after", True, actions))
            per[name].append(sum(d["calls"][s["input"]]["lp_calls"] for s in path))
        for x in d["calls"].values():
            work.update(x)
        work["receipts"] += len(d["calls"])
    validated = {v["case"] for v in simulations if v["validation_envelope_match"]}
    for r in rows:
        r["validated_scope"] = "within" if r["id"] in validated else "outside"
    require(len(simulations) == 48 and len(rows) == 480, "Incomplete panel")
    doc = dict(
        format="fork.board-scores/1",
        lock=expected,
        source="Synthetic test fixtures only, scored against ngspice with independent nodal analysis.",
        new_physical_trials=0,
        aggregate=aggregate(rows, None),
        strata=aggregate(rows, "intended_scope"),
        validated=aggregate(rows, "validated_scope"),
        by_family=aggregate(rows, "family"),
        optimizer_totals=dict(work),
        lp_counts_on_shared_paths={
            n: dict(total=sum(s), max=max(s), n=len(s)) for n, s in per.items()
        },
        simulator_max_error_mohm=max(x["max_complex_error_mohm"] for x in simulations),
        fixtures=simulations,
        rows=rows,
    )
    return doc


def table(d):
    text = [
        "# Synthetic board stress study",
        "",
        d["source"],
        "",
        "Every row starts with the same pilot. The second stage allows at most two paid tests costing at most twelve credits. A test can directly purchase an operating-tone reading. All published figures include undecided and inconsistent cases. The point fit and coarse grid are uncertified pilot controls.",
        "",
        "| Stage | Method | n | Violating | Decisions | Correct | Detected failures | False releases | False rejects | Missed failures | Queries | Cost |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    def show(stage, method, t):
        text.append(
            f"| {stage} | {method} | {t['n']} | {t['violations']} | {t['decided']} | {t['correct']} | {t['found_violation']} | {t['false_release']} | {t['false_reject']} | {t['missed']} | {t['queries']} | {t['cost']} |"
        )

    # Recover the prescribed evaluation order from the immutable sequence of
    # rows. Serialized dictionary keys are canonically sorted.
    for phase in ("pilot", "after"):
        for method in dict.fromkeys(r["method"] for r in d["rows"] if r["stage"] == phase):
            show(phase, method, d["aggregate"][phase][method])
    for field, display in (("strata", "after"), ("validated", "checked")):
        for method in dict.fromkeys(r["method"] for r in d["rows"] if r["stage"] == "after"):
            for scope, t in sorted(d[field]["after"][method].items()):
                show(display + " / " + scope, method, t)
    text.extend(
        [
            "",
            "The nominal group originally counted 32 designs. The independent conversion of board-12 found a 73.3605 kHz pole above the 60 kHz limit. Only 31 nominal recipes were confirmed by in-range witnesses. The other 17 include that ladder and the 16 deliberately sharp or oversized modes. The planned grouping and the additional checked grouping are both shown. Only the independent replay of the equivalent ladder uses a wider pole range. The original proposals, evidence, thresholds and forecasts are unchanged. A recipe outside the envelope may still admit an in-range equivalent at the finite observations.",
            "",
            "A false release here means a simulated breach despite a passing decision. For an approximation or a narrower envelope this is a miss under that model. Inspect the relevant receipt and its declared uncertainty set. Cost does not include the common pilot. The grid and point fit have no paid final stage.",
            "",
            "These are deliberately constructed stress cases with one deterministic simulator per part recipe. The sweep is noise free and the tolerances are assumed. No general release rate or hardware savings follow from these numbers.",
            "",
        ]
    )
    return "\n".join(text)


PUBLISHED_LOCK = "e62e16cb3b94bd2e6c322a97d88d165e4e6084219e8624278e36c2a86c179c83"
PUBLISHED_SCORES = "8abb99f1df2c62d3d8fc3cfc5e959d18c24a906966b7a4232708df533340158d"


def check_replay(saved, computed):
    """Check published bytes first. Floating nodal diagnostics may differ by version."""
    from copy import deepcopy

    if saved["lock"] == PUBLISHED_LOCK:
        require(sha(saved) == PUBLISHED_SCORES, "Published scores changed")
    actual = deepcopy(computed)
    for s, a in zip(saved["fixtures"], actual["fixtures"], strict=True):
        for k, tol in (
            ("mW_nodal", "1e-9"),
            ("max_complex_error_mohm", "1e-9"),
            ("mode_error_mohm", "1e-9"),
        ):
            if s[k] is not None:
                require(abs(q(s[k]) - q(a[k])) <= q(tol), "Numerical cross-check drift")
                a[k] = s[k]
    require(
        abs(q(saved["simulator_max_error_mohm"]) - q(actual["simulator_max_error_mohm"]))
        <= q("1e-9"),
        "Maximum residual changed",
    )
    actual["simulator_max_error_mohm"] = saved["simulator_max_error_mohm"]
    require(sha(saved) == sha(actual), "Forecast, score or case identity differs")
    return True


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=BASE)
    p.add_argument("--expected", required=True)
    p.add_argument("--save", action="store_true")
    a = p.parse_args()
    d = score(a.folder, a.expected)
    if a.save:
        write(a.folder / "scores.json", d)
        write(a.folder / "findings.md", table(d).encode())
    else:
        require(
            check_replay(read(a.folder / "scores.json"), d)
            and (a.folder / "findings.md").read_text() == table(d),
            "Board report changed",
        )
    print(table(d))
    print(d["optimizer_totals"], d["simulator_max_error_mohm"])
