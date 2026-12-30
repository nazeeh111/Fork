"""Keep the exact registered source in a portable archive for reproducibility."""

from __future__ import annotations

import hashlib
import io
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fork.io import read, require, write

from .cases import ROOT


def archive(items):
    data = io.BytesIO()
    with ZipFile(data, "w", compression=ZIP_DEFLATED) as z:
        for k in items:
            path = ROOT / k
            require(
                path.resolve().is_relative_to(ROOT) and not path.is_symlink(), "External member"
            )
            h = ZipInfo(k)
            h.compress_type = ZIP_DEFLATED
            h.external_attr = 0o100644 << 16
            z.writestr(h, path.read_bytes())
    return data.getvalue()


def check_source(name):
    reg = read(ROOT / f"results/{name}/registration.json")
    members = reg.get("files") or reg["codes"]
    src = ROOT / f"results/{name}-sources.zip"
    with ZipFile(src) as z:
        require(
            all(hashlib.sha256(z.read(k)).hexdigest() == digest for k, digest in members.items()),
            "A registered source is absent or different",
        )
    return hashlib.sha256(src.read_bytes()).hexdigest()


if __name__ == "__main__":
    file = ROOT / "results/boards-sources.zip"
    if not file.exists():
        spec = read(ROOT / "results/boards/registration.json")
        for path, id_ in spec["codes"].items():
            require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == id_, "Source changed")
        write(
            file,
            archive(
                [
                    *spec["codes"],
                    "LICENSE",
                    "bench/__init__.py",
                    "tools/__init__.py",
                    "bench/score_boards.py",
                    "bench/nodal.py",
                ]
            ),
        )
    for v in ("bit", "boards"):
        print(v, check_source(v))
