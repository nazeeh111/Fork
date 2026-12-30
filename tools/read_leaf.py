"""Read the three pinned MIT-licensed Nissan Leaf HPPC files."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from hashlib import sha256

from fork.io import q, read, require
from tools.cases import ROOT

DIR = ROOT / "data/leaf"
INDEX = "3472c8b310ae5924ac4c662c565df14c8713dd9e0043097f55847abfdc9a2de6"


def data(name):
    p = DIR / name
    require(sha256((DIR / "index.json").read_bytes()).hexdigest() == INDEX, "Archive index changed")
    d = read(DIR / "index.json")["files"][name]
    require(sha256(p.read_bytes()).hexdigest() == d["sha256"], "Different Leaf archive")
    return p


@dataclass(frozen=True)
class Leaf:
    temp: int
    num: int
    reference: tuple
    rows: tuple

    @property
    def key(self):
        return f"leaf{self.temp}-p{self.num:02d}"

    def voltage(self, k):
        row = self.reference if k == 0 else self.rows[k - 1]
        return str(1000 * q(row[9]))

    def pilot(self):
        return dict(
            rest_mv=self.voltage(0),
            pilot_mv=self.voltage(1),
            initial_ma=int(-1000 * q(self.rows[0][8])),
            elapsed_us=500000,
        )

    def followup(self, j):
        require(j in (2, 4, 8, 12), "Target or unpriced sample")
        return dict(mv=self.voltage(j), elapsed_us=j * 500000)

    def endpoint(self):
        return dict(mv=self.voltage(16), elapsed_us=8000000, sample_count=len(self.rows))


def pulses(temp):
    require(temp in (10, 25, 40), "Unknown Leaf series")
    (p,) = DIR.glob(f"*-HPPC-{temp}C*.csv")
    with data(p.name).open(encoding="utf-8", newline="") as f:
        table = [tuple(r) for r in csv.reader(f) if r and r[0] != "Exclude"]
    require(all(row[0] == "No" for row in table), "Exclusion marker in pinned file")
    n = 0
    for i, row in enumerate(table):
        if row[6] != "6" or (i and table[i - 1][6] == "6"):
            continue
        runs = tuple(table[i : i + 60])
        require(
            i > 0
            and table[i - 1][13] == "REST"
            and len(runs) == 60
            and (i + 60 == len(table) or table[i + 60][6] != "6"),
            "Missing reference or truncated step",
        )
        for j, v in enumerate(runs, 1):
            require(
                v[6] == "6"
                and v[13] == "DCHG"
                and 2 * q(v[7]) == j
                and 2 * (q(v[1]) - q(table[i - 1][1])) == j
                and q(v[8]) < -29,
                "Unexpected current or sampling interval",
            )
        n += 1
        yield Leaf(temp, n, table[i - 1], runs)
    require(n == 10, "Changed number of runs")
