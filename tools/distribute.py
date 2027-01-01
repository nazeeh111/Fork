"""Build offline release artifacts from an explicit list of public paths.

Builds only in disposable directories. Existing nonidentical outputs are never
overwritten. The report, source registration and study results are independent
of package generation.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fork import __version__
from fork.io import require, write

from .cases import ROOT

APP = "fork.pyz"
WHEEL = f"fork_verify-{__version__}-py3-none-any.whl"
SOURCE = f"Fork-{__version__}.zip"


def pack(entries, *, start=b""):
    f = io.BytesIO()
    f.write(start)
    seen = set()
    with ZipFile(f, "w") as z:
        for key, data in sorted(entries.items()):
            require(
                key not in seen and not Path(key).is_absolute() and ".." not in Path(key).parts,
                "Unsafe package name",
            )
            seen.add(key)
            e = ZipInfo(key)
            e.compress_type = ZIP_DEFLATED
            e.create_system = 3
            e.external_attr = (0o100755 if key.endswith(".pyz") else 0o100644) << 16
            z.writestr(e, data)
    return f.getvalue()


def files(path, extensions):
    src = ROOT / path
    for p in sorted(src.rglob("*")):
        if not p.is_file() or any(
            part.startswith(".") or part == "__pycache__" for part in p.relative_to(ROOT).parts
        ):
            continue
        if p.suffix not in extensions:
            continue
        if p.is_relative_to(ROOT / "results/adequacy"):
            continue
        require(
            not p.is_symlink() and p.resolve().is_relative_to(src), "Source outside release tree"
        )
        yield p.relative_to(ROOT).as_posix(), p.read_bytes()


def cli():
    data = dict(files("fork", {".py"}))
    data["__main__.py"] = (ROOT / "tools/app_entry.py").read_bytes()
    data["tools/__init__.py"] = b""
    from fork.io import encode
    from fork.trace_files import read_job

    data["tools/qualify_preview.py"] = (ROOT / "tools/qualify_preview.py").read_bytes()
    data["tools/carryover_preview.py"] = (ROOT / "tools/carryover_preview.py").read_bytes()
    job = ROOT / "examples/accelerator"
    data["demo/qualification/spec.json"] = encode(read_job(job))
    for k in ("decision", "linear", "knee"):
        data["demo/qualification/" + k + ".json"] = (
            ROOT / "results/accelerator" / (k + ".json")
        ).read_bytes()
    for k in ("requirements", "linear-report", "knee-report"):
        data["demo/qualification/" + k + ".json"] = (
            job / (k.removesuffix("-report") + ".json")
        ).read_bytes()
    for case in ("decision", "linear-2", "loss-2"):
        data["demo/dual/" + case + ".json"] = (
            ROOT / "results/dual-range" / (case + ".json")
        ).read_bytes()
    data["demo/delays.json"] = (ROOT / "results/accelerator/options.json").read_bytes()
    data["tools/work_preview.py"] = (ROOT / "tools/work_preview.py").read_bytes()
    data["LICENSE"] = (ROOT / "LICENSE").read_bytes()
    data["demo/catalog.json"] = (ROOT / "examples/rail/shunts.json").read_bytes()
    names = [
        "rail/receipt",
        "rail/shunts",
        "rail/harden",
        "rail/hidden/pair",
        "contact/receipt",
        "contact/frontier",
        "stream/model",
        "clock/plans/model",
        "escape/original",
        "escape/0/passive",
        "escape/2/passive",
    ]
    names += [
        "loops/" + key + "/" + f
        for key in ("flat/1", "flat/2", "ring/1")
        for f in ("observation", "receipt")
    ]
    names += ["escape/" + step + "/" + f for step in ("0", "1") for f in ("observation", "child")]
    for name in names:
        data["demo/" + name + ".json"] = (ROOT / "results" / (name + ".json")).read_bytes()
    for key in ("examples/rail", "examples/step", "examples/shape", "examples/work"):
        data.update(files(key, {".json", ".h"}))
    for base in (
        "examples/accelerator",
        "examples/transient",
        "examples/dual-range",
        "examples/carryover",
    ):
        data.update(files(base, {".json", ".csv"}))
    return pack(data, start=b"#!/usr/bin/env python3\n")


def build_wheel():
    with tempfile.TemporaryDirectory() as tmp:
        where = Path(tmp)
        for name in ("README.md", "LICENSE", "pyproject.toml"):
            shutil.copyfile(ROOT / name, where / name)
        for name, data in files("fork", {".py"}):
            (where / name).parent.mkdir(exist_ok=True)
            (where / name).write_bytes(data)
        env = dict(
            os.environ,
            SOURCE_DATE_EPOCH="1704067200",
            PIP_DISABLE_PIP_VERSION_CHECK="1",
            PIP_NO_CACHE_DIR="1",
            PYTHONDONTWRITEBYTECODE="1",
        )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "wheel",
                "--no-build-isolation",
                "--no-index",
                "--no-deps",
                "-w",
                "artifacts",
                ".",
            ],
            check=True,
            cwd=tmp,
            env=env,
        )
        wheel = where / "artifacts" / WHEEL
        require(wheel.is_file(), "Missing expected wheel")
        with ZipFile(wheel) as z:
            for name, data in files("fork", {".py"}):
                require(z.read(name) == data, "Wheel content differs")
            require(z.testzip() is None, "Damaged wheel")
        return wheel.read_bytes()


def manifest(members):
    return "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(members.items())
    ).encode()


def source(app, wheel):
    data = {}
    for name in (
        "README.md",
        "LICENSE",
        "Makefile",
        "CONTRIBUTING.md",
        "CITATION.cff",
        "EXPERIMENT_AUDIT.md",
        "EXPERIMENT_AUDIT.json",
        "lean-toolchain",
        "pyproject.toml",
        ".gitignore",
        ".gitattributes",
    ):
        data[name] = (ROOT / name).read_bytes()
    for folder in ("fork", "tests", "tools", "bench", "integrations"):
        data.update(files(folder, {".py", ".md", ".c", ".h"}))
    for folder, exts in [
        ("assets", {".svg"}),
        ("extensions", {".py", ".md", ".json", ".lean"}),
        ("paper", {".py", ".md", ".pdf"}),
        ("research", {".md", ".json", ".txt"}),
        ("proofs", {".md", ".lean"}),
        ("examples", {".json", ".cir", ".s1p", ".csv", ".md", ".h"}),
        ("docs", {".md"}),
        ("data/current", {".txt", ".json", ".md"}),
        ("data/arts", {".gz", ".txt", ".md", ".json"}),
        ("data/sodium", {".gz", ".txt", ".md", ".json"}),
        ("data/pulse", {".mat", ".txt", ".md", ".json"}),
        ("data/leaf", {".csv", ".txt", ".md", ".json"}),
        ("data/bit", {".bin", ".csv", ".md", ".json", ""}),
        ("results", {".zip", ".json", ".md", ".cir", ".csv", ".h"}),
    ]:
        data.update(files(folder, exts))
    data["release/" + APP] = app
    data["release/" + WHEEL] = wheel
    for name, d in data.items():
        if Path(name).suffix in {".json", ".md", ".py", ".csv", ".lean", ".s1p", ".cir", ".svg"}:
            require(
                not re.search(rb"/Users/[A-Za-z0-9_.-]+/|-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----", d),
                "Private host reference in " + name,
            )
        require(len(d) < 12_000_000, "Unexpected size")
    for name in (
        "paper/Fork.pdf",
        "results/reset/summary.json",
        "research/reset-evidence.json",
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
        "results/reset/latency-oracle.json",
        "results/dual-range/decision.json",
        "examples/accelerator/load.csv",
        "results/accelerator/decision.json",
        "results/current/score.json",
        "results/current/simulations.json",
        "results/ringing/summary.json",
        "results/transient/summary.json",
        "research/v3-evidence.json",
        "results/work/parity.json",
        "results/work/execution.json",
        "proofs/Calibration.lean",
        "data/current/LICENSE.txt",
        "data/current/index.json",
        "data/arts/index.json",
        "data/sodium/index.json",
        "results/arts/score.json",
        "results/arts/native.json",
        "results/sodium/summary.json",
        "research/history/sources.json",
        "research/history/pulse-init.txt",
        "integrations/fork_shape.h",
        "integrations/shape_host.c",
        "examples/shape/instruments.json",
        "examples/work/pass/finite.json",
        "results/work/transients.json",
        "results/work/controls.json",
        "results/work/prices.json",
        "results/work/seven.json",
        "proofs/Seven.lean",
        "data/pulse/index.json",
        "data/pulse/source.txt",
        "data/leaf/LICENSE.txt",
        "results/pulse/score.json",
        "results/leaf/score.json",
        "results/stream/summary.json",
        "results/reprice/summary.json",
        "results/clock/score.json",
        "results/integer/model/filter.h",
        "results/integer/summary.json",
        "results/digital/summary.json",
        "results/code-tree/summary.json",
        "results/short/filter.h",
        "results/native.json",
        "research/additional-evidence.json",
        "examples/step/integer/filter.h",
        "examples/codes/digital/filter.h",
        "results/detune/summary.json",
        "data/bit/LICENSE",
        "results/bit/lock.json",
        "results/boards/lock.json",
        "results/scaling/summary.json",
        "results/seeding/summary.json",
        "results/matched/summary.json",
        "results/compiled/summary.json",
        "results/critical/summary.json",
        "EXPERIMENT_AUDIT.json",
    ):
        require(name in data, "Required public artifact absent")
    report = manifest(data)
    data["MANIFEST.sha256"] = report
    return pack({"Fork/" + k: v for k, v in data.items()}), report


def smoke(folder):
    with tempfile.TemporaryDirectory() as tmp:
        layout = Path(tmp)
        pyz = (folder / APP).resolve()
        out = subprocess.run(
            [sys.executable, "-I", "-B", str(pyz), "demo"],
            check=True,
            capture_output=True,
            cwd=tmp,
            text=True,
        )
        require("All included proofs replayed" in out.stdout, "Standalone demonstration failed")
        print(out.stdout)
        dest = layout / "installed"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--no-cache-dir",
                "--disable-pip-version-check",
                "--no-index",
                "--no-deps",
                "--target",
                str(dest),
                str((folder / WHEEL).resolve()),
            ],
            check=True,
            cwd=tmp,
        )
        env = dict(
            os.environ, PYTHONPATH=str(dest), PYTHONDONTWRITEBYTECODE="1", PIP_NO_CACHE_DIR="1"
        )
        for tool, params in [
            ("fork", ["--version"]),
            ("fork-check", [str(ROOT / "results/rail/receipt.json")]),
        ]:
            run = subprocess.run(
                [str(dest / "bin" / tool), *params],
                check=True,
                cwd=tmp,
                env=env,
                text=True,
                capture_output=True,
            )
            print(run.stdout.strip())


def build(folder, component):
    folder = folder.resolve()
    app = cli()
    if component in ("wheel", "all"):
        wheel = build_wheel()
        write(folder / WHEEL, wheel)
    if component in ("app", "all"):
        write(folder / APP, app)
        (folder / APP).chmod(0o755)
    if component in ("archive", "all"):
        wheel = (folder / WHEEL).read_bytes()
        require((folder / APP).read_bytes() == app, "Rebuild the CLI before packaging")
        artifacts, history = source(app, wheel)
        write(folder / SOURCE, artifacts)
        write(folder / "MANIFEST.sha256", history)
        supplied = {APP: app, WHEEL: wheel, SOURCE: artifacts, "MANIFEST.sha256": history}
        write(folder / "SHA256SUMS", manifest(supplied))
        print(len(history.splitlines()), "manifest members")
        print(manifest(supplied).decode())
    if component in ("test", "all"):
        smoke(folder)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "release")
    p.add_argument("--component", choices=["app", "wheel", "archive", "test", "all"], default="all")
    a = p.parse_args()
    build(a.out, a.component)
