"""Replay studies whose source lock includes the pre-0.3 package initializer.

The version string is part of the original source commitment. Never rewrite
a recorded digest. Run the original modules, including their own checks, in
a clean interpreter over the byte-identical 0.2 initializer instead.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from fork.io import read, require

from .cases import ROOT

V2 = ROOT / "research/history/pulse-init.txt"
PIN = "8586287815634d5376c7a81a5b42a6378214d0fc03195575c631b8bc57e65b23"
MODULES = ("bench.pulse", "bench.pulse_score", "bench.leaf", "bench.leaf_score")


def check():
    saved = V2.read_bytes()
    require(hashlib.sha256(saved).hexdigest() == PIN, "Archived initializer differs")
    path = ROOT / "results/pulse/training.json"
    if path.exists():
        require(read(path)["source"]["code"]["fork/__init__.py"] == PIN, "Source lock changed")
    return saved


def run(name, *argv):
    require(name in MODULES, "Not a frozen study module")
    old = check()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for pkg in ("fork", "bench", "tools"):
            dest = root / pkg
            dest.mkdir()
            for src in (ROOT / pkg).glob("*.py"):
                require(not src.is_symlink(), "Unexpected source link")
                (dest / src.name).write_bytes(
                    old
                    if src.relative_to(ROOT).as_posix() == "fork/__init__.py"
                    else src.read_bytes()
                )
        (root / "research").mkdir()
        for family in ("pulse", "leaf"):
            file = family + "-plan.json"
            shutil.copyfile(ROOT / "research" / file, root / "research" / file)
            for folder in ("data", "results"):
                (root / folder).mkdir(exist_ok=True)
                (root / folder / family).symlink_to(
                    ROOT / folder / family, target_is_directory=True
                )
        # The caller's working directory and any explicit output folder stay
        # unchanged. Imports can only resolve to the isolated copy or stdlib.
        entry = "import sys,runpy; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module(sys.argv.pop(1),run_name='__main__')"
        subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", entry, root, name, *argv], check=True
        )


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in MODULES:
        sys.exit("Select one of " + ", ".join(MODULES))
    run(*sys.argv[1:])
