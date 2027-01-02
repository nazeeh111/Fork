"""A single offline file with Fork, the price checks and public derived examples."""

from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from bench.carryover_orders import cases
from bench.revisit import FIXTURE, simulate_read
from fork.io import encode, plain, q, read, require, sha, write
from fork.qualify_cli import schedule_csv
from tools.distribute import ROOT, cli, pack
from tools.history_case import checked

from .order_margin.audit import reconstruct
from .order_margin.study import HERE, reconstruct_archive
from .order_prices.calculate import PINS, load

DEMO = ("D-2-3", "F-4-2")
REPLICAS = ("C-3-2", "C-4-2")


def generate():
    orders, scores, saved = (checked(k) for k in ("orders", "score", "opportunity"))
    fixture = dict(read(FIXTURE), model="ordered", try_remaining=True)
    audit = read(HERE / "study.json")
    compare = read(HERE / "replay.json")
    require(
        sha(audit) == "8b2ea5d04144045dd74bdb907ddfd10f937ab0b864a21d5161a7487595c2095e"
        and sha(compare) == "fdb0488f26347c68abc9fc601e0b6b1bd7f94e059e84eedfe34db0a35f438d92",
        "Run the pinned audit and check the study archives",
    )
    for k in (*DEMO, *REPLICAS):
        job = next(j for name, j in cases(k) if name == k)
        inputs, doc, report = reconstruct_archive(k, job, orders, scores, saved, fixture)
        profile = schedule_csv(doc["result"])
        r = reconstruct(inputs, doc, report, profile)
        ref = audit["cases"][k]
        require(
            r.task.origin == "synthetic"
            and r.decision == ref["decision"]
            and r.csv_hash == ref["profile"],
            "Refusing to bundle an unfamiliar input",
        )
        other = compare["data"][k]["reused_mv"]

        for name, y in other.items():
            test = next(p for _, p in r.task.offers if p.name == name)
            require(
                q(simulate_read(k[0], r.task, test.request())["contrast_mv"]) == q(y),
                "Simulation mismatch",
            )
        yield (
            k,
            plain(
                dict(
                    job=inputs,
                    decision=doc,
                    returns=report,
                    profile=profile.decode(),
                    pin=r.decision,
                    csv_pin=r.csv_hash,
                    separate_archive=other,
                    archive_pin=sha(other),
                )
            ),
        )


def application():
    # Reuse the standard portable CLI and all of its starter kits. Never
    # add private jobs or arbitrary files found in the working directory.
    with ZipFile(BytesIO(cli())) as z:
        parts = {k: z.read(k) for k in z.namelist()}
    parts["tools/core_entry.py"] = parts.pop("__main__.py")
    parts["__main__.py"] = (
        b"from extensions.entry import main"
        + bytes([10])
        + b"raise SystemExit(main())"
        + bytes([10])
    )
    names = [
        "bench/__init__.py",
        "bench/carryover_controls.py",
        "bench/history_reference.py",
        "extensions/__init__.py",
        "extensions/entry.py",
        "extensions/order_margin/NOTICE.md",
        "data/current/LICENSE.txt",
    ]
    for folder, files in {
        "order_margin": ("__init__", "__main__", "audit", "contrast", "portable", "witness"),
        "order_prices": (
            "__init__",
            "__main__",
            "calculate",
            "transfer",
            "challenge",
            "panel",
            "capacity",
            "example",
            "opponent",
            "returns",
        ),
    }.items():
        names.extend(f"extensions/{folder}/{name}.py" for name in files)
    names.extend(
        f"extensions/bridge/{module}.py"
        for module in ("__init__", "__main__", "engine", "check", "fixture", "window", "jumps")
    )
    for name in names:
        file = ROOT / name
        require(
            file.is_file() and not file.is_symlink() and file.resolve() == file,
            "Unexpected source path",
        )
        parts[name] = file.read_bytes()
    for name in PINS:
        load(name)
        raw = (ROOT / name).read_bytes()
        require(sha256(raw).hexdigest() == PINS[name], "Pinned study differs")
        parts[name] = raw
    for k, sample in generate():
        extra = sample.pop("separate_archive")
        if k in DEMO:
            parts["comparison/" + k + ".json"] = encode(extra)
        parts["demo/" + k + ".json"] = encode(sample)
    return pack(parts, start=b"#!/usr/bin/env python3" + bytes([10]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    require(not args.out.is_symlink(), "Use a regular output path")
    raw = application()
    created = not args.out.exists()
    write(args.out, raw)
    if created:
        args.out.chmod(0o755)
    print(sha256(raw).hexdigest(), args.out)
