"""Recheck the shipped research bundle without importing the numerical searcher.

The default validates the highlights and selected artifacts from the two
locked reports. --full also checks every archived feasibility, cost and bound
certificate, plus the post-score sweeps. --spice reruns fresh circuit files.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

from fork.check import check
from fork.expand import replay
from fork.foster import check_foster, check_hidden
from fork.frontier import check_frontier
from fork.identify import check_identification
from fork.io import q, read, require, sha
from fork.openport import verify_challenge
from fork.operations import revision
from fork.repair import check_harden
from fork.shunt import check_qualification
from fork.stress import check_stress
from tools.cases import ROOT, archive_rows

R = ROOT / "results"
E = ROOT / "examples"
BS = "56619fb7dbb8a7021ef804153476e7b54ee2949cafe8143df787ab5fa92d7140"
LOCK = "e62e16cb3b94bd2e6c322a97d88d165e4e6084219e8624278e36c2a86c179c83"


def pins(name):
    return {k: read(E / name / (k + ".json")) for k in ("design", "claim", "budget", "evidence")}


def archive():
    from bench.analyze import BUNDLE
    from tools.bit_data import export

    from .snapshots import check_source

    require(
        check_source("bit") == BUNDLE and check_source("boards") == BS, "Changed forecast source"
    )
    with tempfile.TemporaryDirectory() as scratch:
        loc = Path(scratch)
        export(ROOT / "data/bit/bit_eis.bin", loc)
        for p in loc.iterdir():
            require(
                (ROOT / "data/bit" / p.name).read_bytes() == p.read_bytes(), "Source import changed"
            )
    print("Published samples and both source snapshots passed", flush=True)


def engineering():
    from fork.foster import components
    from fork.model import build
    from fork.nodal import port
    from fork.openport import circuit, decode_tanks, evaluate
    from fork.spice import deck, network

    from . import archive_handoff, capture_samples, escape, flows, octaves, thermal

    for k in ("rail", "cell", "mixture", "contact"):
        parent = read(R / k / "receipt.json")
        state = check(parent, **pins(k))
        if k == "contact":
            continue
        m = build(**parent["inputs"])
        hz = [q(f) for k0, f in sorted(parent["inputs"]["design"]["plant"]["tones_hz"].items())]
        sim = read(R / "replay" / k / "replay.json")
        require(
            sim["certificate"] == parent["certificate_sha256"]
            and set(sim["networks"]) == set(state["witnesses"]),
            "Wrong SPICE batch",
        )
        for name, example in state["witnesses"].items():
            y = m.validate(example["network"])
            obs = sim["networks"][name]
            vals = list(map(q, obs["response"]))
            require(
                len(vals) == len(y)
                and max(abs(x - z) for x, z in zip(y, vals, strict=True)) < q("1e-4")
                and abs(m.value(y) - q(obs["value"])) < q("1e-4"),
                "Simulator record changed",
            )
            saved = (R / "replay" / k / (name + ".cir")).read_text()
            require(saved == deck(network(m, example["network"]), hz), "Saved witness deck differs")
        test = read(R / k / "boundary.json")
        verify_challenge(parent, test)
        for key, t in test["circuits"].items():
            raw = decode_tanks(t["tanks_hex"])
            cel = read(R / k / "passive/ngspice.json")[key]
            require(
                q(cel["max_error_mohm"]) < q("1e-4")
                and abs(q(cel["mW"]) - m.value(evaluate(raw, hz))) < q("1e-4"),
                "Passive interpolation mismatch",
            )
            require(
                (R / k / "passive" / (key + ".cir")).read_text() == deck(circuit(raw), hz),
                "Changed passive deck",
            )
        check_identification(parent, read(R / k / "identify.json"))
    parent = read(R / "rail/receipt.json")
    rev = read(R / "rail/revised/revision.json")
    require(rev == revision(parent), "Revision changed")
    base = read(R / "rail/revised/receipt.json")
    require(
        check(base, **dict(parent["inputs"], design=rev["design"]))["status"] == "verified",
        "Revised load not verified",
    )
    check_harden(parent, read(R / "rail/harden.json"), radius=1)
    for path in ("revised", "revised/compact"):
        check_stress(base, read(R / "rail" / path / "stress.json"))
    check_qualification(parent, read(E / "rail/shunts.json"), read(R / "rail/shunts.json"))
    h = read(R / "rail/hidden/pair.json")
    require(
        h["tone"] == "b"
        and q(h["limit_mVrms"]) == 500
        and check_hidden(parent, h)["status"] == "ambiguous",
        "Hidden stress differs",
    )
    for k, d in h["networks"].items():
        z = port(components(d), 80000, node="port", reference="p1")
        require(
            abs(abs(z) * 2 - float(h[k + "_mVrms"][0])) < 1e-6, "L1 terminal calculation differs"
        )
        p = R / "rail/hidden" / k
        require(
            (p / "one-resistor.cir").read_text() == deck(components(d), d["frequencies_hz"]),
            "Lossless realization changed",
        )
    f = read(R / "foster/g05-r06/embedding.json")
    v = archive_rows("assessment")["g05-r06"][1][::-1]
    check_foster(
        f,
        freq=[row["frequency_hz"] for row in v],
        target=[row[a] for row in v for a in ("re_mohm", "im_mohm")],
    )
    require(
        q(read(R / "foster/g05-r06/ngspice.json")["max_error_mohm"]) < q("2e-7"),
        "Published spectrum replay exceeds tolerance",
    )
    for key in ("ring", "flat", "archive"):
        flows.replay(R / "loops", key)
    thermal.run(ROOT, False)
    capture_samples.artifacts(E / "capture", False)
    escape.run(R / "escape", False)
    archive_handoff.run(R / "handoff")
    for p, k in [(base, "nominal-repair"), (read(R / "bit/g05-r06/initial.json"), "missing-cell")]:
        check_stress(p, read(R / "expanded" / k / "stress.json"))
        replay(p, 1, read(R / "expanded" / k / "receipt.json"))
    z = read(R / "contact/receipt.json")
    curve = check_frontier(z, read(R / "contact/frontier.json"), radius=1)
    require([a["minimum"] for a in curve["stages"]] == [1, 2, 7, 9, 12], "Changed price frontier")
    octaves.check_order(read(E / "octaves/order.json"))
    for n in (5, 15):
        check(read(E / "octaves" / f"grid-{n}.json"), **pins("octaves"))
    print("Physical claims, decisions, forecast transitions and circuit pairs passed", flush=True)


def research(full):
    from bench import (
        accounting,
        analyze,
        fixtures,
        paired,
        scaling,
        score_boards,
        spectrum,
        transfer,
    )
    from bench.resample import report
    from bench.score_boards import PUBLISHED_SCORES

    require(sha(report()) == sha(read(R / "resamples.json")), "Individual resamples changed")

    rows, meta = analyze.audit(replay=full)
    summary = analyze.aggregate(rows, meta)
    summary["lock"] = analyze.LOCK
    require(
        sha(summary) == sha(read(R / "bit/summary.json"))
        and analyze.table(summary) == (R / "bit/findings.md").read_text(),
        "Battery summary changed",
    )
    require(
        paired.analysis() == read(R / "paired.json")
        and accounting.count() == read(R / "accounting.json"),
        "Supplementary comparison changed",
    )
    print("Recomputed 781 battery scores and checked costs and clusters", flush=True)
    path = R / "boards"
    lock = read(path / "lock.json")
    reg = read(path / "registration.json")
    require(
        sha(lock) == LOCK
        and sha(reg) == lock["registration"]
        and sha(fixtures.generate(path, False)) == reg["instrument_catalog"],
        "Board inputs differ",
    )
    saved = read(path / "scores.json")
    require(
        sha(saved) == PUBLISHED_SCORES
        and (path / "findings.md").read_text() == score_boards.table(saved),
        "Published board files changed",
    )
    if full:
        score_boards.check_replay(saved, score_boards.score(path, LOCK))
    else:
        for name, h in lock["cases"].items():
            doc = read(path / name / "case.json")
            require(sha(doc) == h, "Path changed")
            v, _ = score_boards.independent(read(path / name / "instrument.json"))
            require(
                all(
                    q(rec["truth_mW"]) == q(float(v)) for rec in saved["rows"] if rec["id"] == name
                ),
                "Wrong synthetic target",
            )
    print("Recomputed 48 networks by nodal analysis and checked board records", flush=True)
    if full:
        print("Full proof replay covers 172 battery and 277 board receipts", flush=True)
        transfer.run(R / "transfer", False)
        for extra in (False, True):
            for split in ("assessment", "development"):
                spectrum.run(R / "spectrum", split, extra, False)
        scaling.run(R / "scaling", False)
        from bench import limits, matched, seeding

        seeding.run(R / "seeding", False)
        matched.run(R / "seeding", R / "matched", False)
        limits.run(R / "critical")
        from .compile_curve import run as compiled

        compiled(R / "compiled")
        from tests.test_frontier import PriceFrontier

        PriceFrontier("test_analytic_matches_generic_search").test_analytic_matches_generic_search()


def manifest():
    path = ROOT / "MANIFEST.sha256"
    if not path.exists():
        return
    names = set()
    for line in path.read_text().splitlines():
        digest, name = line.split("  ", 1)
        f = ROOT / name
        require(
            f.is_file()
            and f.resolve().is_relative_to(ROOT)
            and not f.is_symlink()
            and name not in names
            and hashlib.sha256(f.read_bytes()).hexdigest() == digest,
            "Manifest mismatch for " + name,
        )
        names.add(name)
    require(
        {
            "README.md",
            "fork/check.py",
            "paper/Fork.pdf",
            "results/bit/scores.json",
            "results/boards/scores.json",
            "results/pulse/score.json",
            "results/leaf/score.json",
            "results/short/filter.h",
            "proofs/IntegerScore.lean",
            "proofs/Calibration.lean",
            "proofs/Reset.lean",
            "proofs/Carryover.lean",
            "proofs/Packing.lean",
            "proofs/History.lean",
            "examples/carryover/certificates.json",
            "results/carryover/orders.json",
            "results/carryover/score.json",
            "results/carryover/controls.json",
            "results/carryover/charge.json",
            "results/carryover/revisit.json",
            "results/carryover/opportunity.json",
            "research/carryover-evidence.json",
            "results/reset/summary.json",
            "results/reset/latency.json",
            "proofs/Seven.lean",
            "results/accelerator/decision.json",
            "results/current/issued.json",
            "results/current/simulations.json",
            "results/ringing/summary.json",
            "proofs/Work.lean",
            "proofs/Shape.lean",
            "proofs/Domains.lean",
            "results/arts/score.json",
            "results/arts/native.json",
            "results/work/controls.json",
            "results/sodium/summary.json",
        }
        <= names,
        "Manifest missing required entries",
    )
    print(len(names), "files match the package manifest", flush=True)


def lean():
    import shutil

    version = (ROOT / "lean-toolchain").read_text().strip().split(":")[-1]
    cmd = ["lean"] if shutil.which("lean") else ["stackplus-extra", "lean", "+" + version]
    info = subprocess.run([*cmd, "--version"], cwd=ROOT, text=True, capture_output=True, check=True)
    require(version.lstrip("v") in info.stdout, "Use the pinned Lean version")
    print(info.stdout.strip())
    import os

    with tempfile.TemporaryDirectory() as folder:
        modules = sorted(
            (ROOT / "proofs").glob("*.lean"), key=lambda f: (f.name != "Information.lean", f.name)
        )
        for p in modules:
            opts = ["--root=proofs"]
            if p.name == "Information.lean":
                opts.extend(["-o", str(Path(folder) / "Information.olean")])
            run = subprocess.run(
                [*cmd, *opts, str(p)],
                cwd=ROOT,
                env=dict(os.environ, LEAN_PATH=folder),
                text=True,
                capture_output=True,
            )
            if run.returncode:
                raise RuntimeError(f"Lean rejected {p.name}\n{run.stdout}\n{run.stderr}")
            require(
                "sorry" not in run.stdout + run.stderr and "depends on axioms" in run.stdout,
                "A proof contains a placeholder",
            )
            print(p.name, run.stdout.strip(), flush=True)


def public_examples():
    """Recheck the self-contained claims in a clean source checkout."""
    from bench.sodium_audit import integrity
    from fork.instrument_check import check as sensors
    from fork.work_check import check as work_check
    from fork.work_check import check_readout

    from .demo import run
    from .legacy import check as saved_init
    from .limits_work import expanded, reproduce
    from .shape_cases import START, check_dir, synthetic
    from .work_cases import E as where
    from .work_cases import example_files, spice

    run()
    saved_init()
    integrity()
    check_dir(START, synthetic(), False)
    sensors(*(read(START / (x + ".json")) for x in ("spec", "menu", "instruments")))
    for path in sorted(where.rglob("spec.json")):
        question = read(path)
        receipt = read(path.with_name("certificate.json"))
        work_check(question, receipt)
    s, a = read(where / "spec.json"), read(where / "certificate.json")
    for name, group, _ in example_files(s, a):
        for key, value in group.items():
            require(read(where / name / (key + ".json")) == value, "Different work demonstration")
        check_readout(s, a, group["reports"], group["readout"])
    expanded()
    reproduce()
    spice()
    print("Confirmed public work, sensor, counterexample and revision results", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--full", action="store_true")
    mode.add_argument(
        "--examples", action="store_true", help="Recheck the source checkout without upstream data"
    )
    parser.add_argument("--spice", action="store_true")
    parser.add_argument("--lean", action="store_true")
    parser.add_argument(
        "--native",
        action="store_true",
        help="Build and test the integer readouts with a local C99 compiler",
    )
    args = parser.parse_args()
    from .claims import verify as verify_claims

    manifest()
    from . import (
        limits_work,
        seven,
        shape_cases,
        shape_native,
        work_cases,
        work_parity,
        work_profile,
        work_records,
    )
    from .restore import check_summaries
    from .verification_studies import verify as check_qualification_studies

    check_qualification_studies(full=args.full, spice=args.spice)
    shape_native.validate_receipt(read(shape_native.OUT))
    work_records.run()
    work_parity.run()
    if args.examples:
        if args.native:
            parser.error("The complete native replay needs restored study records")
        public_examples()
        work_profile.run(spice=args.spice, fresh=False)
        seven.run(spice=args.spice, full=False)
        if args.lean:
            lean()
        if args.spice:
            work_cases.spice(replay=True)
            limits_work.reproduce(spice=True)
        print("All requested checks passed", flush=True)
        return
    if not (ROOT / "data/bit/bit_eis.bin").is_file() or not (R / "sodium/forecasts.json").is_file():
        parser.error(
            "Run python -B -m tools.restore --download once for study replay, or select --examples for offline verification"
        )
    verify_claims()
    archive()
    engineering()
    research(args.full)
    from .study_check import verify as verify_studies

    verify_studies(args.full, args.native)
    from bench import arts_audit, sodium_audit

    check_summaries()
    arts_audit.verify(args.full)
    sodium_audit.verify(full=args.full)
    if args.full:
        from bench.transfer_controls import run as transfer_controls

        transfer_controls()
    shape_cases.run(development=args.full)
    shape_native.validate()
    if args.native:
        shape_native.exercise("cc")
    work_cases.run()
    work_cases.spice(replay=args.spice)
    limits_work.run(spice=args.spice)
    work_profile.run(spice=args.spice)
    seven.run(spice=args.spice)
    require(
        "scipy" not in sys.modules and "numpy" not in sys.modules,
        "Numerical dependency in trusted path",
    )
    if args.spice:
        from .replay_spice import reproduce

        reproduce()
    if args.lean:
        lean()
    print("All requested checks passed", flush=True)


if __name__ == "__main__":
    main()
