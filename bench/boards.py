"""Matched two-test simulation replay. The planner receives no circuit or family tag."""

from __future__ import annotations

import argparse
import hashlib
from copy import deepcopy
from pathlib import Path
from random import Random

from fork import check, verify
from fork.io import read, require, sha, write
from fork.model import build, program
from fork.openport import project
from tools.cases import ROOT, observation, rail

from .fixtures import BASE, PLAN, generate

READY = ("verified", "falsified", "inconsistent")
ACTIVE = ("No resonance", "Full envelope", "Unrestricted passive", "Fixed pair", "Random order")


def exposed(obj):
    meta = obj["specification"]
    source = obj["values_mohm"]
    x = rail()
    x["design"]["id"] = "ripple"
    x["design"]["condition"] = x["evidence"]["condition"] = "independent board"
    x["design"]["plant"].update(tones_hz=meta["tones_hz"], load_rms_A=meta["load_rms_A"])
    x["evidence"]["reference"] = "Simulated AC pilot. Individual samples are reported in milliohms."
    obs = []
    for key in ("low", "start", "high"):
        obs += observation(key, source[key + ".re"], source[key + ".im"], "0.4")
    if meta["guards"]:
        for key in ("ga", "gb"):
            obs += observation(key, source[key + ".re"], error="0.22")
    x["evidence"]["observations"] = obs
    return x


def observe(current, action, source):
    m = build(**current)
    a = m.action(action)
    require(a.cost <= m.budget and len(m.used) < 2, "Over budget")
    keys = [m.channels[i] for i, _ in a.errors]
    new = deepcopy(current)
    new["evidence"]["trials"].append(
        dict(
            action=action,
            values={k: source[k] for k in keys},
            reference="Purchased deterministic AC point",
        )
    )
    return new


def point_estimates(inputs):
    from fork.search import Stats, arrays, initial, solve_lp

    from .choice import guess

    single = guess(inputs)
    m = build(**inputs)
    stats = Stats()
    sites = {g: initial(g, 5) for g in m.groups}
    p = program(m, "max")
    _, a, b, c = arrays(p, sites)
    top = solve_lp(-c, a, b, stats)
    bottom = solve_lp(c, a, b, stats)
    if top.success and bottom.success:
        lo, hi = bottom.fun + float(m.offset), -top.fun + float(m.offset)
        approx = dict(
            status="verified"
            if hi <= float(m.limit)
            else "falsified"
            if lo > float(m.limit)
            else "ambiguous",
            interval=[lo, hi],
        )
    else:
        approx = dict(status="inconsistent" if top.status == 2 else "unresolved", interval=None)
    return {
        "Single fit": dict(
            status="verified" if single <= float(m.limit) else "falsified",
            interval=[single, single],
        ),
        "5-interval grid": approx,
    }


def verdict(parent, method):
    if method == "Unrestricted passive":
        r = project(build(**parent["inputs"]))[0]
        interval = [r.get("infimum"), r.get("supremum")]
        return r["status"], interval
    r = parent["result"]
    return r["status"], r["claim"]["outer"]


def policy(method, parent, seed):
    status = verdict(parent, method)[0]
    m = build(**parent["inputs"])
    if status in READY or len(m.used) >= 2 or m.budget == 0:
        return None
    if method == "Unrestricted passive":
        r = project(m)[0].get("minimax", {})
        return (r["batch"] or [None])[0] if r.get("status") == "available" else None
    if method == "Fixed pair":
        return next(
            (x for x in ("sweep-a", "sweep-b") if x not in m.used and m.action(x).cost <= m.budget),
            None,
        )
    if method == "Random order":
        options = [a.key for a in m.allowed if a.cost <= m.budget]
        return Random(seed + len(m.used) * 371).choice(options) if options else None
    req = parent["result"]["plan"]["request"]
    return req and req["action"]


def signature(x):
    return hashlib.sha256((ROOT / x).read_bytes()).hexdigest()


def registration(folder):
    catalog = generate(folder, False)
    members = [
        "research/boards-plan.json",
        "bench/fixtures.py",
        "bench/boards.py",
        "bench/choice.py",
        "tools/cases.py",
    ]
    members.extend(
        "fork/" + k + ".py"
        for k in [
            "__init__",
            "check",
            "cover",
            "engine",
            "io",
            "model",
            "openport",
            "poly",
            "ports",
            "proof",
            "search",
            "seeding",
            "spice",
        ]
    )
    return dict(
        format="fork.simulation-registration/1",
        codes={k: signature(k) for k in members},
        instrument_catalog=sha(catalog),
        plan=read(PLAN),
    )


def dataset(inputs, method):
    x = deepcopy(inputs)
    if method == "No resonance":
        plant = x["design"]["plant"]
        plant["blocks"] = [v for v in plant["blocks"] if v["mode"] != "RLC"]
    return x


def follow(root, obj, seed, *, reproduce):
    pilot = exposed(obj)
    docs = {}
    attempts = {}
    path = root / "case.json"
    prev = read(path) if path.is_file() else None

    def get(x):
        key = sha(x)
        if key in docs:
            return docs[key]
        case_file = root / (key + ".json")
        if case_file.is_file():
            saved = read(case_file)
            doc = saved["receipt"]
            stats = saved["stats"]
        else:
            require(reproduce, "Missing certificate")
            stats = {}
            doc = verify(
                **x,
                grid=24,
                steps=8,
                rounds=30,
                plan_tests=len(x["evidence"]["trials"]) < 2,
                diagnostics=stats,
            )
            write(case_file, dict(receipt=doc, stats=stats))
        check(doc, **x)
        attempts[key] = stats
        docs[key] = doc
        return doc

    guesses = point_estimates(pilot) if reproduce else prev["approximations"]
    methods = {}
    for method in ACTIVE:
        x = dataset(pilot, method)
        path_steps = []
        for _ in range(3):
            doc = get(x)
            m = build(**x)
            status, interval = verdict(doc, method)
            action = policy(method, doc, seed)
            path_steps.append(
                dict(
                    input=sha(x),
                    certificate=doc["certificate_sha256"],
                    status=status,
                    interval=interval,
                    spent=m.spent,
                    next=action,
                )
            )
            if action is None:
                break
            x = observe(x, action, obj["values_mohm"])
        require(action is None, "Too many purchases")
        methods[method] = path_steps
    d = dict(
        format="fork.simulation-paths/1",
        case=obj["case"],
        seed=seed,
        methods=methods,
        approximations=guesses,
        calls=attempts,
    )
    if reproduce:
        write(path, d)
    else:
        require(sha(d) == sha(prev), "Path or policy changed")
    return d


def freeze(folder):
    reg = registration(folder)
    write(folder / "registration.json", reg)
    locks = {}
    for n, name in enumerate(read(folder / "fixtures.json")["fixtures"]):
        root = folder / name
        fixture = read(root / "instrument.json")
        d = follow(
            root, fixture, reg["plan"]["seed"] + n, reproduce=not (root / "case.json").is_file()
        )
        locks[name] = sha(d)
        print(
            name,
            "receipts",
            len(d["calls"]),
            "shared solver calls",
            sum(x["lp_calls"] for x in d["calls"].values()),
            flush=True,
        )
    require(reg == registration(folder), "Code changed across run")
    lock = dict(format="fork.board-lock/1", registration=sha(reg), cases=locks)
    write(folder / "lock.json", lock)
    print("Lock", sha(lock), flush=True)
    return lock


def checked_cases(folder, expected):
    lock = read(folder / "lock.json")
    reg = read(folder / "registration.json")
    catalog = generate(folder, False)
    require(
        sha(lock) == expected
        and sha(reg) == lock["registration"]
        and reg["instrument_catalog"] == sha(catalog),
        "Study lock mismatch",
    )
    require(
        catalog["fixtures"].keys() == lock["cases"].keys() and reg["plan"] == read(PLAN),
        "Missing cases",
    )
    for n, (name, h) in enumerate(lock["cases"].items()):
        p = folder / name
        obj = read(p / "instrument.json")
        doc = follow(p, obj, reg["plan"]["seed"] + n, reproduce=False)
        require(sha(doc) == h, "Forecast changed")
        yield obj, doc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=BASE)
    parser.add_argument("--expected")
    a = parser.parse_args()
    if a.expected:
        print(sum(1 for _ in checked_cases(a.folder, a.expected)), "paths checked")
    else:
        freeze(a.folder)
