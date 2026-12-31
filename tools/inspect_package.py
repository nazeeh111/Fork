"""Check that a clean, separately extracted source distribution is usable.

Optionally supply the interpreter in a dedicated numerical environment and
an isolated packaging interpreter with pip. All writes go to temporary paths.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fork.io import read, require

from .cases import ROOT
from .distribute import APP, SOURCE, WHEEL


def check_member(z, entry):
    parts = Path(entry.filename)
    require(
        not parts.is_absolute() and ".." not in parts.parts and parts.parts[0] == "Fork",
        "Unexpected package name",
    )
    require(
        entry.external_attr >> 28 == 8 and not entry.is_dir(),
        "Only regular file members are permitted",
    )
    require(entry.file_size < 12000000, "Unexpectedly large release entry")


def run(args):
    folder = args.folder.resolve()
    content = (folder / "SHA256SUMS").read_text().strip().splitlines()
    names = set()
    for line in content:
        digest, key = line.split("  ", 1)
        require(
            key in {SOURCE, WHEEL, APP, "MANIFEST.sha256"}
            and key not in names
            and sha256((folder / key).read_bytes()).hexdigest() == digest,
            "Failed outer hash",
        )
        names.add(key)
    require(len(names) == 4, "Missing release files")
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        with ZipFile(folder / SOURCE) as z:
            require(
                len(set(z.namelist())) == len(z.namelist()) and z.testzip() is None, "Broken zip"
            )
            for member in z.infolist():
                check_member(z, member)
            z.extractall(scratch)
        root = scratch / "Fork"
        manifest = root / "MANIFEST.sha256"
        require(
            manifest.read_bytes() == (folder / "MANIFEST.sha256").read_bytes(),
            "Different internal manifest",
        )
        actual = {f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()} - {
            "MANIFEST.sha256"
        }
        declared = {s.split("  ", 1)[1] for s in manifest.read_text().splitlines()}
        require(actual == declared, "Manifest completeness failed")
        print(len(actual), "source files, checked ZIP members and complete manifest", flush=True)
        for name in (WHEEL, APP):
            require(
                (root / "release" / name).read_bytes() == (folder / name).read_bytes(),
                "Mismatched distributions",
            )
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
        env.update(PYTHONDONTWRITEBYTECODE="1", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")

        def command(argv, here=root, extra=None):
            print("Test", argv[1:4], flush=True)
            r = subprocess.run(
                list(map(str, argv)),
                cwd=here,
                env=dict(env, **(extra or {})),
                capture_output=True,
                text=True,
                timeout=14400,
            )
            if r.returncode:
                raise RuntimeError(r.stdout[-1000:] + r.stderr[-2000:])
            return r.stdout

        require(
            "proofs replayed" in command([sys.executable, "-B", "-I", folder / APP], scratch),
            "Broken zipapp",
        )
        portable = [sys.executable, "-B", "-I", "-S", folder / APP]
        examples = scratch / "kits"
        message = command([*portable, "example", examples], scratch)
        kits = {f.name for f in examples.iterdir() if f.is_dir()}
        require(
            kits
            == {
                "accelerator",
                "carryover",
                "dual-range",
                "rail",
                "shape",
                "step",
                "transient",
                "work",
            }
            and message.startswith(str(len(kits)) + " synthetic"),
            "Incomplete extraction",
        )
        job = examples / "carryover"
        pair = scratch / "models"
        check = [
            *portable,
            "carryover-check",
            job,
            job / "memory-decision.json",
            "--returns",
            job / "memory.json",
        ]
        command([*check, "--models", pair], scratch)
        command([*check, "--check-models", pair], scratch)
        predicted = command(
            [sys.executable, "-I", "-B", "-S", root / "fork/predict.py", pair / "models.json"],
            scratch,
        )
        require(
            predicted == (pair / "predictions.csv").read_text()
            and "3,3,3,807/100,507/100" in predicted,
            "The checked export and the standalone simulator diverge",
        )
        issued = scratch / "issued"
        trial = [
            job,
            "--fixture",
            job / "followup.json",
            "--prior",
            job / "memory-decision.json",
            "--prior-returns",
            job / "memory.json",
        ]
        command([*portable, "revisit", *trial, "--out", issued], scratch)
        verified = scratch / "verified"
        command(
            [
                *portable,
                "revisit",
                *trial,
                "--using",
                issued / "decision.json",
                "--returns",
                job / "matched-low.json",
                "--out",
                verified,
                "--gate",
            ],
            scratch,
        )
        command(
            [
                *portable,
                "revisit-check",
                *trial,
                verified / "decision.json",
                "--returns",
                job / "matched-low.json",
                "--profile",
                verified / "verified.csv",
                "--gate",
            ],
            scratch,
        )
        print("Portable starters, standalone counterexample and matched release passed", flush=True)
        opts = ["--full"] if args.full else []
        result = command([sys.executable, "-B", "-S", "-m", "tools.verify_release", *opts])
        require("All requested checks passed" in result, "Source replay failed")
        if args.pip_python and args.numerical:
            dest = scratch / "installed"
            command(
                [
                    args.pip_python,
                    "-B",
                    "-m",
                    "pip",
                    "--disable-pip-version-check",
                    "--no-cache-dir",
                    "install",
                    "--no-deps",
                    "--no-index",
                    "--target",
                    dest,
                    folder / WHEEL,
                ],
                scratch,
            )
            raw = root / "examples/rail"
            proof = scratch / "new.json"
            env2 = {"PYTHONPATH": str(dest)}
            command(
                [
                    args.numerical,
                    "-B",
                    "-m",
                    "fork",
                    "verify",
                    raw / "design.json",
                    "--claim",
                    raw / "claim.json",
                    "--evidence",
                    raw / "evidence.json",
                    "--budget",
                    raw / "budget.json",
                    "--out",
                    proof,
                ],
                scratch,
                env2,
            )
            require(read(proof)["result"]["status"] == "ambiguous", "Unexpected installed search")
            command(
                [
                    sys.executable,
                    "-B",
                    "-I",
                    folder / APP,
                    "check",
                    proof,
                    "--design",
                    raw / "design.json",
                    "--claim",
                    raw / "claim.json",
                    "--evidence",
                    raw / "evidence.json",
                    "--budget",
                    raw / "budget.json",
                ],
                scratch,
            )
            print(
                "Fresh search using installed wheel accepted in isolated portable checker",
                flush=True,
            )
        before = (root / "results/bit/lock.json").read_bytes()
        require(
            before == (ROOT / "results/bit/lock.json").read_bytes(), "Changes after consumer test"
        )
        print("Clean distribution checks passed", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "release")
    p.add_argument("--full", action="store_true")
    p.add_argument("--pip-python")
    p.add_argument("--numerical")
    run(p.parse_args())
