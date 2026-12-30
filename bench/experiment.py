"""A restricted-access retrospective replay with an explicit forecast lock.

Freeze never passes reserved observations to any selector. The input archive is
public, so this proves an algorithmic dependency, not external custody.
"""

from __future__ import annotations

import argparse
import hashlib
import platform
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import numpy as np
import scipy

from fork import check, verify
from fork.io import plain, q, read, require, sha, write
from fork.model import build
from tools.cases import ROOT, archive_rows, cell

from .choice import NAMES, choices, guess, training_data

PLAN = ROOT / "research/benchmark-plan.json"
CODE = tuple(
    [
        ROOT / "fork" / (module + ".py")
        for module in (
            "__init__",
            "io",
            "poly",
            "model",
            "ports",
            "proof",
            "cover",
            "check",
            "search",
            "seeding",
            "engine",
        )
    ]
    + [
        Path(__file__),
        ROOT / "tools/cases.py",
        ROOT / "bench/choice.py",
        ROOT / "tools/read_bit.py",
        ROOT / "tools/bit_data.py",
    ]
)


def file_sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def registration():
    design = read(PLAN)
    require(tuple(design["methods"]) == NAMES, "Methods changed")
    files = [
        *CODE,
        PLAN,
        ROOT / "research/question.md",
        *(
            ROOT / "data/bit" / name
            for name in ("index.json", "development.csv", "assessment.csv", "LICENSE")
        ),
    ]
    return dict(
        format="fork.registration/1",
        files={f.relative_to(ROOT).as_posix(): file_sha(f) for f in files},
        plan=design,
        runtime=dict(
            python=platform.python_version(), scipy=scipy.__version__, numpy=np.__version__
        ),
    )


def from_record(rec, channels):
    _, rows = rec

    def get(s):
        i, axis = s.split(".")
        return float(rows[int(i[1:])][axis + "_mohm"])

    return np.asarray([get(k) for k in channels])


def masked(rec):
    """The planning input carries frequency, three complex pilot readings and labels only."""
    meta, rows = rec
    partial = [{"frequency_hz": d["frequency_hz"]} for d in rows]
    for i in [0, 30, 40]:
        partial[i] = rows[i]
    return cell((meta, partial))


def probe(rec, inputs, key):
    m = build(**inputs)
    a = m.action(key)
    chs = [m.channels[i] for i, e in a.errors]
    require(
        len(chs) == 2 and not set(chs) & {"f20.re", "f20.im", "f10.re", "f10.im"},
        "Reserved observation requested",
    )
    actual = from_record(rec, chs)
    result = deepcopy(inputs)
    result["evidence"]["trials"].append(
        dict(
            action=key,
            values={k: str(v) for k, v in zip(chs, actual, strict=True)},
            reference=rec[0]["run"] + " selected observation",
        )
    )
    return result


def validate(rec):
    m, rows = rec
    require(m["cell"].endswith(("-1", "-2")) and len(rows) in (41, 51), "Unregistered case")
    require(
        tuple(float(rows[i]["frequency_hz"]) for i in (0, 10, 20, 30, 40))
        == (10000, 1000, 100, 10, 1),
        "Different clock",
    )


def training():
    d = archive_rows("development")
    for rec in d.values():
        validate(rec)
    return training_data(list(d.values()), masked, from_record)


def run_case(folder, rec, features, config, seed):
    validate(rec)
    meta, _ = rec
    options = dict(steps=config["exchange"], rounds=config["rounds"], grid=config["grid"])
    start = perf_counter()
    inputs = masked(rec)
    require(inputs["budget"]["limit"] == config["credits"], "Budget changed")
    initial_stats = {}
    initial = verify(**inputs, **options, diagnostics=initial_stats)
    check(initial, **inputs)
    model = build(**inputs)
    # Every policy sees this same pre-probe information. Choices are committed
    # together to keep all subsequent readings behind the same time boundary.
    actions, table, extra = choices(inputs, initial, features, seed)
    decision = dict(initial=initial["certificate_sha256"], actions=actions, scores=table)
    write(folder / "choices.json", decision)
    write(folder / "initial.json", initial)
    planning = perf_counter() - start
    result = {"none": initial}
    results_stats = {"none": initial_stats}
    observations = {"none": inputs}
    for key in sorted({k for k in actions.values() if k}):
        observed = probe(rec, inputs, key)
        stats = {}
        post = verify(**observed, **options, plan_tests=False, diagnostics=stats)
        check(post, **observed)
        result[key] = post
        results_stats[key] = stats
        observations[key] = observed
        write(folder / (key + ".json"), post)
    rows = []
    for name in NAMES:
        key = actions[name]
        price = model.action(key).cost if key else 0
        case = key or "none"
        cert = result[case]
        r = cert["result"]
        single = name == "Single fit"
        prediction = guess(observations[case]) if single else None
        status = (
            ("guess_pass" if prediction <= float(model.limit) else "guess_fail")
            if single
            else r["status"]
        )
        lower, upper = r["claim"]["outer"]
        require(price <= config["credits"], "Over budget")
        rows.append(
            dict(
                run=meta["run"],
                cell=meta["cell"],
                action=key,
                cost=price,
                probes=int(key is not None),
                method=name,
                decision=status,
                claim=prediction,
                interval=None if single else [lower, upper],
                checked=not single,
                certificate=cert["certificate_sha256"],
                pilot_status=initial["result"]["status"],
                lower_cost=initial["result"]["plan"]["adaptive_lower"],
                scale_free=initial["result"]["mechanisms"][0]["status"],
            )
        )
    doc = dict(
        format="fork.frozen-case/1",
        selection_sha256=sha(decision),
        seed=seed,
        forecasts=rows,
        computations=results_stats,
        extra_grid_lp=extra,
    )
    write(folder / "freeze.json", doc)
    print(
        meta["run"],
        "pilot",
        initial["result"]["status"],
        "queries",
        len(result) - 1,
        "attempts",
        sum(x["lp_calls"] for x in results_stats.values()),
        "plan_s",
        round(planning, 3),
        "total_s",
        round(perf_counter() - start, 3),
        flush=True,
    )
    return doc


def check_case(folder, rec, config, seed):
    """Verify the last effect before resuming a long freeze."""
    saved = read(folder / "freeze.json")
    design = masked(rec)
    require(
        seed == saved["seed"] and [r["method"] for r in saved["forecasts"]] == list(NAMES),
        "Wrong run or assignment",
    )
    choices_doc = read(folder / "choices.json")
    require(saved["selection_sha256"] == sha(choices_doc), "Selection drift")
    initial = read(folder / "initial.json")
    check(initial, **design)
    require(initial["certificate_sha256"] == choices_doc["initial"], "Pilot forecast changed")
    for key in {k for k in choices_doc["actions"].values() if k}:
        post = read(folder / (key + ".json"))
        check(post, **probe(rec, design, key))
    for row in saved["forecasts"]:
        k = row["action"]
        doc = read(folder / ((k or "initial") + ".json"))
        require(
            row["run"] == rec[0]["run"]
            and k == choices_doc["actions"][row["method"]]
            and row["cost"] <= config["credits"]
            and row["certificate"] == doc["certificate_sha256"],
            "Forecast identity changed",
        )
        if row["checked"]:
            require(
                row["decision"] == doc["result"]["status"]
                and row["interval"] == doc["result"]["claim"]["outer"],
                "Forecast changed",
            )
    return saved


def freeze(folder, pilot=False):
    reg = registration()
    config = reg["plan"]["caps"]
    write(folder / "registration.json", reg)
    features, count = training()
    print("Development queries for fitted rewards, grid LP calls", count, flush=True)
    split = "development" if pilot else "assessment"
    cases = archive_rows(split)
    groups = {r[0]["cell"] for r in cases.values()}
    if not pilot:
        require(
            len(cases) == 71 and len(groups) == 3 and all(k.endswith("-2") for k in groups),
            "Wrong assessment group",
        )
    cases = list(cases.items())
    if pilot:
        cases = [cases[i] for i in (0, 2, 12, 38, 59, 79)]
    files = {}
    for i, (name, rec) in enumerate(cases):
        fold = folder / name
        seed = reg["plan"]["seed"] + i
        if (fold / "freeze.json").exists():
            data = check_case(fold, rec, config, seed)
        else:
            data = run_case(fold, rec, features, config, seed)
        files[name] = sha(data)
    require(registration() == reg, "Inputs changed during freeze")
    lock = dict(
        format="fork.forecasts/1",
        registration=sha(reg),
        cases=files,
        split=split,
        training_lp=count,
        objective="Loss calculated from two reserved frequencies. No loaded waveform was acquired.",
    )
    write(folder / "lock.json", lock)
    print("Lock", sha(lock), flush=True)


def load_predictions(folder, expected):
    lock = read(folder / "lock.json")
    reg = read(folder / "registration.json")
    require(sha(reg) == lock["registration"] and sha(lock) == expected, "Lock mismatch")
    for k, h in reg["files"].items():
        p = ROOT / k
        require(
            p.resolve().is_relative_to(ROOT)
            and p.suffix in (".py", ".json", ".md", ".csv", "")
            and file_sha(p) == h,
            "Registered code or archive changed",
        )
    cases = archive_rows(lock["split"])
    if lock["split"] == "assessment":
        require(set(cases) == set(lock["cases"]), "Incomplete assessment")
    rows = []
    for name, d in lock["cases"].items():
        case = read(folder / name / "freeze.json")
        require(sha(case) == d, "A prediction changed")
        rows += case["forecasts"]
    return rows, cases


def score(folder, expected):
    rows, cases = load_predictions(folder, expected)
    result = []
    # Only now evaluate the outcome of the hidden load spectrum.
    for r in rows:
        row = cases[r["run"]][1]
        truth = q("0.65") ** 2 * q(row[20]["re_mohm"]) + q("0.4") ** 2 * q(row[10]["re_mohm"])
        ok = truth <= q("11.8")
        pass_ = r["decision"] in ("verified", "guess_pass")
        fail = r["decision"] in ("falsified", "guess_fail")
        ci = r["interval"]
        hit = None
        if ci and None not in ci:
            hit = q(ci[0]) <= truth <= q(ci[1])
        result.append(
            dict(
                **r,
                target=float(truth),
                pass_truth=ok,
                decided=pass_ or fail,
                correct=(ok and pass_) or (not ok and fail),
                false_assurance=pass_ and not ok,
                false_rejection=fail and ok,
                missed_bad=not ok and not fail,
                near_boundary=abs(truth - q("11.8")) <= q("0.1864"),
                interval_hit=hit,
            )
        )
    doc = dict(
        format="fork.archive-scores/1",
        lock=expected,
        source="derived from published spectra",
        new_physical_measurements=0,
        rows=result,
    )
    write(folder / "scores.json", doc)
    for method in NAMES:
        take = [x for x in result if x["method"] == method]
        print(
            method,
            len(take),
            *(
                sum(x[k] for x in take)
                for k in [
                    "correct",
                    "decided",
                    "false_assurance",
                    "false_rejection",
                    "missed_bad",
                    "probes",
                    "cost",
                ]
            ),
            flush=True,
        )
    return plain(doc)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=["pilot", "freeze", "score"])
    cli.add_argument("folder", type=Path)
    cli.add_argument("--expected")
    a = cli.parse_args()
    if a.stage == "score":
        score(a.folder, a.expected)
    else:
        freeze(a.folder, a.stage == "pilot")
