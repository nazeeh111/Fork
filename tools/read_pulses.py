"""Public CC BY 4.0 HPPC subset. Restricted, non-executing MATLAB 5 reader.

This is deliberately only for the five fixed, hashed, little-endian records.
A separate SciPy decoder checks all three raw numeric columns independently.
The public files are not a blinded source. Policy code only gets scalar masks.
"""

from __future__ import annotations

import argparse
import struct
import zlib
from dataclasses import dataclass
from hashlib import sha256

from fork.io import read, require
from tools.cases import ROOT

DIR = ROOT / "data/pulse"
INDEX = "e64ddb2afeba7622f9055733272975cc9abc1992e4279c8b283c855f6593c94a"


def file_for(name):
    index = DIR / "index.json"
    require(sha256(index.read_bytes()).hexdigest() == INDEX, "HPPC index changed")
    expected = read(index)["files"][name]
    p = DIR / name
    require(
        p.stat().st_size == expected["bytes"]
        and sha256(p.read_bytes()).hexdigest() == expected["sha256"],
        "HPPC file mismatch",
    )
    return p


def elements(data):
    pos = 0
    while pos < len(data):
        code, n = struct.unpack_from("<II", data, pos)
        if code >> 16:
            require(code >> 16 <= 4, "Invalid small element")
            yield code & 65535, data[pos + 4 : pos + 4 + (code >> 16)]
            pos += 8
        else:
            require(len(data) >= pos + 8 + n, "Truncated element")
            yield code, data[pos + 8 : pos + 8 + n]
            pos += 8 + ((n + 7) // 8) * 8
    require(pos == len(data), "Trailing bytes")


def arrays(temp):
    data = file_for(f"{temp}C.mat").read_bytes()
    require(
        data[126:128] == b"IM" and struct.unpack_from("<II", data, 128) == (15, len(data) - 136),
        "Unsupported HPPC archive",
    )
    f = zlib.decompressobj()
    buf = f.decompress(data[136:], 20_000_000)
    require(f.eof and not f.unused_data and not f.unconsumed_tail, "Unexpected compressed data")
    ((typ, meas),) = tuple(elements(memoryview(buf)))
    flags, dims, name, ln, names, *vals = elements(meas)
    require(
        typ == 14
        and bytes(name[1]) == b"meas"
        and flags[1][0] == 2
        and struct.unpack("<ii", dims[1]) == (1, 1),
        "Not a measurement struct",
    )
    stride = struct.unpack("<I", ln[1])[0]
    keys = [
        bytes(names[1][i : i + stride]).split(b"\0")[0].decode("ascii")
        for i in range(0, len(names[1]), stride)
    ]
    out = {}
    for key, (kind, data) in zip(keys, vals, strict=True):
        if key in ("Time", "Voltage", "Current"):
            attrs, dim, _, a = elements(data)
            n, c = struct.unpack("<ii", dim[1])
            require(
                kind == 14 and attrs[1][0] == 6 and a[0] == 9 and c == 1 and len(a[1]) == n * 8,
                "Expected double column",
            )
            out[key] = struct.unpack(f"<{n}d", a[1])
    require(len(out) == 3 and len({len(v) for v in out.values()}) == 1, "Missing HPPC data")
    return out


@dataclass(frozen=True)
class Run:
    raw: dict
    temp: int
    number: int
    start: int
    stop: int

    @property
    def key(self):
        sign = "n" if self.temp < 0 else "p"
        return f"t{sign}{abs(self.temp):02d}-p{self.number:02d}"

    def _mv(self, row):
        return round(1_000_000 * self.raw["Voltage"][row]) / 1000

    def _elapsed_us(self, row):
        return round(1_000_000 * (self.raw["Time"][row] - self.raw["Time"][self.start]))

    def pilot(self):
        if self.start + 5 >= self.stop:
            return None
        return {
            "rest_mv": str(self._mv(self.start - 1)),
            "pilot_mv": str(self._mv(self.start + 5)),
            "initial_ma": round(-1000 * self.raw["Current"][self.start]),
            "elapsed_us": self._elapsed_us(self.start + 5),
        }

    def followup(self, step):
        require(step in (2, 4, 8, 12), "Reserved or unsupported voltage")
        row = self.start + 5 * step
        if row >= self.stop:
            return None
        return {"mv": str(self._mv(row)), "elapsed_us": self._elapsed_us(row)}

    def endpoint(self):
        """Only used for warm training and after the cold prediction lock."""
        row = self.start + 80
        return {
            "sample_count": self.stop - self.start,
            "onset_row": self.start,
            "mv": str(self._mv(row)) if row < self.stop else None,
            "elapsed_us": self._elapsed_us(row) if row < self.stop else None,
        }


def runs(temp):
    a = arrays(temp)
    n = 0
    start = None
    for i, v in enumerate((*a["Current"], 0)):
        if v < -0.4 and start is None:
            start = i
        if v >= -0.4 and start is not None:
            require(start > 0, "Missing reference")
            n += 1
            yield Run(a, temp, n, start, i)
            start = None


def validate(compare=False):
    file_for("source.txt")
    for t in (25, 10, 0, -10, -20):
        a = arrays(t)
        if compare:
            import numpy as np
            from scipy.io import loadmat

            raw = loadmat(file_for(f"{t}C.mat"), simplify_cells=True)["meas"]
            for name, column in a.items():
                require(np.array_equal(column, raw[name]), "Decoders disagree")
        rs = list(runs(t))
        require(len({p.key for p in rs}) == len(rs), "Duplicate HPPC pulse")
        print(
            t,
            len(a["Current"]),
            "source rows,",
            len(rs),
            "pulses,",
            sum(x.pilot() is not None for x in rs),
            "with pilot",
            flush=True,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scipy", action="store_true")
    validate(p.parse_args().scipy)
