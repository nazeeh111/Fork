"""Recompute archive outcomes independently of the selection and simulation code.

Run with standard Python, even after retiring the numerical optimizer. Bind receipts
to the reconstructed public inputs, verify the recorded scores and aggregate only
after the lock, identities, awards and prices check out.
"""

from __future__ import annotations

import argparse
import hashlib
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path
from statistics import mean, median
from zipfile import ZipFile

from fork import check
from fork.io import encode, q, read, require, sha, write
from tools.cases import ROOT, archive_rows, cell

LOCK = "e700a49fa84478d8a4d1d3b96dffc42278055f99503aea81c3538881822e70d9"
BUNDLE = "a1dda46c05fbfb789a3283488d1677559a2b14908f095a868721659baa9d7c85"
BASE = ROOT / "results/bit"


def assert_archive(source, reg):
    require(
        hashlib.sha256(source.read_bytes()).hexdigest() == BUNDLE,
        "Registered source bundle changed",
    )
    with ZipFile(source) as z:
        for k, h in reg["files"].items():
            require(hashlib.sha256(z.read(k)).hexdigest() == h, "Snapshot mismatch: " + k)
            if k.startswith("data/"):
                require(
                    hashlib.sha256((ROOT / k).read_bytes()).hexdigest() == h, "Public data changed"
                )


def pins_for(record, action):
    inputs = cell(record)
    if not action:
        return inputs
    options = [a for a in inputs["budget"]["actions"] if a["id"] == action and a["permitted"]]
    require(len(options) == 1, "Unknown action")
    values = {}
    for name in options[0]["error"]:
        tone, axis = name.split(".")
        require(tone not in ("f10", "f20"), "Target leaked into an observation")
        x = record[1][int(tone[1:])][axis + "_mohm"]
        values[name] = str(float(x))
    inputs["evidence"]["trials"].append(
        dict(action=action, values=values, reference=record[0]["run"] + " selected observation")
    )
    return inputs


def independently_score(x, rec):
    truth = q(rec[1][10]["re_mohm"]) * Fraction(4, 25) + q(rec[1][20]["re_mohm"]) * Fraction(
        169, 400
    )
    valid = truth <= Fraction(59, 5)
    release = x["decision"] in ("verified", "guess_pass")
    reject = x["decision"] in ("falsified", "guess_fail")
    interval = x["interval"]
    covered = None
    if interval and None not in interval:
        covered = q(interval[0]) <= truth <= q(interval[1])
    return dict(
        **x,
        target=float(truth),
        pass_truth=valid,
        decided=release or reject,
        correct=(valid and release) or (not valid and reject),
        false_assurance=release and not valid,
        false_rejection=reject and valid,
        missed_bad=not valid and not reject,
        near_boundary=abs(truth - Fraction(59, 5)) <= Fraction(233, 1250),
        interval_hit=covered,
    )


def audit(folder=BASE, expected=LOCK, *, replay=True):
    lock = read(folder / "lock.json")
    reg = read(folder / "registration.json")
    require(
        sha(lock) == expected and sha(reg) == lock["registration"],
        "Predictions or registration changed",
    )
    require(lock["split"] == "assessment", "Not the assessment split")
    if expected == LOCK:
        assert_archive(BASE.parent / "bit-sources.zip", reg)
    order = reg["plan"]["methods"]
    rows = archive_rows("assessment")
    dev = archive_rows("development")
    ids = {r[0]["cell"] for r in rows.values()}
    require(
        len(ids) == 3
        and len(rows) == 71
        and len(dev) == 80
        and ids.isdisjoint({r[0]["cell"] for r in dev.values()}),
        "Split changed",
    )
    require(rows.keys() == lock["cases"].keys(), "Incomplete case panel")
    scores = read(folder / "scores.json")
    require(
        scores["lock"] == expected and scores["new_physical_measurements"] == 0,
        "Invalid results provenance",
    )
    final = []
    hist = Counter()
    misses = []
    budgets = defaultdict(Counter)
    count = Counter()
    caveats = Counter()
    for j, (run, digest) in enumerate(lock["cases"].items()):
        rec = rows[run]
        path = folder / run
        frozen = read(path / "freeze.json")
        decisions = read(path / "choices.json")
        require(
            sha(frozen) == digest and sha(decisions) == frozen["selection_sha256"],
            "Forecast digest mismatch",
        )
        require(
            frozen["seed"] == reg["plan"]["seed"] + j
            and [x["method"] for x in frozen["forecasts"]] == order,
            "Case assignment changed",
        )
        initial = read(path / "initial.json")
        require(initial["certificate_sha256"] == decisions["initial"], "Different starting point")
        basestatus = initial["result"]["status"]
        hist[basestatus] += 1
        selected = decisions["actions"]
        req = initial["result"]["plan"]["request"]
        require(
            selected["Fork"] == (req and req["action"])
            and selected["No query"] is None
            and selected["Single fit"] == selected["D-optimal"],
            "Policy assignment mismatch",
        )
        docs = {}
        for act in {None, *selected.values()}:
            doc = read(path / ((act or "initial") + ".json"))
            if replay:
                check(doc, **pins_for(rec, act))
            docs[act] = doc
            count["receipts"] += 1
            count["lp_check_oracle"] += frozen["computations"][act or "none"]["lp_calls"]
            count["failed_numerics"] += frozen["computations"][act or "none"]["failed_numerics"]
        count["lp_feature_grid"] += frozen["extra_grid_lp"]
        count["lp_pilot"] += frozen["computations"]["none"]["lp_calls"]
        for x in frozen["forecasts"]:
            act = x["action"]
            name = x["method"]
            d = docs[act]
            status = d["result"]["status"]
            spent = d["result"]["plan"]["spent"]
            require(
                x["cell"] == rec[0]["cell"]
                and x["run"] == run
                and x["pilot_status"] == basestatus
                and selected[name] == act
                and x["certificate"] == d["certificate_sha256"],
                "Identity mismatch",
            )
            require(
                x["cost"] == spent <= 8
                and x["probes"] == int(act is not None)
                and x["checked"] == (name != "Single fit"),
                "Access or cost mismatch",
            )
            if x["checked"]:
                require(
                    x["interval"] == d["result"]["claim"]["outer"]
                    and x["decision"] == status
                    and x["claim"] is None,
                    "Incorrect decision",
                )
            else:
                require(
                    x["decision"] == ("guess_pass" if q(x["claim"]) <= q("11.8") else "guess_fail")
                    and x["interval"] is None,
                    "Invalid single fit record",
                )
            if act:
                budgets[name]["post_query_lp"] += frozen["computations"][act]["lp_calls"]
            evaluated = independently_score(x, rec)
            final.append(evaluated)
            if name == "Fork" and not evaluated["correct"]:
                caveats[status] += 1
                misses.append(
                    dict(
                        run=run,
                        reason=status,
                        action=act,
                        target=round(evaluated["target"], 6),
                        above=not evaluated["pass_truth"],
                        interval=evaluated["interval"],
                        plan=initial["result"]["plan"]["status"],
                    )
                )
    require(
        encode(final) == encode(scores["rows"]),
        "Recorded score differs from independent recomputation",
    )
    count["lp_development"] = lock["training_lp"]
    return final, dict(
        methods=order,
        cells=sorted(ids),
        pilot=dict(hist),
        work=dict(count),
        marginal_work=dict(budgets),
        abstentions=dict(caveats),
        misses=misses,
    )


def summary(group):
    cols = (
        "decided",
        "correct",
        "false_assurance",
        "false_rejection",
        "missed_bad",
        "probes",
        "cost",
        "pass_truth",
        "near_boundary",
    )
    r = {k: sum(x[k] for x in group) for k in cols}
    widths = [
        float(q(x["interval"][1]) - q(x["interval"][0]))
        for x in group
        if x["interval_hit"] is not None
    ]
    guesses = [abs(float(x["claim"]) - float(x["target"])) for x in group if not x["checked"]]
    r.update(
        n=len(group),
        count=dict(Counter(x["decision"] for x in group)),
        above_limit=len(group) - r["pass_truth"],
        verified_correct=sum(x["decision"] == "verified" and x["correct"] for x in group),
        falsified_correct=sum(x["decision"] == "falsified" and x["correct"] for x in group),
        certified_correct=sum(x["checked"] and x["correct"] for x in group),
        covered=sum(x["interval_hit"] is True for x in group),
        finite_intervals=len(widths),
        median_width=round(median(widths), 6) if widths else None,
        mean_width=round(mean(widths), 6) if widths else None,
        point_mae=round(mean(guesses), 6) if guesses else None,
    )
    for k in ("correct", "decided"):
        for num in ("cost", "probes"):
            r[num + "_per_" + k] = round(r[num] / r[k], 6) if r[k] else None
    return r


def small_sample(x):
    """Paired macro effects. All 27 three-cluster draws and 8 sign flips."""
    import math

    k = len(x)
    require(k == 3, "This exact resampling design requires three distinct identifiers")
    avg = sum(x, Fraction(0)) / k
    replicates = sorted(sum(z, Fraction(0)) / k for z in product(x, repeat=k))
    signs = list(product((-1, 1), repeat=k))
    p = Fraction(
        sum(abs(sum(v * s for v, s in zip(x, comb, strict=True))) >= abs(sum(x)) for comb in signs),
        len(signs),
    )
    return dict(
        delta=round(float(avg), 6),
        percentile95=[
            round(float(replicates[math.ceil(len(replicates) * f) - 1]), 6) for f in (0.025, 0.975)
        ],
        two_sided_sign_p=float(p),
        cell_effects=[round(float(v), 6) for v in x],
    )


def aggregate(records, meta):
    details = {}
    for name in meta["methods"]:
        group = [x for x in records if x["method"] == name]
        details[name] = dict(
            all=summary(group),
            away_from_threshold=summary([x for x in group if not x["near_boundary"]]),
            by_cell={c: summary([x for x in group if x["cell"] == c]) for c in meta["cells"]},
            ambiguous_only=summary([x for x in group if x["pilot_status"] == "ambiguous"]),
        )
    comparisons = {}
    for name in details:

        def delta(metric, other=name):
            v = []
            for c in meta["cells"]:
                a, b = (details[m]["by_cell"][c] for m in ("Fork", other))
                v.append(Fraction(a[metric] - b[metric], a["n"]))
            return small_sample(v)

        comparisons[name] = {k: delta(k) for k in ("correct", "cost", "probes")}
    return dict(
        format="fork.comparison/1",
        source="Published BIT-EIS measurements. The load target is derived. No loaded waveform or new trial.",
        **meta,
        statistics=details,
        paired_Fork_minus_other=comparisons,
    )


def table(stats):
    h = [
        "# Frozen battery replay",
        "",
        stats["source"],
        "",
        "Correct includes the single fit's guesses. Every other method must supply a universal certificate. Missed violations include abstentions. Coverage compares a deterministic interval with a noisy two-frequency proxy, and excludes cases lacking finite bounds. Expenses are marginal credits after the common three-tone pilot.",
        "",
        "| Selector | Correct / 71 | Decisions | False releases | False rejects | Missed violations | Extra tests | Credits | Credits / correct | Covered / finite | Median width, mW |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for method in stats["methods"]:
        z = stats["statistics"][method]["all"]
        cov = f"{z['covered']}/{z['finite_intervals']}" if z["finite_intervals"] else "—"
        h.append(
            f"| {method} | {z['correct']} | {z['decided']} | {z['false_assurance']} | {z['false_rejection']} | {z['missed_bad']} | {z['probes']} | {z['cost']} | {z['cost_per_correct']:.3f} | {cov} | {z['median_width'] or '—'} |"
        )
    h += [
        "",
        "## Identifier-level effects",
        "",
        "Difference in correct fractions, Fork minus the other method. Each identifier gets equal weight. The percentile endpoints use all 27 draws of three identifiers with replacement. The two-sided sign test enumerates all eight sign configurations and presumes sign exchangeability. With three identifiers the minimum two-sided p is 0.25. These are descriptive sensitivities.",
        "",
        "| Comparator | Three paired differences | Mean | 95% resampling range | Sign p |",
        "|---|---|---:|---|---:|",
    ]
    for method in stats["methods"][1:]:
        e = stats["paired_Fork_minus_other"][method]["correct"]
        h.append(
            f"| {method} | {e['cell_effects']} | {e['delta']} | {e['percentile95']} | {e['two_sided_sign_p']} |"
        )
    h += [
        "",
        "## Above-limit cases",
        "",
        "| Sweep | Target, mW | Why no determination | Selected | Interval, mW |",
        "|---|---:|---|---|---|",
    ]
    for x in stats["misses"]:
        if x["above"]:
            h.append(
                f"| {x['run']} | {x['target']} | {x['reason']} | {x['action'] or x['plan']} | {x['interval'] if None not in x['interval'] else '—'} |"
            )
    h += [
        "",
        "With only three violations, a constant pass guess already gets 68 of 71 right. None of the checked selectors supplied a universal violation decision. No comparative superiority, tenfold cost reduction or empirical safety rate follows. The complete file includes every action, every miss, counts by cell, sensitivity excluding near-threshold cases, and numbers of solver calls.",
        "",
    ]
    return "\n".join(h)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=BASE)
    p.add_argument("--expected", default=LOCK)
    p.add_argument(
        "--quick",
        action="store_true",
        help="Only check lock, identity and arithmetic. Skip proof replay.",
    )
    a = p.parse_args()
    records, meta = audit(a.folder, a.expected, replay=not a.quick)
    stats = aggregate(records, meta)
    stats["lock"] = a.expected
    human = table(stats)
    if not a.quick:
        write(a.folder / "summary.json", stats)
        write(a.folder / "findings.md", human.encode())
    print(human)
    print(stats["work"])
